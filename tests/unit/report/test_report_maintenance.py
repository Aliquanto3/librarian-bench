"""Story 10.3 : section Maintenance et `maintenance.csv` (FR-58), en Faux LLM sur le Mini-corpus
et son Scénario `minicorpus-maj-1` (1 add, 1 modify, 1 delete : 3 Documents changés)."""

import csv
import dataclasses
import json
import shutil
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from librarian_bench.cli import app
from librarian_bench.report.couts import calculer_couts
from librarian_bench.report.fraicheur import calculer_fraicheur
from librarian_bench.report.generer import generer_rapport
from librarian_bench.report.lecture import charger
from librarian_bench.report.scores import Resultats
from librarian_bench.report.section_maintenance import (
    ENTETE_MAINTENANCE,
    SOURCE_RUNNER,
    SOURCE_SCENARIO,
    calculer_maintenance,
)

RACINE = Path(__file__).resolve().parents[3] / "corpora" / "minicorpus"
CONFIGS = [
    {"id": "bm25", "architecture": "bm25_only"},
    {"id": "rag-naif", "architecture": "naive_rag", "params": {"embedder": {"name": "fake"}}},
    {"id": "raptor", "architecture": "raptor", "params": {"embedder": {"name": "fake"}}},
]
DONNEES: dict[str, Any] = {
    "experiment_id": "exp-10-3",
    "seed": 42,
    "profile": "test",
    "corpus": str(RACINE / "corpus.yaml"),
    "questions": str(RACINE / "questions.yaml"),
    "split": "test",
    "scenario": str(RACINE / "scenario" / "scenario.yaml"),
    "tier": 20,
    "conditions": ["standard"],
    "retries": {"max_attempts": 1, "backoff_s": 0.0, "max_backoff_s": 0.0},
    "configurations": CONFIGS,
}

CRITERES_QUALITE = ("correctness", "abstention_correctness")


def _csv(chemin: Path) -> list[dict[str, str]]:
    with chemin.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _lancer(tmp_path_factory: pytest.TempPathFactory, nom: str, **champs: Any) -> Path:
    base = tmp_path_factory.mktemp(nom)
    home = base / "bench_home"
    home.mkdir()
    chemin = base / "exp.yaml"
    chemin.write_text(yaml.safe_dump({**DONNEES, **champs}, allow_unicode=True), encoding="utf-8")
    mp = pytest.MonkeyPatch()
    mp.setenv("LIBRARIAN_BENCH_HOME", str(home))
    try:
        res = CliRunner().invoke(app, ["run", str(chemin)])
        assert res.exit_code == 0, res.output
        (dossier,) = [d for d in (home / "runs").iterdir() if d.is_dir()]
        generer_rapport(dossier)
    finally:
        mp.undo()
    return dossier


@pytest.fixture(scope="module")
def run_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return _lancer(tmp_path_factory, "run-10-3")


