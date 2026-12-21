"""Story 11.1, temps 2 (FR-62) : une Exécution au Faux LLM avec un faux moteur `ocria_nano`
dont le texte extrait porte une phrase sentinelle. Rapport sans texte de la Configuration
restreinte, paquet d'annotation refusé, garde de licence des commandes sur l'Exécution existante.

Aucun appel à LiteParse ni au réseau : le moteur est remplacé par un faux (`creer_moteur`, comme
dans `tests/unit/components/test_ocria_nano.py`) ; les dépôts git sont créés dans `tmp_path`.
"""

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from librarian_bench.cli import app
from librarian_bench.components.parsers import ocria_nano
from librarian_bench.config.lecteurs import dossier_paquet, lecteur
from librarian_bench.config.validate import validate_file
from librarian_bench.core.errors import ConfigError
from librarian_bench.evalset import io
from librarian_bench.evalset.freeze import geler
from librarian_bench.report.paquet import exporter_paquet
from librarian_bench.runner.execute import load_questions, run_experiment

MINI = Path(__file__).resolve().parents[3] / "corpora" / "minicorpus"
LICENCE = "OCRia-nano Model License (OpenRAIL-M modifiée)"
ENTETE = (
    f"Sorties sous licence restreinte ({LICENCE}) : ne publier que les scores, temps, mémoire "
    "et énergie"
)
SENTINELLE = "Le heron violet compte les lanternes du quai Zephyrin"


class _Faux:
    """Faux moteur LiteParse : chaque page lue porte la phrase sentinelle."""

    def lire_pages(self, raw: bytes, nb_pages: int) -> list[str]:
        return [f"{SENTINELLE}. Page {i}." for i in range(1, nb_pages + 1)]


def _git(depot: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(depot), *args], check=True, capture_output=True)  # noqa: S603, S607


def _fichiers(racine: Path) -> list[str]:
    return sorted(
        p.relative_to(racine).as_posix() for p in racine.rglob("*") if ".git" not in p.parts
    )


