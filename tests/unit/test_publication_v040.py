"""Garde-fous de la publication v0.4.0 (story 10.6) : version, fuites (chemin local, adresse,
dépense de développement) et chiffres de la page retrouvés dans les copies versionnées.

Les fichiers de la page (`docs/resultats-maintenance.md`, `docs/resultats-maintenance/*.csv`)
n'existent qu'après les Exécutions du `doc-projet` : les contrôles qui les lisent sautent tant
que la page manque ; une fois la page écrite, une copie absente fait échouer le test. Chaque
section `## ` de la page qui contient un tableau chiffré cite le `run_id` de ses chiffres : ses
cellules sont cherchées dans les seules copies de ce `run_id` (fichiers `<run_id>-*`)."""

import csv
import importlib.util
import json
import re
import sys
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

RACINE = Path(__file__).resolve().parents[2]
PAGE = RACINE / "docs" / "resultats-maintenance.md"
COPIES = RACINE / "docs" / "resultats-maintenance"
RECETTE = RACINE / "_bmad-output" / "implementation-artifacts" / "recette-v0.4.0.md"
NOTES_RELEASE = RACINE / "_bmad-output" / "implementation-artifacts" / "notes-release-v0.4.0.md"
VERSION = "0.4.0"
MOTIF_RUN_ID = re.compile(r"\b\d{8}-\d{6}-[0-9a-f]{6}\b")
_MOT_DEV = r"\b(?:sessions?|agents? de développement|Claude Code)\b"
_DEVISE = r"(?:US\s?\$|\$\s?US\b|CA\s?\$|\$|€|USD\b|EUR\b|CAD\b|dollars?\b|euros?\b)"
_MONTANT = rf"(?:\d+(?:[,.]\d+)?\s*{_DEVISE}|(?:US\s?\$|CA\s?\$|\$|€)\s*\d)"
# Mot-clé puis montant, ou montant puis mot-clé, à 60 caractères au plus sur la même ligne.
MOTIF_DEPENSE_DEV = re.compile(
    rf"{_MOT_DEV}[^\n]{{0,60}}?{_MONTANT}|{_MONTANT}[^\n]{{0,60}}?{_MOT_DEV}", re.IGNORECASE
)
# Chemins locaux que le motif partagé de 10.1 ne couvre pas (WSL, partage UNC) : gardés ici pour
# ne pas changer le nettoyage du corpus livré.
MOTIF_CHEMIN_LOCAL_EN_PLUS = re.compile(
    r"(?<![\w:/])/mnt/[a-z]/(?:Users|home)/|(?<![\w\\])\\\\[\w.$-]+\\[\w.$-]+"
)
MOTIF_NOMBRE = re.compile(r"[-−]?\d+(?:[,.]\d+)?")


def _module() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "corpus_depuis_git", RACINE / "scripts" / "corpus_depuis_git.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["corpus_depuis_git"] = module
    spec.loader.exec_module(module)
    return module


cg = _module()


def _publies() -> list[Path]:
    """Ce qui sera publié : page, README, CHANGELOG, recette, notes de release préparées,
    copies versionnées et `corpora/doc-projet/`."""
    fichiers = [RACINE / "README.md", RACINE / "CHANGELOG.md", PAGE, RECETTE, NOTES_RELEASE]
    if COPIES.is_dir():
        fichiers += sorted(p for p in COPIES.rglob("*") if p.is_file())
    fichiers += sorted(
        p
        for p in (RACINE / "corpora" / "doc-projet").rglob("*")
        if p.is_file() and p.suffix in (".md", ".yaml", ".yml", ".json", ".csv", ".txt")
    )
    return [p for p in fichiers if p.is_file()]


def _sans_url(texte: str) -> str:
    return cg.MOTIF_URL.sub(" ", texte)


