"""Garde des chemins qui reçoivent des fichiers sous licence restreinte (FR-62, AD-19).

Même logique fail-closed que `_verifier_droits` de `corpus/declare.py` : un chemin situé dans
un arbre git doit y être ignoré (`git check-ignore`) et ne contenir aucun fichier suivi
(`git ls-files`) ; une erreur de git (absent, dépôt refusé) refuse. Seul le cas « aucun `.git`
dans les ancêtres », constaté sans git, est accepté sans appel à git.

Story 11.1, temps 1 : appelée par `librarian-bench installer --lecteur` pour le dossier des
modèles. Le temps 2 l'étend aux sorties des Parsers à `licence_sortie` non nulle.
"""

from pathlib import Path

from librarian_bench.core.errors import ConfigError
from librarian_bench.corpus.declare import _depot_englobant, _git


def verifier_hors_suivi_git(chemin: Path, sujet: str, conseil: str) -> Path | None:
    """Refuse (`ConfigError`) un `chemin` suivi ou suivable par git ; rend le dépôt englobant,
    ou `None` hors de tout dépôt.

    `sujet` ouvre le message (« le dossier des modèles du lecteur ocria_nano »), `conseil` le
    termine. Le chemin peut ne pas exister encore (ou être un fichier) : git est lancé depuis
    son plus proche dossier existant.
    """
    chemin = Path(chemin).absolute()
    depot = _depot_englobant(chemin)
    if depot is None:
        return None
    existant = next(p for p in (chemin, *chemin.parents) if p.is_dir())
    ignore = _git(existant, "check-ignore", "-q", "--", str(chemin))
    if ignore is None or ignore.returncode not in (0, 1):
        detail = "git introuvable" if ignore is None else ignore.stderr.strip()
        raise ConfigError(
            "path",
            f"{sujet} : {chemin} est dans le dépôt {depot}, mais git ne peut pas vérifier "
            f"qu'il est ignoré ({detail}) ; {conseil}",
        )
    if ignore.returncode != 0:
        raise ConfigError(
            "path",
            f"{sujet} : {chemin} est dans le dépôt git {depot} sans y être ignoré ; {conseil}",
        )
    suivis = _git(existant, "ls-files", "--", str(chemin))
    if suivis is None or suivis.returncode != 0 or suivis.stdout.strip():
        raise ConfigError(
            "path",
            f"{sujet} : {chemin} est ignoré mais des fichiers y sont déjà suivis par git ; "
            f"retirez-les de l'index (git rm --cached) ; {conseil}",
        )
    return depot