@pytest.fixture
def execution(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Exécution terminée : `ocr` (ocria_nano, faux moteur) et `num` (auto, soit pdf_text), sur
    les 4 PDF du Mini-corpus ; `LIBRARIAN_BENCH_HOME` hors de tout dépôt git (`arbre/home`)."""
    home = tmp_path / "arbre" / "home"
    home.mkdir(parents=True)
    monkeypatch.setenv("LIBRARIAN_BENCH_HOME", str(home))
    dossier_paquet(lecteur("ocria_nano"), home).mkdir(parents=True)
    monkeypatch.setattr(ocria_nano, "creer_moteur", lambda dossier: _Faux())

    corpus = tmp_path / "scans"
    (corpus / "docs").mkdir(parents=True)
    for pdf in sorted((MINI / "docs").glob("*.pdf")):
        shutil.copy(pdf, corpus / "docs" / pdf.name)
    (corpus / "corpus.yaml").write_text(
        "corpus_id: scans\npath: docs\nlang: fr\nlicense: CC-BY-4.0\npublishable: true\n"
        "volatility: low\n",
        encoding="utf-8",
    )
    source = io.load(MINI / "questions.yaml")
    gardees = tuple(
        q
        for q in source.questions
        if q.scenario_target is None and all(a.doc.endswith(".pdf") for a in q.reference_anchors)
    )
    jeu = source.model_copy(
        update={"corpus_id": "scans", "target_count": len(gardees), "questions": gardees}
    )
    io.save(corpus / "questions.yaml", geler(jeu.model_copy(update={"freeze": None})))

    donnees = {
        "experiment_id": "scans-11-1",
        "seed": 42,
        "profile": "test",
        "corpus": str(corpus / "corpus.yaml"),
        "questions": str(corpus / "questions.yaml"),
        "split": "test",
        "max_questions": 3,
        "retries": {"max_attempts": 1, "backoff_s": 0.0, "max_backoff_s": 0.0},
        "configurations": [
            {"id": "ocr", "architecture": "bm25_only", "parser": {"name": "ocria_nano"}},
            {"id": "num", "architecture": "bm25_only"},
        ],
    }
    exp = tmp_path / "exp.yaml"
    exp.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    resolue = validate_file(exp).resolved
    questions = load_questions(resolue)
    assert questions.questions
    issue = run_experiment(resolue, questions, bench_home=home)
    assert issue.status == "completed", issue
    return {"home": home, "run": issue.run_dir, "exp": exp, "corpus": corpus}


def _contient_sentinelle(racine: Path) -> list[str]:
    cle = SENTINELLE.encode("utf-8")
    return [p.name for p in racine.rglob("*") if p.is_file() and cle in p.read_bytes()]


def test_rapport_signale_la_licence_et_n_imprime_aucun_texte(
    execution: dict[str, Any], tmp_path: Path
) -> None:
    home, run = execution["home"], execution["run"]
    assert _contient_sentinelle(home / "parse_cache" / "ocria_nano")  # le test a du sens
    res = CliRunner().invoke(app, ["rapport", run.name])
    assert res.exit_code == 0, res.output
    rapport = (run / "report" / "report.md").read_text(encoding="utf-8")
    lignes = rapport.splitlines()
    assert lignes.count(ENTETE) == 1
    assert lignes.index(ENTETE) < lignes.index("## Expérience")  # dans l'en-tête
    mention = next(x for x in lignes if x.startswith("Configurations concernées"))
    assert "`ocr`" in mention and "`num`" not in mention
    assert _contient_sentinelle(run / "report") == []
    # L'autre Configuration garde son affichage : présente dans les scores.
    assert "| `num` |" in rapport and "| `ocr` |" in rapport


def test_annotations_refuse_la_configuration_restreinte(
    execution: dict[str, Any], tmp_path: Path
) -> None:
    run, vers = execution["run"], tmp_path / "paquet"
    res = CliRunner().invoke(app, ["annotations", "exporter", run.name, "--vers", str(vers)])
    assert res.exit_code == 2, res.output
    assert "paquet d'annotation refusé" in res.output
    assert f"ocr (ocria_nano : {LICENCE})" in res.output
    assert "num" not in res.output.split("refusé", 1)[1]
    assert not vers.exists()
    with pytest.raises(ConfigError, match="ocr"):
        exporter_paquet(run, vers, annotateurs=["anael"], bench_home=execution["home"])
    assert not vers.exists()


def test_commandes_refusees_si_home_suivable_par_git(
    execution: dict[str, Any], tmp_path: Path
) -> None:
    """`LIBRARIAN_BENCH_HOME` passe dans un dépôt git sans y être ignoré : chaque commande sort en
    code 2 avec le chemin et la licence, sans rien écrire ; `run` avant le préflight."""
    home, run, exp, corpus = (execution[k] for k in ("home", "run", "exp", "corpus"))
    _git(home.parent, "init", "-q")
    avant = _fichiers(home)
    sortie = tmp_path / "hors-depot"
    commandes = [
        ["run", str(exp)],
        ["run", str(exp), "--reprendre", run.name],
        ["rejuger", run.name, str(exp)],
        ["rapport", run.name],
        ["calibrer", str(exp), "--annotations", str(MINI / "annotations"), "--run", run.name],
        ["corpus", "profiler", str(corpus / "corpus.yaml"), "--parser", "ocria_nano",
         "--sortie", str(sortie)],
        ["corpus", "paliers", str(corpus / "corpus.yaml"), "--parser", "ocria_nano"],
        ["annotations", "exporter", run.name, "--vers", str(sortie / "paquet")],
    ]  # fmt: skip
    for commande in commandes:
        res = CliRunner().invoke(app, commande)
        assert res.exit_code == 2, (commande, res.output)
        if commande[0] != "annotations":  # refus du paquet, avant la garde
            assert str(home) in res.output and LICENCE in res.output, (commande, res.output)
            assert "sans y être ignoré" in res.output, (commande, res.output)
        assert "Préflight" not in res.output
    assert _fichiers(home) == avant  # ni cache, ni Exécution, ni Rapport
    assert not sortie.exists()


def test_home_ignore_accepte_sortie_suivable_refusee(
    execution: dict[str, Any], tmp_path: Path
) -> None:
    """`LIBRARIAN_BENCH_HOME` ignoré sans fichier suivi : accepté ; un `--sortie` dans un dépôt,
    hors de `LIBRARIAN_BENCH_HOME` et non ignoré, est refusé par la même garde."""
    home, run, exp, corpus = (execution[k] for k in ("home", "run", "exp", "corpus"))
    _git(home.parent, "init", "-q")
    (home.parent / ".gitignore").write_text("home/\n", encoding="utf-8")
    res = CliRunner().invoke(app, ["rapport", run.name])
    assert res.exit_code == 0, res.output

    profil = home.parent / "profils"
    res = CliRunner().invoke(
        app,
        ["corpus", "profiler", str(corpus / "corpus.yaml"), "--parser", "ocria_nano",
         "--sortie", str(profil)],
    )  # fmt: skip
    assert res.exit_code == 2, res.output
    assert "sortie dérivée du Parser « ocria_nano »" in res.output and LICENCE in res.output
    assert str(profil) in res.output
    assert not profil.exists()

    calibration = home.parent / "calibration.json"
    res = CliRunner().invoke(
        app,
        ["calibrer", str(exp), "--annotations", str(MINI / "annotations"), "--run", run.name,
         "--sortie", str(calibration)],
    )  # fmt: skip
    assert res.exit_code == 2, res.output
    assert "sortie dérivée" in res.output and str(calibration) in res.output
    assert not calibration.exists()
    assert not (home.parent / "calibration_verdicts.jsonl").exists()


def test_calibrer_sortie_garde_aussi_le_fichier_de_verdicts(
    execution: dict[str, Any],
) -> None:
    """`calibrer --sortie` écrit aussi `<nom>_verdicts.jsonl` (justifications des Juges) : un
    `.gitignore` qui n'ignore que `calibration.json` ne suffit pas (revue, temps 2, passe 1)."""
    home, run, exp = (execution[k] for k in ("home", "run", "exp"))
    _git(home.parent, "init", "-q")
    (home.parent / ".gitignore").write_text("home/\nout/calibration.json\n", encoding="utf-8")
    calibration = home.parent / "out" / "calibration.json"
    res = CliRunner().invoke(
        app,
        ["calibrer", str(exp), "--annotations", str(MINI / "annotations"), "--run", run.name,
         "--sortie", str(calibration)],
    )  # fmt: skip
    assert res.exit_code == 2, res.output
    assert "calibration_verdicts.jsonl" in res.output and "sans y être ignoré" in res.output
    assert "Préflight" not in res.output
    assert not calibration.parent.exists()


class _FauxEnPanne:
    """Faux moteur dont la panne (non `ValueError` : `ingest` la propage) cite la sentinelle."""

    def lire_pages(self, raw: bytes, nb_pages: int) -> list[str]:
        raise RuntimeError(f"panne : {SENTINELLE}")


def test_erreur_du_resolveur_reduite_a_sa_categorie(
    execution: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le Rapport relit le Corpus pour les Ancrages : une erreur du Parser restreint n'y paraît
    que par sa catégorie, jamais par son texte (FR-62)."""
    home, run = execution["home"], execution["run"]
    shutil.rmtree(home / "parse_cache" / "ocria_nano")  # forcer la relecture par le moteur
    monkeypatch.setattr(ocria_nano, "creer_moteur", lambda dossier: _FauxEnPanne())
    res = CliRunner().invoke(app, ["rapport", run.name])
    assert res.exit_code == 0, res.output
    rapport = (run / "report" / "report.md").read_text(encoding="utf-8")
    assert "Corpus indisponible pour les Ancrages (ocria_nano, base) : RuntimeError" in rapport
    assert _contient_sentinelle(run / "report") == []


def test_raison_d_inapplicabilite_masquee_pour_la_seule_configuration_restreinte(
    execution: dict[str, Any],
) -> None:
    run = execution["run"]
    (run / "applicability.json").write_text(
        json.dumps(
            {
                "ocr@after_update": {"architecture": "bm25_only", "reason": SENTINELLE},
                "num": {"architecture": "bm25_only", "reason": "raison publique"},
            }
        ),
        encoding="utf-8",
    )
    res = CliRunner().invoke(app, ["rapport", run.name])
    assert res.exit_code == 0, res.output
    rapport = (run / "report" / "report.md").read_text(encoding="utf-8")
    assert (
        "| `ocr@after_update` | `bm25_only` | masqué (sortie sous licence restreinte) |" in rapport
    )
    assert "| `num` | `bm25_only` | raison publique |" in rapport
    assert _contient_sentinelle(run / "report") == []
