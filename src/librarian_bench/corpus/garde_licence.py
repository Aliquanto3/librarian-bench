"""Garde des chemins qui reçoivent des fichiers sous licence restreinte (FR-62, AD-19).

Même logique fail-closed que `_verifier_droits` de `corpus/declare.py` : un chemin situé dans
un arbre git doit y être ignoré (`git check-ignore`) et ne contenir aucun fichier suivi
(`git ls-files`) ; une erreur de git (absent, dépôt refusé) refuse. Seul le cas « aucun `.git`
dans les ancêtres », constaté sans git, est accepté sans appel à git.

`verifier_hors_suivi_git` sert à `librarian-bench installer --lecteur` (dossier des modèles,
story 11.1, temps 1). Le temps 2 l'applique aux sorties des Parsers à `licence_sortie` non
nulle : `garder_parser` à `LIBRARIAN_BENCH_HOME` (cache de parsing, caches d'index, Exécutions),
`garder_sortie` à un chemin de sortie choisi hors de ce dossier, `garder_experience` aux
Configurations d'une Expérience. Un Parser sans `licence_sortie` ne lance jamais git.
"""

from collections.abc import Iterable
from pathlib import Path

from librarian_bench import registry
from librarian_bench.compat import dossier_home
from librarian_bench.config.experiment import ResolvedExperiment
from librarian_bench.core.errors import ConfigError
from librarian_bench.corpus.declare import _depot_englobant, _git, declare

CONSEIL_HOME = (
    "placez LIBRARIAN_BENCH_HOME hors de tout dépôt git, ou dans un dossier ignoré "
    "(.gitignore) sans fichier suivi"
)
CONSEIL_SORTIE = (
    "choisissez une sortie hors de tout dépôt git, ou dans un dossier ignoré (.gitignore) "
    "sans fichier suivi"
)


def verifier_hors_suivi_git(
    chemin: Path, sujet: str, conseil: str, *, dossier: bool = False
) -> Path | None:
    """Refuse (`ConfigError`) un `chemin` suivi ou suivable par git ; rend le dépôt englobant,
    ou `None` hors de tout dépôt.

    `sujet` ouvre le message (« le dossier des modèles du lecteur ocria_nano »), `conseil` le
    termine. Le chemin peut ne pas exister encore (ou être un fichier) : git est lancé depuis
    son plus proche dossier existant. `dossier` : le chemin désigne un dossier, même s'il
    n'existe pas encore ; git le reçoit alors avec une barre finale, pour qu'un motif réservé
    aux dossiers (`etat/`, comme `.librarian-bench/`) l'ignore.
    """
    chemin = Path(chemin).absolute()
    depot = _depot_englobant(chemin)
    if depot is None:
        return None
    existant = next(p for p in (chemin, *chemin.parents) if p.is_dir())
    cible = chemin.as_posix() + "/" if dossier or chemin.is_dir() else str(chemin)
    ignore = _git(existant, "check-ignore", "-q", "--", cible)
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


def _nom_de_classe(cls: type) -> str:
    registry.discover()
    return next(
        (n for n in registry.names("parser") if registry.get("parser", n) is cls), cls.__name__
    )


def _defauts_auto() -> tuple[str, ...]:
    """Parsers par défaut enregistrés ; un défaut non encore disponible (`html`) ne produit
    rien, et `parsers_par_format` le refuse de son côté."""
    # Import différé : `ingest` importe ce module (`instancier_parser`).
    from librarian_bench.corpus.ingest import AUTO

    enregistres = set(registry.names("parser"))
    return tuple(sorted(set(AUTO.values()) & enregistres))


