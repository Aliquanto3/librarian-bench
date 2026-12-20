"""Garde des chemins sous licence restreinte (story 11.1) : même logique fail-closed que
`_verifier_droits` (AD-19), sur de vrais dépôts git temporaires."""

import re
import subprocess
from pathlib import Path

import pytest

from librarian_bench.components.parsers.ocria_nano import OcriaNanoParser
from librarian_bench.config.experiment import Configuration, ResolvedExperiment
from librarian_bench.core.errors import ConfigError
from librarian_bench.corpus.declare import declare
from librarian_bench.corpus.garde_licence import (
    CONSEIL_HOME,
    CONSEIL_SORTIE,
    garder_experience,
    garder_parser,
    garder_sortie,
    licences_configurations,
    licences_parser,
    verifier_hors_suivi_git,
)
from librarian_bench.corpus.ingest import ingest, instancier_parser
from librarian_bench.ports.components import ComponentSpec

SUJET = "le dossier des modèles du lecteur essai"
CONSEIL = "placez-le hors du dépôt"


def _git(depot: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(depot), *args], check=True, capture_output=True)  # noqa: S603, S607


def _depot(racine: Path) -> Path:
    racine.mkdir(parents=True, exist_ok=True)
    _git(racine, "init", "-q")
    return racine


def test_hors_de_tout_depot_accepte(tmp_path: Path) -> None:
    assert verifier_hors_suivi_git(tmp_path / "home" / "modeles", SUJET, CONSEIL) is None


def test_dans_un_depot_sans_etre_ignore_refuse(tmp_path: Path) -> None:
    depot = _depot(tmp_path / "depot")
    cible = depot / "etat" / "modeles"
    with pytest.raises(ConfigError) as e:
        verifier_hors_suivi_git(cible, SUJET, CONSEIL)
    assert e.value.message == (
        f"{SUJET} : {cible} est dans le dépôt git {depot} sans y être ignoré ; {CONSEIL}"
    )
    assert not cible.exists()  # rien créé


def test_ignore_sans_fichier_suivi_accepte_meme_inexistant(tmp_path: Path) -> None:
    depot = _depot(tmp_path / "depot")
    (depot / ".gitignore").write_text("etat/\n", encoding="utf-8")
    assert verifier_hors_suivi_git(depot / "etat" / "modeles" / "x", SUJET, CONSEIL) == depot
    (depot / "etat").mkdir()
    assert verifier_hors_suivi_git(depot / "etat", SUJET, CONSEIL) == depot


def test_ignore_mais_contenant_un_fichier_suivi_refuse(tmp_path: Path) -> None:
    depot = _depot(tmp_path / "depot")
    (depot / "etat").mkdir()
    (depot / "etat" / "poids.onnx").write_bytes(b"x")
    _git(depot, "add", "etat/poids.onnx")
    (depot / ".gitignore").write_text("etat/\n", encoding="utf-8")
    # git ne tient pas pour ignoré un dossier qui contient un fichier suivi (refus par
    # `check-ignore`) ; `ls-files` couvre les autres cas : refus dans les deux branches.
    with pytest.raises(ConfigError, match="sans y être ignoré|déjà suivis par git"):
        verifier_hors_suivi_git(depot / "etat", SUJET, CONSEIL)
    with pytest.raises(ConfigError, match="sans y être ignoré|déjà suivis par git"):
        verifier_hors_suivi_git(depot / "etat" / "poids.onnx", SUJET, CONSEIL)


def test_git_introuvable_dans_un_depot_refuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    depot = _depot(tmp_path / "depot")
    (depot / ".gitignore").write_text("etat/\n", encoding="utf-8")
    monkeypatch.setenv("PATH", str(tmp_path / "vide"))  # aucun exécutable `git` trouvable
    with pytest.raises(ConfigError) as e:
        verifier_hors_suivi_git(depot / "etat", SUJET, CONSEIL)
    assert "git ne peut pas vérifier qu'il est ignoré (git introuvable)" in e.value.message
    assert e.value.message.endswith(CONSEIL)


# -- temps 2 : garde de licence par Parser (FR-62) ---------------------------------------------

LICENCE = "OCRia-nano Model License (OpenRAIL-M modifiée)"


def _corpus_pdf(racine: Path) -> Path:
    """Corpus d'un PDF d'une page, hors de tout dépôt git."""
    from fpdf import FPDF

    (racine / "docs").mkdir(parents=True)
    pdf = FPDF()
    pdf.add_page()
    (racine / "docs" / "scan.pdf").write_bytes(bytes(pdf.output()))
    chemin = racine / "corpus.yaml"
    chemin.write_text(
        "corpus_id: scans\npath: docs\nlang: fr\nlicense: CC-BY-4.0\npublishable: true\n"
        "volatility: low\n",
        encoding="utf-8",
    )
    return chemin


def test_licences_parser_classe_nom_composite_et_auto() -> None:
    assert licences_parser("ocria_nano") == {"ocria_nano": LICENCE}
    assert licences_parser(OcriaNanoParser) == {"ocria_nano": LICENCE}
    assert licences_parser("markdown+ocria_nano") == {"ocria_nano": LICENCE}
    assert licences_parser("pdf_text") == {}
    assert licences_parser("auto") == {}  # aucun Parser par défaut n'est restreint
    with pytest.raises(ConfigError, match="inconnu"):
        licences_parser("absent")


def test_garder_parser_home_non_ignore_refuse_avec_chemin_et_licence(tmp_path: Path) -> None:
    depot = _depot(tmp_path / "depot")
    home = depot / "etat"
    with pytest.raises(ConfigError) as e:
        garder_parser("ocria_nano", home)
    assert e.value.message == (
        f"sorties du Parser « ocria_nano » sous licence restreinte ({LICENCE}) dans "
        f"LIBRARIAN_BENCH_HOME : {home} est dans le dépôt git {depot} sans y être ignoré ; "
        f"{CONSEIL_HOME}"
    )
    assert not home.exists()


