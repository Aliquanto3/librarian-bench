"""Garde des chemins sous licence restreinte (story 11.1, temps 1) : même logique fail-closed que
`_verifier_droits` (AD-19), sur de vrais dépôts git temporaires."""

import subprocess
from pathlib import Path

import pytest

from librarian_bench.core.errors import ConfigError
from librarian_bench.corpus.garde_licence import verifier_hors_suivi_git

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