def test_version_040() -> None:
    projet = tomllib.loads((RACINE / "pyproject.toml").read_text(encoding="utf-8"))
    assert projet["project"]["version"] == VERSION
    verrou = (RACINE / "uv.lock").read_text(encoding="utf-8")
    assert f'name = "librarian-bench"\nversion = "{VERSION}"\n' in verrou
    changelog = (RACINE / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(rf"^## {re.escape(VERSION)}\b", changelog, re.MULTILINE)


@pytest.mark.parametrize("chemin", _publies(), ids=lambda p: p.relative_to(RACINE).as_posix())
def test_aucune_fuite(chemin: Path) -> None:
    texte = chemin.read_text(encoding="utf-8")
    nettoye = _sans_url(texte)
    assert not cg.MOTIF_CHEMIN_LOCAL.search(nettoye), "chemin local"
    assert not MOTIF_CHEMIN_LOCAL_EN_PLUS.search(nettoye), "chemin local (WSL ou UNC)"
    assert not cg.MOTIF_ADRESSE.search(nettoye), "adresse électronique"
    assert not MOTIF_DEPENSE_DEV.search(texte), "dépense de développement"


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("Coût de la session : 12,40 $", True),
        ("Claude Code a coûté $68", True),
        ("agents de développement, 3 € au total", True),
        ("Coût hors cache par Document : 0,0123 USD", False),
        ("une session de recette de 45 minutes", False),
        ("coût de possession) 0,008262 EUR", False),
        ("Dépense : 12,40 $ (session de développement)", True),
        ("12,40 $ de session Claude Code", True),
        ("Coût de la session : 12,40 US$", True),
        ("Coût de la session : 12,40 $US", True),
        ("Claude Code : 15 CAD", True),
    ],
)
def test_motif_depense_dev(texte: str, attendu: bool) -> None:
    assert bool(MOTIF_DEPENSE_DEV.search(texte)) is attendu


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("/mnt/c/Users/x/projet", True),
        (r"\\serveur\partage\dossier", True),
        ("docs/mnt/c/Users", False),
        ("https://example.org/mnt/c/Users/x", False),
        (r"un \\ seul", False),
    ],
)
def test_motif_chemin_en_plus(texte: str, attendu: bool) -> None:
    assert bool(MOTIF_CHEMIN_LOCAL_EN_PLUS.search(_sans_url(texte))) is attendu


def _page() -> str:
    if not PAGE.is_file():
        pytest.skip("docs/resultats-maintenance.md pas encore rédigée")
    return PAGE.read_text(encoding="utf-8")


def _valeurs_copies(run_ids: set[str]) -> list[float]:
    """Valeurs numériques des copies versionnées de ces `run_id` (CSV et JSON de l'écart apparié,
    fichiers `<run_id>-*`) ; échec si l'une d'elles n'a aucune copie CSV."""
    csvs: list[Path] = []
    for run_id in sorted(run_ids):
        trouves = sorted(COPIES.glob(f"{run_id}-*.csv")) if COPIES.is_dir() else []
        assert trouves, f"aucune copie versionnée docs/resultats-maintenance/{run_id}-*.csv"
        csvs += trouves
    valeurs: list[float] = []
    for chemin in csvs:
        with chemin.open(encoding="utf-8", newline="") as f:
            for ligne in csv.reader(f):
                valeurs += [v for v in map(_nombre, ligne) if v is not None]
    jsons = [p for r in sorted(run_ids) for p in sorted(COPIES.glob(f"{r}-*.json"))]
    for chemin in jsons:

        def parcourir(x: object) -> None:
            if isinstance(x, bool):
                return
            if isinstance(x, int | float):
                valeurs.append(float(x))
            elif isinstance(x, dict):
                for v in x.values():
                    parcourir(v)
            elif isinstance(x, list):
                for v in x:
                    parcourir(v)

        parcourir(json.loads(chemin.read_text(encoding="utf-8")))
    return valeurs


def _nombre(texte: str) -> float | None:
    try:
        return float(texte.strip())
    except ValueError:
        return None


def cellules_chiffrees(md: str) -> list[tuple[str, int, bool]]:
    """(nombre tel qu'écrit, nombre de décimales, cellule en %) de chaque cellule des tableaux,
    hors en-têtes, première colonne et code entre accents graves."""
    sortie: list[tuple[str, int, bool]] = []
    lignes = md.splitlines()
    for i, ligne in enumerate(lignes):
        if not ligne.startswith("|") or re.fullmatch(r"\|[\s:|-]+\|?", ligne):
            continue
        suivante = lignes[i + 1] if i + 1 < len(lignes) else ""
        if re.fullmatch(r"\|[\s:|-]+\|?", suivante):
            continue  # en-tête
        cellules = [c.strip() for c in ligne.strip().strip("|").split("|")][1:]
        for c in cellules:
            c = MOTIF_RUN_ID.sub(" ", re.sub(r"`[^`]*`", " ", c)).replace(" ", "").replace(" ", "")
            for m in MOTIF_NOMBRE.finditer(c):
                brut = m.group().replace("−", "-").replace(",", ".")
                decimales = len(brut.split(".")[1]) if "." in brut else 0
                sortie.append((brut, decimales, "%" in c))
    return sortie