def test_garder_parser_ignore_avec_fichier_suivi_refuse(tmp_path: Path) -> None:
    depot = _depot(tmp_path / "depot")
    (depot / "etat").mkdir()
    (depot / "etat" / "trace.json").write_text("{}", encoding="utf-8")
    _git(depot, "add", "etat/trace.json")
    (depot / ".gitignore").write_text("etat/\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="sans y être ignoré|déjà suivis par git") as e:
        garder_parser(OcriaNanoParser, depot / "etat")
    assert LICENCE in e.value.message and str(depot / "etat") in e.value.message


def test_garder_parser_ignore_sans_suivi_ou_hors_depot_accepte(tmp_path: Path) -> None:
    depot = _depot(tmp_path / "depot")
    (depot / ".gitignore").write_text("etat/\n", encoding="utf-8")
    garder_parser("ocria_nano", depot / "etat")
    garder_parser("ocria_nano", tmp_path / "libre" / "home")


def test_parser_sans_licence_ne_lance_pas_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Dépôt non ignoré et git introuvable : seul le Parser restreint appelle git (et refuse)."""
    depot = _depot(tmp_path / "depot")
    monkeypatch.setenv("PATH", str(tmp_path / "vide"))
    garder_parser("pdf_text", depot / "etat")
    garder_sortie("markdown", depot / "sortie")
    with pytest.raises(ConfigError, match=r"git introuvable"):
        garder_parser("ocria_nano", depot / "etat")


def test_garder_sortie_meme_garde_sur_le_chemin(tmp_path: Path) -> None:
    depot = _depot(tmp_path / "depot")
    sortie = depot / "profils" / "corpus_profile.json"
    with pytest.raises(ConfigError) as e:
        garder_sortie("ocria_nano", sortie)
    assert e.value.message == (
        f"sortie dérivée du Parser « ocria_nano » sous licence restreinte ({LICENCE}) : "
        f"{sortie} est dans le dépôt git {depot} sans y être ignoré ; {CONSEIL_SORTIE}"
    )
    garder_sortie("ocria_nano", tmp_path / "libre" / "profil.json")


def test_instancier_parser_garde_puis_instance(tmp_path: Path) -> None:
    depot = _depot(tmp_path / "depot")
    with pytest.raises(ConfigError, match=re.escape(LICENCE)):
        instancier_parser("ocria_nano", bench_home=depot / "etat")
    with pytest.raises(ConfigError, match=re.escape(LICENCE)):
        instancier_parser(OcriaNanoParser, bench_home=depot / "etat")
    assert isinstance(
        instancier_parser("ocria_nano", bench_home=tmp_path / "home"), OcriaNanoParser
    )
    # Un Parser sans licence s'instancie même dans un dépôt non ignoré.
    assert (
        type(instancier_parser("pdf_text", bench_home=depot / "etat")).__name__ == "PdfTextParser"
    )


@pytest.mark.parametrize("cache_plein", [False, True])
def test_ingest_refuse_avant_le_cache(tmp_path: Path, cache_plein: bool) -> None:
    """Cache de parsing vide ou déjà rempli : refus avant toute lecture ou écriture."""
    corpus = declare(_corpus_pdf(tmp_path / "corpus"))
    depot = _depot(tmp_path / "depot")
    home = depot / "etat"
    fichier = home / "parse_cache" / "ocria_nano" / f"{corpus.documents[0].doc_id}.json"
    if cache_plein:
        fichier.parent.mkdir(parents=True)
        fichier.write_text('{"parser_version": "x", "document": {}}', encoding="utf-8")
    avant = sorted(p.relative_to(depot) for p in depot.rglob("*") if ".git" not in p.parts)
    with pytest.raises(ConfigError) as e:
        ingest(corpus, "ocria_nano", bench_home=home)
    assert str(home) in e.value.message and LICENCE in e.value.message
    apres = sorted(p.relative_to(depot) for p in depot.rglob("*") if ".git" not in p.parts)
    assert apres == avant  # rien créé (ni cache, ni dossier)
    assert fichier.exists() is cache_plein


def test_ingest_parser_sans_licence_dans_un_depot_inchange(tmp_path: Path) -> None:
    corpus = declare(_corpus_pdf(tmp_path / "corpus"))
    home = _depot(tmp_path / "depot") / "etat"
    parse = ingest(corpus, "pdf_text", bench_home=home)
    assert len(parse.documents) == 1
    assert (home / "parse_cache" / "pdf_text").is_dir()


def test_garder_experience_auto_ne_lit_pas_le_corpus(tmp_path: Path) -> None:
    """`auto` sans Parser par défaut restreint : aucune lecture du Corpus (chemin absent)."""
    brut = ResolvedExperiment.model_construct(
        corpus=str(tmp_path / "absent" / "corpus.yaml"),
        configurations=(
            Configuration(id="a", architecture="bm25_only"),
            Configuration(
                id="b", architecture="bm25_only", parser=ComponentSpec(name="ocria_nano")
            ),
        ),
    )
    assert licences_configurations(brut) == {"b": {"ocria_nano": LICENCE}}
    depot = _depot(tmp_path / "depot")
    with pytest.raises(ConfigError, match=re.escape(LICENCE)):
        garder_experience(brut, depot / "etat")
    with pytest.raises(ConfigError, match="sortie dérivée"):
        garder_experience(brut, tmp_path / "home", [None, depot / "calibration.json"])
    assert garder_experience(brut, tmp_path / "home", [tmp_path / "c.json"]) == {
        "b": {"ocria_nano": LICENCE}
    }
