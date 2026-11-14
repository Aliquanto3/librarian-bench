"""Story 10.6 (temps 1) : écart de Qualité apparié (`scripts/ecart_apparie.py`) et coût hors cache
de `maintenance.csv`, en Faux LLM sur le Mini-corpus et son Scénario `minicorpus-maj-1`."""

import csv
import importlib.util
import json
import shutil
import sys
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from librarian_bench.cli import app
from librarian_bench.report.generer import generer_rapport
from librarian_bench.report.lecture import charger
from librarian_bench.report.scores import qualite, verdicts_oui_non
from librarian_bench.report.section_maintenance import ENTETE_MAINTENANCE, qualite_par_question
from librarian_bench.stats.bootstrap import graine_derivee, paired_bootstrap

RACINE = Path(__file__).resolve().parents[3]
MINI = RACINE / "corpora" / "minicorpus"
DONNEES: dict[str, Any] = {
    "experiment_id": "exp-10-6",
    "seed": 42,
    "profile": "test",
    "corpus": str(MINI / "corpus.yaml"),
    "questions": str(MINI / "questions.yaml"),
    "split": "test",
    "scenario": str(MINI / "scenario" / "scenario.yaml"),
    "tier": 20,
    "conditions": ["standard"],
    "retries": {"max_attempts": 1, "backoff_s": 0.0, "max_backoff_s": 0.0},
    "configurations": [
        {"id": "bm25", "architecture": "bm25_only"},
        {"id": "rag-naif", "architecture": "naive_rag", "params": {"embedder": {"name": "fake"}}},
    ],
}
COLONNES_10_6 = [
    "update_cost_uncached",
    "per_doc_cost_uncached",
    "update_cache_hits",
    "indexing_cost_uncached",
]


def _module() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "ecart_apparie", RACINE / "scripts" / "ecart_apparie.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["ecart_apparie"] = module
    spec.loader.exec_module(module)
    return module


ecart = _module()


@pytest.fixture(scope="module")
def run_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    base = tmp_path_factory.mktemp("run-10-6")
    home = base / "bench_home"
    home.mkdir()
    chemin = base / "exp.yaml"
    chemin.write_text(yaml.safe_dump(DONNEES, allow_unicode=True), encoding="utf-8")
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


def _maintenance(run_dir: Path) -> dict[str, dict[str, str]]:
    with (run_dir / "report" / "maintenance.csv").open(encoding="utf-8", newline="") as f:
        return {x["config_id"]: x for x in csv.DictReader(f)}


# --- Écart apparié ---------------------------------------------------------------------------


def _vecteur(ex: Any, config: str) -> dict[str, bool]:
    """Oracle indépendant de `qualite_par_question` : Qualité notée depuis `scores.qualite` et
    `verdicts_oui_non`, Condition standard, Palier 20, après mise à jour, Réponses `ok` non
    contaminées."""
    sortie: dict[str, bool] = {}
    for a in ex.reponses.values():
        if (a.config_id, a.condition, a.tier, a.phase, a.status) != (
            config, "standard", 20, "after_update", "ok"
        ):  # fmt: skip
            continue
        q = ex.jeu.get(a.question_id)
        if q is None or q.contaminated_by:
            continue
        oui = qualite(q, verdicts_oui_non(ex, a.answer_id))
        if oui is not None:
            sortie[q.id] = oui
    return sortie