def sections(md: str) -> list[tuple[set[str], list[tuple[str, int, bool]]]]:
    """Par section `## ` (préambule compris) : `run_id` cités et cellules chiffrées."""
    morceaux = re.split(r"^(?=## )", md, flags=re.MULTILINE)
    return [(set(MOTIF_RUN_ID.findall(m)), cellules_chiffrees(m)) for m in morceaux]


def _retrouve(brut: str, decimales: int, valeurs: list[float], pourcentage: bool) -> bool:
    x = float(brut)
    tol = 0.5 * 10**-decimales + 1e-9
    candidats = valeurs if not pourcentage else [100 * v for v in valeurs] + valeurs
    return any(abs(v - x) <= tol for v in candidats)


def test_extraction_des_cellules() -> None:
    md = (
        "| Architecture | Qualité | Coût |\n| --- | --- | --- |\n"
        "| `pageindex` | 0,62 [0,48 ; 0,75] | −0,0123 |\n| `llm-wiki` | — | 12,5 % |\n"
    )
    assert cellules_chiffrees(md) == [
        ("0.62", 2, False),
        ("0.48", 2, False),
        ("0.75", 2, False),
        ("-0.0123", 4, False),
        ("12.5", 1, True),
    ]
    assert _retrouve("0.62", 2, [0.6249], False) and not _retrouve("0.62", 2, [0.626], False)
    assert _retrouve("12.5", 1, [0.125], True) and not _retrouve("12.5", 1, [0.125], False)
    md2 = (
        "# Page\n\n## A\n\nExécution 20261101-101010-abcdef.\n\n| x | y |\n| - | - |\n"
        "| a | 0,5 |\n\n## B\n\n| x | y |\n| - | - |\n| b | 2 (20261102-111111-0a0b0c) |\n"
    )
    assert sections(md2) == [
        (set(), []),
        ({"20261101-101010-abcdef"}, [("0.5", 1, False)]),
        ({"20261102-111111-0a0b0c"}, [("2", 0, False)]),
    ]


def test_chiffres_de_la_page_dans_les_copies() -> None:
    md = _page()
    absents: list[str] = []
    for run_ids, cellules in sections(md):
        if not cellules:
            continue
        assert run_ids, f"section à tableau chiffré sans run_id : {cellules[:3]}"
        valeurs = _valeurs_copies(run_ids)
        absents += [b for b, d, pct in cellules if not _retrouve(b, d, valeurs, pct)]
    assert not absents, f"chiffres absents des copies versionnées : {absents}"


def test_chaque_run_id_cite_a_ses_copies() -> None:
    md = _page()
    cites = set(MOTIF_RUN_ID.findall(md))
    assert cites, "la page ne cite aucun run_id"
    for run_id in sorted(cites):
        for suffixe in ("maintenance", "pairs"):
            assert (COPIES / f"{run_id}-{suffixe}.csv").is_file(), f"{run_id}-{suffixe}.csv"


def test_notes_de_release_et_recette_existent_avec_la_page() -> None:
    """Une fois la page écrite, la recette et les notes de release préparées existent : le
    contrôle des fuites ne saute pas faute de fichier, et les notes portent le verdict de la
    page."""
    md = _page()
    assert RECETTE.is_file(), "recette-v0.4.0.md manquante"
    assert NOTES_RELEASE.is_file(), "notes-release-v0.4.0.md manquante"
    notes = NOTES_RELEASE.read_text(encoding="utf-8")
    verdict = re.search(r"^## 5\. Verdict : (confirmée|infirmée|non tranchée)$", md, re.MULTILINE)
    assert verdict, "titre « ## 5. Verdict : … » absent de la page"
    assert f"**{verdict.group(1)}**" in notes, "verdict des notes différent de celui de la page"
    assert "resultats-maintenance.md" in notes


def test_verdict_et_hypothese_sans_nom() -> None:
    md = _page()
    assert re.search(r"\b(confirmée|infirmée|non tranchée)\b", md, re.IGNORECASE)
    assert "un collègue" in md