def licences_parser(parser: str | type) -> dict[str, str]:
    """`{nom: licence}` des Parsers à `licence_sortie` non nulle parmi ceux de `parser` : une
    classe de Parser, ou un nom simple ou composite (`markdown+ocria_nano`) ; `auto` désigne les
    Parsers par défaut enregistrés de tous les formats. `ConfigError` pour un nom explicite non
    enregistré."""
    if isinstance(parser, type):
        licence = getattr(parser, "licence_sortie", None)
        return {_nom_de_classe(parser): licence} if licence else {}
    registry.discover()
    noms = _defauts_auto() if parser == "auto" else tuple(sorted(set(parser.split("+"))))
    resultat: dict[str, str] = {}
    for nom in noms:
        licence = getattr(registry.get("parser", nom), "licence_sortie", None)
        if licence:
            resultat[nom] = licence
    return resultat


def garder_parser(parser: str | type, bench_home: Path | None = None) -> None:
    """Refuse (`ConfigError`) un Parser à `licence_sortie` non nulle si `LIBRARIAN_BENCH_HOME`
    (`bench_home`, défaut `dossier_home()`) est suivi ou suivable par git ; le message donne le
    chemin et la licence. Sans licence restreinte : rien, et aucun appel à git."""
    licences = licences_parser(parser)
    if not licences:
        return
    home = bench_home or dossier_home()
    for nom, licence in sorted(licences.items()):
        sujet = (
            f"sorties du Parser « {nom} » sous licence restreinte ({licence}) dans "
            "LIBRARIAN_BENCH_HOME"
        )
        verifier_hors_suivi_git(home, sujet, CONSEIL_HOME, dossier=True)


def garder_sortie(parser: str | type, chemin: Path, *, dossier: bool = False) -> None:
    """Même garde pour un chemin de sortie hors de `LIBRARIAN_BENCH_HOME` (`--sortie`) qui
    reçoit un fichier dérivé des sorties de `parser` ; `dossier` : comme pour
    `verifier_hors_suivi_git`. Sans licence restreinte : rien."""
    for nom, licence in sorted(licences_parser(parser).items()):
        sujet = f"sortie dérivée du Parser « {nom} » sous licence restreinte ({licence})"
        verifier_hors_suivi_git(chemin, sujet, CONSEIL_SORTIE, dossier=dossier)


def licences_configurations(experience: ResolvedExperiment) -> dict[str, dict[str, str]]:
    """`{config_id: {parser: licence}}` des Configurations à Parser restreint.

    Un Parser résolu (Exécution existante : `experiment.resolved.yaml`) est lu tel quel ;
    `parser: auto` se résout comme au `run` (`parsers_par_format` sur les formats du Corpus),
    seulement si un Parser par défaut est restreint : sinon aucun format ne peut en donner un,
    et le Corpus n'est pas lu."""
    resultat: dict[str, dict[str, str]] = {}
    resolu_auto: str | None = None
    for c in experience.configurations:
        nom = c.parser.name
        if nom == "auto":
            if not licences_parser("auto"):
                continue
            if resolu_auto is None:
                from librarian_bench.corpus.ingest import nom_parser_resolu, parsers_par_format

                formats = declare(Path(experience.corpus)).formats
                resolu_auto = nom_parser_resolu(parsers_par_format(formats, "auto"))
            nom = resolu_auto
        licences = licences_parser(nom)
        if licences:
            resultat[c.id] = licences
    return resultat


def garder_experience(
    experiences: ResolvedExperiment | Iterable[ResolvedExperiment],
    bench_home: Path | None = None,
    sorties: Iterable[Path | None] = (),
) -> dict[str, dict[str, str]]:
    """`garder_parser`, puis `garder_sortie` pour chaque chemin non nul de `sorties`, sur les
    Parsers restreints des Configurations ; rend leurs `licences_configurations` réunies."""
    liste = [experiences] if isinstance(experiences, ResolvedExperiment) else list(experiences)
    par_config: dict[str, dict[str, str]] = {}
    for e in liste:
        for cid, licences in licences_configurations(e).items():
            par_config.setdefault(cid, {}).update(licences)
    if par_config:
        noms = "+".join(sorted({n for licences in par_config.values() for n in licences}))
        garder_parser(noms, bench_home)
        for chemin in sorties:
            if chemin is not None:
                garder_sortie(noms, chemin)
    return par_config