def test_ecart_egal_au_bootstrap_apparie_sur_les_questions_communes(run_dir: Path) -> None:
    r = ecart.calculer_ecart(run_dir, "rag-naif", "bm25")
    ex = charger(run_dir)
    va, vb = _vecteur(ex, "rag-naif"), _vecteur(ex, "bm25")
    assert va == qualite_par_question(ex, "rag-naif", 20, "after_update")
    communes = sorted(set(va) & set(vb))
    assert communes and r["questions"] == communes and r["n_common"] == len(communes)
    graine = graine_derivee(42, "rag-naif", "bm25", "minicorpus-maj-1")
    attendu = paired_bootstrap(
        [float(va[q]) for q in communes],
        [float(vb[q]) for q in communes],
        seed=graine,
        n_resamples=2000,
        confidence=0.95,
    )
    assert attendu is not None
    assert (r["diff"], r["ci_low"], r["ci_high"], r["p_value"]) == (
        attendu.diff,
        attendu.low,
        attendu.high,
        attendu.p_value,
    )
    assert r["seed"] == graine and r["confidence"] == 0.95 and r["n_resamples"] == 2000
    assert r["quality_a"] - r["quality_b"] == pytest.approx(r["diff"], abs=1e-12)
    assert r["ci_low"] <= r["diff"] <= r["ci_high"]
    assert r["run_id"] == run_dir.name and r["experiment_id"] == "exp-10-6"
    assert (r["scenario_id"], r["a"], r["b"], r["condition"], r["phase"], r["tier"]) == (
        "minicorpus-maj-1",
        "rag-naif",
        "bm25",
        "standard",
        "after_update",
        20,
    )


def test_ecart_exclut_les_questions_contaminees_et_non_ok(run_dir: Path) -> None:
    ex = charger(run_dir)
    r = ecart.calculer_ecart(run_dir, "rag-naif", "bm25")
    for q in r["questions"]:
        assert not ex.jeu[q].contaminated_by
        reponses = [
            a
            for a in ex.reponses.values()
            if a.question_id == q and a.phase == "after_update" and a.condition == "standard"
        ]
        assert {a.config_id for a in reponses if a.status == "ok"} >= {"rag-naif", "bm25"}


def test_ecart_antisymetrique_et_phase_base(run_dir: Path) -> None:
    ab = ecart.calculer_ecart(run_dir, "rag-naif", "bm25")
    ba = ecart.calculer_ecart(run_dir, "bm25", "rag-naif")
    assert ba["diff"] == pytest.approx(-ab["diff"], abs=1e-12)
    assert ba["seed"] == graine_derivee(42, "bm25", "rag-naif", "minicorpus-maj-1")
    base = ecart.calculer_ecart(run_dir, "rag-naif", "bm25", phase="base")
    assert base["phase"] == "base" and base["seed"] == ab["seed"]


def test_sortie_json_deterministe(run_dir: Path, tmp_path: Path) -> None:
    sorties = [tmp_path / "un" / "ecart.json", tmp_path / "deux.json"]
    for s in sorties:
        args = [str(run_dir), "--a", "rag-naif", "--b", "bm25", "--sortie", str(s)]
        assert ecart.main(args) == 0
    octets = sorties[0].read_bytes()
    assert octets == sorties[1].read_bytes() and octets.endswith(b"}\n") and b"\r" not in octets
    lu = json.loads(octets)
    assert list(lu) == sorted(lu)
    assert lu == ecart.calculer_ecart(run_dir, "rag-naif", "bm25")


def test_sortie_stdout(run_dir: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ecart.main([str(run_dir), "--a", "rag-naif", "--b", "bm25"]) == 0
    assert json.loads(capsys.readouterr().out)["a"] == "rag-naif"


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--a", "pageindex", "--b", "bm25"], "Configuration inconnue : pageindex"),
        (["--a", "rag-naif", "--b", "bm25", "--tier", "99"], "aucune Réponse au Palier 99"),
    ],
)
def test_erreurs_code_2(
    run_dir: Path, capsys: pytest.CaptureFixture[str], args: list[str], message: str
) -> None:
    assert ecart.main([str(run_dir), *args]) == 2
    assert message in capsys.readouterr().err


