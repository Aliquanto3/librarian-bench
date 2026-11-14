"""Garde-fous de la publication v0.4.0 (story 10.6) : version, fuites (chemin local, adresse,
dépense de développement) et chiffres de la page retrouvés dans les copies versionnées.

Les fichiers de la page (`docs/resultats-maintenance.md`, `docs/resultats-maintenance/*.csv`)
n'existent qu'après les Exécutions du `doc-projet` : les contrôles qui les lisent sautent tant
qu'ils manquent."""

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
VERSION = "0.4.0"
MOTIF_RUN_ID = re.compile(r"\b\d{8}-\d{6}-[0-9a-f]{6}\b")
MOTIF_DEPENSE_DEV = re.compile(
    r"\b(session|agent de développement|agents de développement|Claude Code)"
    r"[^\n]{0,60}?(\d+(?:[,.]\d+)?\s*(?:\$|€|USD|EUR|dollars?|euros?)|(?:\$|€)\s*\d)",
    re.IGNORECASE,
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
    """Ce qui sera publié : page, README, CHANGELOG, notes de release préparées (dans la
    recette), copies versionnées et `corpora/doc-projet/`."""
    fichiers = [RACINE / "README.md", RACINE / "CHANGELOG.md", PAGE, RECETTE]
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
    ],
)
def test_motif_depense_dev(texte: str, attendu: bool) -> None:
    assert bool(MOTIF_DEPENSE_DEV.search(texte)) is attendu


def _page() -> str:
    if not PAGE.is_file():
        pytest.skip("docs/resultats-maintenance.md pas encore rédigée")
    return PAGE.read_text(encoding="utf-8")


def _valeurs_copies() -> list[float]:
    """Toutes les valeurs numériques des copies versionnées (CSV et JSON de l'écart apparié)."""
    csvs = sorted(COPIES.glob("*.csv")) if COPIES.is_dir() else []
    if not csvs:
        pytest.skip("docs/resultats-maintenance/*.csv pas encore versionnés")
    valeurs: list[float] = []
    for chemin in csvs:
        with chemin.open(encoding="utf-8", newline="") as f:
            for ligne in csv.reader(f):
                valeurs += [v for v in map(_nombre, ligne) if v is not None]
    for chemin in sorted(COPIES.glob("*.json")):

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
            c = re.sub(r"`[^`]*`", " ", c).replace(" ", "").replace(" ", "")
            for m in MOTIF_NOMBRE.finditer(c):
                brut = m.group().replace("−", "-").replace(",", ".")
                decimales = len(brut.split(".")[1]) if "." in brut else 0
                sortie.append((brut, decimales, "%" in c))
    return sortie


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


def test_chiffres_de_la_page_dans_les_copies() -> None:
    md = _page()
    valeurs = _valeurs_copies()
    absents = [
        brut
        for brut, decimales, pct in cellules_chiffrees(md)
        if not _retrouve(brut, decimales, valeurs, pct)
    ]
    assert not absents, f"chiffres absents des copies versionnées : {absents}"


def test_chaque_run_id_cite_a_ses_copies() -> None:
    md = _page()
    _valeurs_copies()
    cites = set(MOTIF_RUN_ID.findall(md))
    assert cites, "la page ne cite aucun run_id"
    for run_id in sorted(cites):
        for suffixe in ("maintenance", "pairs"):
            assert (COPIES / f"{run_id}-{suffixe}.csv").is_file(), f"{run_id}-{suffixe}.csv"


def test_verdict_et_hypothese_sans_nom() -> None:
    md = _page()
    assert re.search(r"\b(confirmée|infirmée|non tranchée)\b", md, re.IGNORECASE)
    assert "un collègue" in md
