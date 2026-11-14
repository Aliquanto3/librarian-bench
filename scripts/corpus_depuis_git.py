"""Corpus `doc-projet` tiré de l'historique git de LibrarianBench (story 10.1, FR-56).

La documentation du dépôt est figée à une révision de base (`docs/`), et un Scénario de mise à
jour (contracts §4.7) fait les changements réels jusqu'à une révision cible. Tout est lu par
`git ls-tree -r -z` et `git show` : ni checkout, ni stash, ni écriture dans l'index ou l'arbre de
travail du dépôt.

    uv run python scripts/corpus_depuis_git.py --base v0.2.0 --cible v0.3.0 --scenario maj-lot
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import yaml

from librarian_bench.core.errors import LibrarianBenchError
from librarian_bench.measure.tokenizers import make_tokenizer
from librarian_bench.ports.measure import Tokenizer

CORPUS_ID = "doc-projet"
MAX_DOCUMENTS = 60
MAX_TOKENS = 400_000
ENTETE_SCRIPT = "# Produit par scripts/corpus_depuis_git.py"
_ENTETE_BASE = "# Révision de base : "

JETON_CHEMIN = "<chemin-local>"
JETON_ADRESSE = "<adresse>"

# Caractère d'un segment de chemin : tout sauf blanc, guillemet, accent grave, parenthèse ou
# crochet fermant, barre verticale (cellule de tableau) ; une virgule n'en fait partie que collée
# à la suite (`a,b`), pas suivie d'un blanc (ponctuation).
_CAR = r"(?:[^\s\"'`«»)\]|,]|,(?=\S))"
# Suite d'un chemin : ses segments, puis tout mot qui suit une espace et contient un séparateur
# (`Mes Documents\a.md`). Un dernier mot sans séparateur (`Mes Documents`) n'est pas couvert ; le
# nom d'utilisateur l'est toujours.
_SUITE_CHEMIN = rf"{_CAR}*(?: {_CAR}*[\\/]{_CAR}*)*"
_NOM = r"[^\s/\"'`«»)\]|,]+"
_AVANT_POSIX = r"(?<![A-Za-z0-9.:/])"
# Une seule expression à alternatives, en une passe : `C:/Users/x` ne compte qu'une fois. Le
# lookbehind et le refus de `//` après le lecteur protègent les URL (`https://` intact).
MOTIF_CHEMIN_LOCAL = re.compile(
    r"(?:"
    rf"(?<![A-Za-z0-9])[A-Za-z]:[\\/](?![\\/])(?={_CAR})"  # lecteur Windows + nom
    rf"|{_AVANT_POSIX}/[a-z]/Users/"  # style /c/Users/
    rf"|{_AVANT_POSIX}/home/{_NOM}/"  # /home/<nom>/
    rf"|{_AVANT_POSIX}/Users/{_NOM}/"  # /Users/<nom>/
    rf"){_SUITE_CHEMIN}"
)
MOTIF_ADRESSE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
# URL réseau (tout schéma sauf `file:`) : laissée intacte, aucun motif ne s'applique dedans
# (`https://example.org/-/home/x`, `https://user@host.org`) ; `file:///C:/Users/…` est nettoyée.
MOTIF_URL = re.compile(r"\b(?![Ff][Ii][Ll][Ee]:)[A-Za-z][A-Za-z0-9+.-]*://[^\s\"'`<>)\]]+")
_MOTIF_NETTOYAGE = re.compile(
    rf"(?P<url>{MOTIF_URL.pattern})"
    rf"|(?P<chemin>{MOTIF_CHEMIN_LOCAL.pattern})"
    rf"|(?P<adresse>{MOTIF_ADRESSE.pattern})"
)

_IMPL = "_bmad-output/implementation-artifacts"
_PLAN = "_bmad-output/planning-artifacts"
# (motif du chemin POSIX, nom du Document ; None = nom du fichier).
REGLES: tuple[tuple[re.Pattern[str], str | None], ...] = (
    (re.compile(r"README\.md"), "README.md"),
    (re.compile(r"docs/[^/]+\.md"), None),
    (re.compile(rf"{_PLAN}/prds/prd-[^/]+/prd\.md"), "prd.md"),
    (re.compile(rf"{_PLAN}/prds/prd-[^/]+/addendum\.md"), "prd-addendum.md"),
    (
        re.compile(rf"{_PLAN}/architecture/architecture-[^/]+/ARCHITECTURE-SPINE\.md"),
        "architecture-spine.md",
    ),
    (re.compile(rf"{_PLAN}/architecture/architecture-[^/]+/contracts\.md"), "contracts.md"),
    (re.compile(rf"{_IMPL}/epic-[^/]+-context\.md"), None),
    (re.compile(rf"{_IMPL}/[89]-[^/]+\.md"), None),
)
_ORDRE_OP = {"add": 0, "modify": 1, "delete": 2}
_ID_SCENARIO = re.compile(r"^[a-z0-9-]+$")


class ErreurCorpus(Exception):
    """Erreur de production du corpus (message destiné à l'utilisateur)."""


# --- Fonctions pures --------------------------------------------------------------------------


def nom_document(chemin: str) -> str | None:
    """Nom du Document (`source_path`) d'un chemin du dépôt, ou None s'il n'est pas retenu."""
    for motif, nom in REGLES:
        if motif.fullmatch(chemin):
            return nom if nom is not None else chemin.rsplit("/", 1)[-1]
    return None


def selectionner(chemins: list[str]) -> dict[str, str]:
    """{nom du Document → chemin du dépôt} ; deux chemins de même nom : `ErreurCorpus`."""
    res: dict[str, str] = {}
    for chemin in sorted(chemins):
        nom = nom_document(chemin)
        if nom is None:
            continue
        if nom in res:
            raise ErreurCorpus(f"nom de Document en double {nom!r} : {res[nom]!r} et {chemin!r}")
        res[nom] = chemin
    return res


def nettoyer(texte: str) -> tuple[str, Counter[str]]:
    """Texte nettoyé (chemins locaux, adresses, fins de ligne) et remplacements par jeton."""
    compte: Counter[str] = Counter()

    def _remplacer(m: re.Match[str]) -> str:
        if m.lastgroup == "url":
            return m.group(0)
        jeton = JETON_CHEMIN if m.lastgroup == "chemin" else JETON_ADRESSE
        compte[jeton] += 1
        return jeton

    texte = texte.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    texte = _MOTIF_NETTOYAGE.sub(_remplacer, texte)
    return texte.rstrip("\n") + "\n", compte


def id_operation(op: str, nom: str) -> str:
    """Id stable par Document : `<op>-<nom sans extension>`, blancs remplacés par `-`."""
    racine = PurePosixPath(nom).stem
    return f"{op}-{re.sub(r'\s+', '-', racine)}"


def calculer_operations(
    base: dict[str, str], cible: dict[str, str], scenario: str
) -> list[dict[str, str]]:
    """Opérations add / modify / delete de `base` vers `cible` ({nom → texte nettoyé}).

    Triées par nom puis add / modify / delete ; id stable par Document (`id_operation`)."""
    brutes: list[tuple[str, str]] = []
    for nom in cible.keys() - base.keys():
        brutes.append((nom, "add"))
    for nom in cible.keys() & base.keys():
        if cible[nom] != base[nom]:
            brutes.append((nom, "modify"))
    for nom in base.keys() - cible.keys():
        brutes.append((nom, "delete"))
    brutes.sort(key=lambda t: (t[0], _ORDRE_OP[t[1]]))
    ops: list[dict[str, str]] = []
    vus: dict[str, str] = {}
    for nom, op in brutes:
        ident = id_operation(op, nom)
        if ident in vus:
            raise ErreurCorpus(f"id d'opération en double {ident!r} : {vus[ident]!r} et {nom!r}")
        vus[ident] = nom
        entree = {"id": ident, "op": op}
        if op != "delete":
            entree["source"] = f"updates/{scenario}/{nom}"
        entree["target"] = nom
        ops.append(entree)
    return ops


def rendre_scenario(scenario: str, ops: list[dict[str, str]], sha_base: str, sha_cible: str) -> str:
    """YAML du Scénario, sans horodatage, avec un en-tête de commentaires."""
    corps = yaml.safe_dump(
        {
            "scenario_id": f"{CORPUS_ID}-{scenario}",
            "corpus_id": CORPUS_ID,
            "operations": ops,
        },
        allow_unicode=True,
        sort_keys=False,
        width=1000,
    )
    entete = (
        f"{ENTETE_SCRIPT} : ne pas modifier à la main.\n"
        f"# Scénario {scenario} du corpus doc-projet (contracts.md §4.7).\n"
        f"# Base : {sha_base}\n"
        f"# Cible : {sha_cible}\n"
        f"# Opérations : {len(ops)}\n"
    )
    return entete + corps


def rendre_corpus(sha_base: str) -> str:
    """`corpus.yaml` du corpus doc-projet."""
    return (
        f"{ENTETE_SCRIPT} : ne pas modifier à la main.\n"
        "# Origine : documentation de LibrarianBench tirée de l'historique git (README, docs/,\n"
        "# PRD, architecture, contextes d'epic, specs des stories 8.x et 9.x), nettoyée des\n"
        "# chemins locaux et des adresses électroniques.\n"
        f"{_ENTETE_BASE}{sha_base}\n"
        "# Licence : Apache-2.0, celle du dépôt LibrarianBench.\n"
        f"corpus_id: {CORPUS_ID}\n"
        "path: docs\n"
        "lang: fr\n"
        "license: Apache-2.0\n"
        "publishable: true\n"
        "volatility: medium\n"
    )


# --- Accès git (lecture seule) ----------------------------------------------------------------


def _git(depot: Path, *args: str) -> bytes:
    try:
        res = subprocess.run(  # noqa: S603
            ["git", "-C", str(depot), *args],  # noqa: S607
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise ErreurCorpus(f"git introuvable : {exc}") from exc
    if res.returncode != 0:
        detail = res.stderr.decode("utf-8", errors="replace").strip()
        raise ErreurCorpus(f"git {' '.join(args)} a échoué : {detail}")
    return res.stdout


def resoudre(depot: Path, rev: str) -> str:
    """SHA complet du commit `rev` ; révision inconnue : `ErreurCorpus`."""
    try:
        return _git(depot, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}").decode().strip()
    except ErreurCorpus:
        raise ErreurCorpus(f"révision inconnue : {rev!r}") from None


def lire_revision(depot: Path, sha: str) -> dict[str, str]:
    """{nom du Document → texte brut} des Documents retenus à la révision `sha`."""
    chemins = [
        c
        for c in _git(depot, "ls-tree", "-r", "-z", "--name-only", sha).decode("utf-8").split("\0")
        if c
    ]
    return {
        nom: _git(depot, "show", f"{sha}:{chemin}").decode("utf-8")
        for nom, chemin in selectionner(chemins).items()
    }


# --- Production -------------------------------------------------------------------------------


@dataclass
class Journal:
    base: str
    cible: str
    documents_base: int
    tokens_base: int
    documents_cible: int
    tokens_cible: int
    operations: Counter[str]
    remplacements: Counter[str] = field(default_factory=Counter)

    def lignes(self) -> list[str]:
        ops = ", ".join(f"{self.operations[o]} {o}" for o in _ORDRE_OP)
        rempl = ", ".join(f"{j} : {self.remplacements[j]}" for j in (JETON_CHEMIN, JETON_ADRESSE))
        return [
            f"Révisions : base {self.base[:7]}, cible {self.cible[:7]}",
            f"Base : {self.documents_base} Documents, {self.tokens_base} tokens",
            f"Cible : {self.documents_cible} Documents, {self.tokens_cible} tokens",
            f"Opérations : {ops}",
            f"Remplacements (fichiers écrits) : {rempl}",
        ]


def _fichiers_ordinaires(dossier: Path) -> list[Path]:
    """Fichiers ordinaires de `dossier` ; tout autre élément (sous-dossier, lien) : erreur."""
    if not dossier.exists():
        return []
    res = []
    for p in sorted(dossier.iterdir()):
        if p.is_symlink() or not p.is_file():
            raise ErreurCorpus(f"{p} n'est pas un fichier ordinaire : rien n'est écrit")
        res.append(p)
    return res


def _verifier_sortie(sortie: Path, sha_base: str, remplacer_base: bool) -> None:
    """Garde-fou : ne jamais vider un `docs/` qui n'a pas été produit par ce script."""
    corpus = sortie / "corpus.yaml"
    docs = sortie / "docs"
    lignes = corpus.read_text(encoding="utf-8").splitlines() if corpus.is_file() else None
    produit = lignes is not None and any(li.startswith(ENTETE_SCRIPT) for li in lignes)
    docs_plein = docs.is_dir() and any(docs.iterdir())
    if docs.exists() and not docs.is_dir():
        raise ErreurCorpus(f"{docs} n'est pas un dossier : rien n'est écrit")
    if lignes is not None and not produit:
        raise ErreurCorpus(
            f"{corpus} n'a pas été produit par scripts/corpus_depuis_git.py : rien n'est écrit"
        )
    if docs_plein and not produit:
        raise ErreurCorpus(
            f"{docs} n'est pas vide et {corpus} n'a pas été produit par ce script : "
            "rien n'est écrit (choisissez un autre --sortie)"
        )
    _fichiers_ordinaires(docs)
    if docs_plein and lignes is not None and not remplacer_base:
        base = next(
            (li.removeprefix(_ENTETE_BASE) for li in lignes if li.startswith(_ENTETE_BASE)), ""
        )
        if base.strip() != sha_base:
            raise ErreurCorpus(
                f"{docs} contient le corpus d'une autre base ({base.strip()[:7] or '?'}, "
                f"demandée {sha_base[:7]}) : rien n'est écrit (--remplacer-base pour la remplacer)"
            )


def _ecrire(chemin: Path, texte: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(texte.encode("utf-8"))


def produire(
    depot: Path,
    base: str,
    cible: str,
    scenario: str,
    sortie: Path,
    tokenizer: Tokenizer,
    *,
    remplacer_base: bool = False,
    max_documents: int = MAX_DOCUMENTS,
    max_tokens: int = MAX_TOKENS,
) -> Journal:
    """Écrit le corpus de la base et le Scénario `scenario` dans `sortie` ; renvoie le journal.

    Toutes les vérifications (révisions, noms, bornes, garde-fou) précèdent la première écriture.
    """
    if not _ID_SCENARIO.match(scenario):
        raise ErreurCorpus(f"identifiant de Scénario invalide : {scenario!r} (attendu [a-z0-9-]+)")
    sha_base, sha_cible = resoudre(depot, base), resoudre(depot, cible)
    textes_base: dict[str, str] = {}
    textes_cible: dict[str, str] = {}
    comptes_base: dict[str, Counter[str]] = {}
    comptes_cible: dict[str, Counter[str]] = {}
    for nom, brut in lire_revision(depot, sha_base).items():
        textes_base[nom], comptes_base[nom] = nettoyer(brut)
    for nom, brut in lire_revision(depot, sha_cible).items():
        textes_cible[nom], comptes_cible[nom] = nettoyer(brut)
    ops = calculer_operations(textes_base, textes_cible, scenario)
    if not ops:
        raise ErreurCorpus(
            f"aucune opération entre {sha_base[:7]} et {sha_cible[:7]} : Scénario vide refusé"
        )
    tokens_base = sum(tokenizer.count(t) for t in textes_base.values())
    tokens_cible = sum(tokenizer.count(t) for t in textes_cible.values())
    if max(len(textes_base), len(textes_cible)) > max_documents or (
        max(tokens_base, tokens_cible) > max_tokens
    ):
        raise ErreurCorpus(
            f"bornes dépassées : base {len(textes_base)} Documents et {tokens_base} tokens, "
            f"cible {len(textes_cible)} Documents et {tokens_cible} tokens "
            f"(bornes : {max_documents} Documents, {max_tokens} tokens) ; rien n'est écrit"
        )
    _verifier_sortie(sortie, sha_base, remplacer_base)
    updates = sortie / "scenario" / "updates" / scenario
    _fichiers_ordinaires(updates)

    remplacements: Counter[str] = Counter()
    docs = sortie / "docs"
    for p in _fichiers_ordinaires(docs):
        p.unlink()
    for nom, texte in textes_base.items():
        _ecrire(docs / nom, texte)
        remplacements.update(comptes_base[nom])
    _ecrire(sortie / "corpus.yaml", rendre_corpus(sha_base))
    for p in _fichiers_ordinaires(updates):
        p.unlink()
    for op in ops:
        if op["op"] != "delete":
            _ecrire(updates / op["target"], textes_cible[op["target"]])
            remplacements.update(comptes_cible[op["target"]])
    _ecrire(
        sortie / "scenario" / f"{scenario}.yaml",
        rendre_scenario(scenario, ops, sha_base, sha_cible),
    )
    return Journal(
        base=sha_base,
        cible=sha_cible,
        documents_base=len(textes_base),
        tokens_base=tokens_base,
        documents_cible=len(textes_cible),
        tokens_cible=tokens_cible,
        operations=Counter(op["op"] for op in ops),
        remplacements=remplacements,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Corpus doc-projet tiré de l'historique git (story 10.1)."
    )
    parser.add_argument("--base", required=True, help="révision de base (tag, SHA)")
    parser.add_argument("--cible", required=True, help="révision cible du Scénario")
    parser.add_argument("--scenario", required=True, help="identifiant du Scénario ([a-z0-9-]+)")
    parser.add_argument("--sortie", type=Path, default=Path("corpora/doc-projet"))
    parser.add_argument("--depot", type=Path, default=Path("."))
    parser.add_argument("--tokenizer", default="reference", help="reference (défaut) ou approx")
    parser.add_argument(
        "--remplacer-base", action="store_true", help="remplace un corpus d'une autre base"
    )
    args = parser.parse_args(argv)
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    try:
        journal = produire(
            args.depot,
            args.base,
            args.cible,
            args.scenario,
            args.sortie,
            make_tokenizer(args.tokenizer),
            remplacer_base=args.remplacer_base,
        )
    except (ErreurCorpus, LibrarianBenchError, UnicodeDecodeError, OSError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    print(f"Tokenizer : {args.tokenizer}")
    for ligne in journal.lignes():
        print(ligne)
    return 0


if __name__ == "__main__":
    sys.exit(main())
