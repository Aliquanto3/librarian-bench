"""Lecteurs à modèle (FR-61, story 11.1) : `defaults/lecteurs.yaml`, dossier et contrôle des
fichiers installés.

Le fichier est livré dans le paquet et n'est jamais réécrit : `librarian-bench installer
--lecteur` et le préflight de `librarian-bench run` comparent les fichiers du modèle et
d'ONNX Runtime à ses empreintes SHA-256. Les modèles vivent sous
`<LIBRARIAN_BENCH_HOME>/modeles/<dossier>/<paquet>/`, hors de tout chemin suivi par git.
"""

import hashlib
import json
import platform
from dataclasses import dataclass
from functools import cache
from importlib import metadata
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from librarian_bench.config.defaults import charger_yaml, defaults_dir
from librarian_bench.config.schemas import valider
from librarian_bench.core.errors import ConfigError

DOSSIER_MODELES = "modeles"
_SHA256 = r"^[0-9a-f]{64}$"


class _Schema(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Bibliotheque(_Schema):
    nom: str
    version: str
    extra: str
    licence: str
    source: str


class Modele(_Schema):
    nom: str
    revision: str
    source: str
    licence: str


class FichierRuntime(_Schema):
    chemin: str
    sha256: str = Field(pattern=_SHA256)


class Runtime(_Schema):
    nom: str
    version: str
    paquet: str
    licence: str
    fichiers: dict[str, FichierRuntime]  # par plateforme (`plateforme()`)


class Lecteur(_Schema):
    """Une entrée de `lecteurs.yaml`."""

    bibliotheque: Bibliotheque
    modele: Modele
    licence_sortie: str | None
    dossier: str = Field(pattern=r"^[a-z0-9_-]+$")
    paquet: str = Field(pattern=r"^[a-z0-9_.-]+$")
    manifeste: dict[str, str]
    domaines: tuple[str, ...]
    fichiers: dict[str, str]  # chemin relatif au dossier du paquet -> SHA-256
    runtime: Runtime


@dataclass(frozen=True)
class Ecart:
    """Fichier absent (`obtenu` à `None`) ou d'empreinte différente de `lecteurs.yaml`."""

    fichier: str
    attendu: str
    obtenu: str | None


def chemin_lecteurs() -> Path:
    return defaults_dir() / "lecteurs.yaml"


@cache
def charger_lecteurs() -> dict[str, Lecteur]:
    """Lecteurs déclarés, par nom de Parser ; `ConfigError` si le fichier est invalide."""
    chemin = chemin_lecteurs()
    brut = charger_yaml(chemin)
    if not isinstance(brut, dict):
        raise ConfigError(str(chemin), "lecteurs.yaml doit être un dictionnaire")
    return {str(nom): valider(Lecteur, entree, f"{chemin}:{nom}") for nom, entree in brut.items()}


def lecteur(nom: str) -> Lecteur:
    """Entrée d'un lecteur ; `ConfigError` (lecteurs connus listés) s'il n'est pas déclaré."""
    lecteurs = charger_lecteurs()
    if nom not in lecteurs:
        raise ConfigError(
            "lecteur", f"lecteur inconnu « {nom} » ; lecteurs : {', '.join(sorted(lecteurs))}"
        )
    return lecteurs[nom]


def plateforme() -> str:
    """Clé de plateforme d'ONNX Runtime : `windows-x86_64`, `linux-aarch64`, `macos-aarch64`…"""
    systeme = platform.system().lower()
    systeme = {"darwin": "macos"}.get(systeme, systeme)
    machine = platform.machine().lower()
    machine = {"amd64": "x86_64", "x64": "x86_64", "arm64": "aarch64"}.get(machine, machine)
    return f"{systeme}-{machine}"


def dossier_modeles(spec: Lecteur, bench_home: Path) -> Path:
    """Dossier donné à la bibliothèque (`LITEPARSE_MODEL_DIR` pour LiteParse)."""
    return bench_home / DOSSIER_MODELES / spec.dossier


def dossier_paquet(spec: Lecteur, bench_home: Path) -> Path:
    """Dossier du paquet du modèle (fichiers de `lecteurs.yaml`, ONNX Runtime compris)."""
    return dossier_modeles(spec, bench_home) / spec.paquet


def fichiers_attendus(spec: Lecteur, plateforme_cle: str | None = None) -> dict[str, str]:
    """Fichiers du modèle et d'ONNX Runtime de la plateforme, avec leur SHA-256 ; `ConfigError`
    si `lecteurs.yaml` ne connaît pas la plateforme."""
    cle = plateforme_cle or plateforme()
    runtime = spec.runtime.fichiers.get(cle)
    if runtime is None:
        connues = ", ".join(sorted(spec.runtime.fichiers))
        raise ConfigError(
            "lecteur",
            f"{spec.runtime.nom} {spec.runtime.version} : plateforme {cle} non prise en charge "
            f"(plateformes : {connues})",
        )
    return {**spec.fichiers, runtime.chemin: runtime.sha256}


def sha256_fichier(chemin: Path) -> str:
    h = hashlib.sha256()
    with chemin.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def ecarts(spec: Lecteur, paquet: Path, plateforme_cle: str | None = None) -> list[Ecart]:
    """Fichiers absents ou d'empreinte différente, triés ; `manifest.json` (écrit par la
    bibliothèque) doit porter les champs de `manifeste`."""
    res: list[Ecart] = []
    for rel, attendu in sorted(fichiers_attendus(spec, plateforme_cle).items()):
        chemin = paquet / rel
        obtenu = sha256_fichier(chemin) if chemin.is_file() else None
        if obtenu != attendu:
            res.append(Ecart(rel, attendu, obtenu))
    manifeste = paquet / "manifest.json"
    try:
        lu = json.loads(manifeste.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        lu = None
    attendu = json.dumps(spec.manifeste, sort_keys=True)
    if not isinstance(lu, dict) or any(lu.get(k) != v for k, v in spec.manifeste.items()):
        res.append(Ecart("manifest.json", attendu, None if lu is None else json.dumps(lu)))
    return res


def bibliotheque_installee(spec: Lecteur) -> bool:
    """Vrai si la bibliothèque de l'extra est installée à la version exacte de `lecteurs.yaml`."""
    try:
        return metadata.version(spec.bibliotheque.nom) == spec.bibliotheque.version
    except metadata.PackageNotFoundError:
        return False


def manques(nom: str, bench_home: Path) -> list[str]:
    """Dépendances manquantes d'un lecteur (préflight, code 4), avec la commande à lancer."""
    spec = lecteur(nom)
    bib = spec.bibliotheque
    if not bibliotheque_installee(spec):
        return [
            f"lecteur {nom} : {bib.nom} {bib.version} absent (extra « {bib.extra} ») ; "
            f"lancez `uv sync --extra {bib.extra}`"
        ]
    paquet = dossier_paquet(spec, bench_home)
    try:
        trouves = ecarts(spec, paquet)
    except ConfigError as exc:
        return [f"lecteur {nom} : {exc.message}"]
    if not trouves:
        return []
    detail = ", ".join(e.fichier for e in trouves[:3]) + (" …" if len(trouves) > 3 else "")
    return [
        f"lecteur {nom} : modèle {spec.modele.nom}@{spec.modele.revision} absent ou d'empreinte "
        f"différente dans {paquet} ({len(trouves)} fichier(s) : {detail}) ; lancez "
        f"`librarian-bench installer --lecteur {nom}`"
    ]