@pytest.fixture(scope="module")
def run_sans_scenario(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return _lancer(tmp_path_factory, "run-10-3-sans", scenario=None, split="dev", max_questions=3)


def _md(run_dir: Path) -> str:
    return (run_dir / "report" / "report.md").read_text(encoding="utf-8")


def _lignes(run_dir: Path) -> dict[str, dict[str, str]]:
    return {x["config_id"]: x for x in _csv(run_dir / "report" / "maintenance.csv")}


def test_corpus_change_ecrit_par_le_runner(run_dir: Path) -> None:
    brut = json.loads((run_dir / "corpus_change.json").read_text(encoding="utf-8"))
    parser = brut[0]["parser"]
    change = {
        "added": ["chronique-1415.md"],
        "modified": ["bulletin-maree.md"],
        "removed": ["note-obsolete.md"],
    }
    assert brut == [
        {"parser": parser, "tier": None, **change},
        {"parser": parser, "tier": 20, **change},
    ]


def test_csv_colonnes_stables_et_section_apres_fraicheur(run_dir: Path) -> None:
    with (run_dir / "report" / "maintenance.csv").open(encoding="utf-8") as f:
        assert f.readline().rstrip("\n").split(",") == ENTETE_MAINTENANCE
    md = _md(run_dir)
    assert (
        md.index("## Fraîcheur") < md.index("## Maintenance") < md.index("## Questions contaminées")
    )
    assert set(_lignes(run_dir)) == {"bm25", "rag-naif", "raptor"}


def test_valeurs_update_egales_a_la_section_couts_et_divisees_par_3(run_dir: Path) -> None:
    couts = {
        (x["config_id"], x["post"], x["phase"]): x
        for x in _csv(run_dir / "report" / "costs.csv")
        if x["condition"] == "standard"
    }
    lignes = _lignes(run_dir)
    ex = charger(run_dir)
    couts_calcules = calculer_couts(ex, Resultats())
    tokens_vus = False
    for config, m in lignes.items():
        c = couts[(config, "update", "after_update")]
        assert m["docs_changed"] == "3" and m["docs_changed_source"] == SOURCE_RUNNER
        assert m["update_calls"] == c["n_calls"]
        assert m["update_cost_real"] == c["cost_eur_real"]
        assert m["update_cost_fake"] == c["cost_eur_fake"]
        assert Decimal(m["update_kwh"]) == Decimal(c["kwh_estimated"]) + Decimal(
            c["kwh_measured"]
        ) + Decimal(c["kwh_mixed"])
        tin, tout = int(m["update_input_tokens"]), int(m["update_output_tokens"])
        assert abs(Decimal(m["per_doc_input_tokens"]) - Decimal(tin) / 3) <= Decimal("1e-9")
        assert abs(Decimal(m["per_doc_output_tokens"]) - Decimal(tout) / 3) <= Decimal("1e-9")
        assert Decimal(m["per_doc_kwh"]) == pytest.approx(Decimal(m["update_kwh"]) / 3, abs=1e-9)
        assert Decimal(m["per_doc_cost_real"]) == Decimal(m["update_cost_real"]) / 3 or abs(
            Decimal(m["per_doc_cost_real"]) - Decimal(m["update_cost_real"]) / 3
        ) <= Decimal("0.000001")
        # ratio update / indexing sur les tokens
        idx = [
            s
            for s in (
                json.loads(ligne)
                for ligne in (run_dir / "traces.jsonl").read_text(encoding="utf-8").splitlines()
            )
            if s.get("wl.config_id") == config
            and s.get("wl.post") == "indexing"
            and s.get("wl.resumed") is not True
        ]
        tokens_idx = sum(
            s.get("gen_ai.usage.input_tokens", 0) + s.get("gen_ai.usage.output_tokens", 0)
            for s in idx
        )
        if tokens_idx:
            tokens_vus = True
            attendu = Decimal(tin + tout) / tokens_idx
            assert abs(Decimal(m["ratio_tokens_update_indexing"]) - attendu) <= Decimal("1e-9")
        else:
            assert m["ratio_tokens_update_indexing"] == ""
    assert couts_calcules.lignes
    assert tokens_vus or all(m["ratio_tokens_update_indexing"] == "" for m in lignes.values())
    md = _md(run_dir).split("## Maintenance")[1].split("\n## ")[0]
    assert "Documents changés" in md and "| `rag-naif` | 20 | 3 |" in md


def test_juste_faux_abstention_100_pct_mcnemar_et_fraicheur(run_dir: Path) -> None:
    ex = charger(run_dir)
    fraicheur = {f.cle[0]: f for f in calculer_fraicheur(ex) if f.cle[1] == "standard"}
    for config, m in _lignes(run_dir).items():
        for phase in ("base", "after"):
            total = sum(int(m[f"{phase}_{k}"]) for k in ("correct", "wrong", "abstained"))
            assert total > 0
            notees = sum(
                1
                for a in ex.reponses.values()
                if a.config_id == config and a.condition == "standard" and a.status == "ok"
                and a.phase == ("base" if phase == "base" else "after_update")
                and not ex.jeu[a.question_id].contaminated_by
                and any((a.answer_id, k) in ex.panel for k in CRITERES_QUALITE)
            )  # fmt: skip
            assert total <= notees
        if config in fraicheur and fraicheur[config].taux is not None:
            assert float(m["freshness"]) == pytest.approx(fraicheur[config].taux, abs=1e-6)
        assert int(m["mcnemar_n"]) >= 0
        assert m["mcnemar_b"] != "" and m["mcnemar_c"] != "" and m["mcnemar_p"] != ""
        assert 0.0 <= float(m["mcnemar_p"]) <= 1.0
    md = _md(run_dir).split("## Maintenance")[1].split("\n## ")[0]
    assert "totalisent 100 %" in md and "McNemar" in md


def test_taux_somment_100_pour_cent_dans_le_tableau(run_dir: Path) -> None:
    md = _md(run_dir).split("## Maintenance")[1].split("\n## ")[0]
    lignes = [x for x in md.splitlines() if x.startswith("| `") and "Qualité" not in x]
    qualite = [x for x in lignes if x.count("%") >= 3]
    assert qualite
    for ligne in qualite:
        cellules = [c.strip() for c in ligne.strip("|").split("|")]
        for debut in (3, 7):
            parts = [
                float(c.replace(" %", "").replace(",", ".")) for c in cellules[debut : debut + 3]
            ]
            assert sum(parts) == pytest.approx(100.0, abs=0.2)


def test_configuration_non_incrementale_marquee(run_dir: Path) -> None:
    lignes = _lignes(run_dir)
    assert lignes["raptor"]["incremental"] == "false"
    assert lignes["rag-naif"]["incremental"] == "true"
    md = _md(run_dir).split("## Maintenance")[1].split("\n## ")[0]
    assert "| `raptor` (réindexation complète) |" in md
    assert "| `rag-naif` (réindexation complète) |" not in md


def test_repli_sur_le_scenario_sans_corpus_change(run_dir: Path, tmp_path: Path) -> None:
    copie = tmp_path / "copie"
    shutil.copytree(run_dir, copie)
    (copie / "corpus_change.json").unlink()
    generer_rapport(copie)
    lignes = _lignes(copie)
    assert {m["docs_changed"] for m in lignes.values()} == {"3"}
    assert {m["docs_changed_source"] for m in lignes.values()} == {SOURCE_SCENARIO}
    assert "3 (compté sur le Scénario)" in _md(copie)
    assert "le même pour chaque Palier" in _md(copie)
    assert "le même pour chaque Palier" not in _md(run_dir)


def test_corpus_change_corrompu_leve_une_erreur_explicite(tmp_path: Path) -> None:
    """Le fichier est écrit de façon atomique : illisible, il a été altéré ; le runner ne
    l'écrase pas en silence (les entrées des autres Paliers seraient perdues)."""
    from librarian_bench.core.errors import ConfigError
    from librarian_bench.core.types import ParsedCorpus
    from librarian_bench.ports.architecture import CorpusChange
    from librarian_bench.runner.execute import _Runner

    (tmp_path / "corpus_change.json").write_text("[{", encoding="utf-8")
    runner = object.__new__(_Runner)
    runner.dossier = tmp_path
    base = ParsedCorpus(corpus_id="c", fingerprint="f", documents=())
    with pytest.raises(ConfigError, match="corpus_change.json"):
        runner.ecrire_changement("p", None, CorpusChange(), base)
    assert (tmp_path / "corpus_change.json").read_text(encoding="utf-8") == "[{"


def test_ratio_vide_quand_indexing_nul(run_dir: Path) -> None:
    ex = charger(run_dir)
    couts = calculer_couts(ex, Resultats())
    lignes = calculer_maintenance(ex, couts, calculer_fraicheur(ex))
    bm25 = next(x for x in lignes if x.config_id == "bm25")
    assert bm25.docs_source == SOURCE_RUNNER and bm25.docs_changed == 3
    sans_indexing = dataclasses.replace(bm25, indexing_cout=Decimal(0), indexing_tokens=0)
    assert sans_indexing.ratio_cout is None and sans_indexing.ratio_tokens is None
    ratio = dataclasses.replace(
        bm25, cout_reel=Decimal("0.5"), indexing_cout=Decimal("2"), tokens_in=3, tokens_out=1,
        indexing_tokens=8,
    )  # fmt: skip
    assert ratio.ratio_cout == Decimal("0.25") and ratio.ratio_tokens == Decimal("0.5")
    assert ratio.par_doc(Decimal(3)) == Decimal(1)


def test_sans_scenario_ni_section_ni_fichier(run_sans_scenario: Path, tmp_path: Path) -> None:
    rapport = run_sans_scenario / "report"
    assert not (rapport / "maintenance.csv").exists()
    assert not (run_sans_scenario / "corpus_change.json").exists()
    assert "## Maintenance" not in _md(run_sans_scenario)


DONNEES_FIGEES = Path(__file__).parent / "donnees"


def test_report_md_identique_octet_pour_octet_sans_scenario(tmp_path: Path) -> None:
    """Sans Scénario, `report.md` est celui d'avant la story : l'attendu a été produit par le code
    de `main` avant la story 10.3, sur une Exécution figée au Faux LLM (`donnees/`)."""
    run = tmp_path / "execution"
    shutil.copytree(DONNEES_FIGEES / "execution-sans-scenario", run)
    resolue = run / "experiment.resolved.yaml"
    racine = RACINE.parents[1].as_posix()
    texte = resolue.read_text(encoding="utf-8").replace("@RACINE@", racine)
    resolue.write_text(texte, encoding="utf-8", newline="\n")
    generer_rapport(run)
    assert not (run / "report" / "maintenance.csv").exists()
    attendu = (DONNEES_FIGEES / "report-sans-scenario-avant-10-3.md").read_bytes()
    assert (run / "report" / "report.md").read_bytes() == attendu