def test_sans_scenario_erreur(run_dir: Path, tmp_path: Path) -> None:
    copie = tmp_path / "copie"
    shutil.copytree(run_dir, copie)
    resolue = copie / "experiment.resolved.yaml"
    brut = yaml.safe_load(resolue.read_text(encoding="utf-8"))
    brut["scenario"] = None
    resolue.write_text(yaml.safe_dump(brut, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ecart.EcartImpossible, match="aucun Scénario"):
        ecart.calculer_ecart(copie, "rag-naif", "bm25")


def test_dossier_illisible_code_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert ecart.main([str(tmp_path), "--a", "x", "--b", "y"]) == 2
    assert "erreur" in capsys.readouterr().err


# --- Coût hors cache de maintenance.csv ------------------------------------------------------


def test_colonnes_ajoutees_en_fin_sans_toucher_les_autres(run_dir: Path) -> None:
    assert ENTETE_MAINTENANCE[-4:] == COLONNES_10_6
    assert ENTETE_MAINTENANCE[:36][-1] == "mcnemar_p" and len(ENTETE_MAINTENANCE) == 40
    for m in _maintenance(run_dir).values():
        # Faux LLM : aucun coût API réel, donc hors cache nul
        assert m["update_cost_uncached"] == "0.000000"
        assert m["indexing_cost_uncached"] == "0.000000"
        assert m["per_doc_cost_uncached"] == "0.000000"
        assert int(m["update_cache_hits"]) >= 0


def _span(config: str, post: str, phase: str, **champs: Any) -> dict[str, Any]:
    return {
        "name": "llm.call",
        "wl.config_id": config,
        "wl.post": post,
        "wl.phase": phase,
        "wl.condition": "standard",
        "wl.tier": 20,
        "wl.kind": "llm",
        "wl.currency": "EUR",
        "gen_ai.provider.name": "anthropic",
        **champs,
    }


def test_cout_hors_cache_et_hits_du_poste_update(run_dir: Path, tmp_path: Path) -> None:
    copie = tmp_path / "copie"
    shutil.copytree(run_dir, copie)
    avant = _maintenance(copie)["bm25"]
    spans = [
        # appel servi par le Cache : coût 0, coût hors cache porté
        _span(
            "bm25",
            "update",
            "after_update",
            **{"wl.cost": "0", "wl.cost_uncached": "0.30", "wl.llm_cache_hit": True},
        ),  # fmt: skip
        _span("bm25", "update", "after_update", **{"wl.cost": "0.06", "wl.cost_uncached": "0.06"}),
        # appel repris : ni hit ni coût hors cache (déjà porté par l'appel d'origine)
        _span(
            "bm25",
            "update",
            "after_update",
            **{
                "wl.cost": "0.06",
                "wl.cost_uncached": "0.06",
                "wl.llm_cache_hit": True,
                "wl.resumed": True,
            },
        ),  # fmt: skip
        # sans `wl.cost_uncached` : `wl.cost` fait foi
        _span("bm25", "indexing", "base", **{"wl.cost": "0.50"}),
        # Faux LLM : jamais dans le hors cache
        _span(
            "bm25",
            "update",
            "after_update",
            **{"wl.cost": "9", "wl.cost_uncached": "9", "gen_ai.provider.name": "fake"},
        ),  # fmt: skip
    ]
    with (copie / "traces.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        for s in spans:
            f.write(json.dumps(s) + "\n")
    generer_rapport(copie)
    m = _maintenance(copie)["bm25"]
    assert m["update_cost_uncached"] == "0.360000"
    assert m["per_doc_cost_uncached"] == "0.120000"  # 3 Documents changés
    assert m["indexing_cost_uncached"] == "0.500000"
    assert int(m["update_cache_hits"]) == int(avant["update_cache_hits"]) + 1
    # le coût réel reste `wl.cost` (avec la reprise) : la nouvelle colonne ne le change pas
    assert Decimal(m["update_cost_real"]) == Decimal(avant["update_cost_real"]) + Decimal("0.12")
    autres = {k: v for k, v in _maintenance(copie)["rag-naif"].items()}
    assert autres == _maintenance(run_dir)["rag-naif"]
