"""Lecteurs à modèle (FR-61, FR-63 ; stories 11.1 et 11.2) : `defaults/lecteurs.yaml`, dossier
et contrôle des fichiers installés.

Le fichier est livré dans le paquet et n'est jamais réécrit : `librarian-bench installer
--lecteur` et le préflight de `librarian-bench run` comparent les fichiers des modèles (et
d'ONNX Runtime pour LiteParse) à ses empreintes SHA-256. Deux formes d'entrée :
- un paquet de modèle unique (`modele`, `paquet`, `manifeste`, `runtime` : LiteParse), rangé
  sous `<LIBRARIAN_BENCH_HOME>/modeles/<dossier>/<paquet>/` ;
- plusieurs modèles téléchargés fichier par fichier (`modeles` : Docling), rangés sous
  `<LIBRARIAN_BENCH_HOME>/modeles/<dossier>/`.
Toujours hors de tout chemin suivi par git.
"""

import hashlib
import json
import platform
from dataclasses import dataclass
from functools import cache
from importlib import metadata
from pathlib import Path
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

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


def dossier_depot(depot: str) -> str:
    """Dossier local d'un dépôt Hugging Face (convention de Docling : `org--nom`)."""
    return depot.replace("/", "--")


class ModeleTelecharge(_Schema):
    """Un modèle d'un lecteur à plusieurs modèles (Docling) : un dépôt Hugging Face à une
    révision figée (`depot_hf`), ou une URL par fichier (`urls`, hors Hugging Face)."""

    nom: str
    revision: str
    source: str
    licence: str  # identifiant SPDX, comparé à la liste blanche de la story 8.1
    depot_hf: str | None = None
    urls: dict[str, str] = Field(default_factory=dict)  # fichier -> URL
    # chemin relatif au dossier des modèles du lecteur -> SHA-256
    fichiers: dict[str, Annotated[str, Field(pattern=_SHA256)]]

    @model_validator(mode="after")
    def _une_seule_origine(self) -> Self:
        if (self.depot_hf is None) == (not self.urls):
            raise ValueError(f"{self.nom} : `depot_hf` ou `urls`, l'un des deux exactement")
        if self.urls and set(self.urls) != set(self.fichiers):
            raise ValueError(f"{self.nom} : `urls` et `fichiers` doivent nommer les mêmes fichiers")
        if self.depot_hf is not None:
            prefixe = dossier_depot(self.depot_hf) + "/"
            hors = sorted(f for f in self.fichiers if not f.startswith(prefixe))
            if hors:
                raise ValueError(f"{self.nom} : fichiers hors de {prefixe} : {', '.join(hors)}")
        return self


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
    licence_sortie: str | None
    dossier: str = Field(pattern=r"^[a-z0-9_-]+$")
    domaines: tuple[str, ...]
    # Paquet de modèle unique (LiteParse) : tous ces champs ensemble.
    modele: Modele | None = None
    paquet: str | None = Field(default=None, pattern=r"^[a-z0-9_.-]+$")
    manifeste: dict[str, str] | None = None
    fichiers: dict[str, str] = Field(default_factory=dict)  # relatif au paquet -> SHA-256
    runtime: Runtime | None = None
    # Plusieurs modèles téléchargés fichier par fichier (Docling).
    modeles: tuple[ModeleTelecharge, ...] = ()

    @model_validator(mode="after")
    def _une_seule_forme(self) -> Self:
        paquet = (self.modele, self.paquet, self.manifeste, self.runtime)
        if self.modeles:
            if any(v is not None for v in paquet) or self.fichiers:
                raise ValueError("`modeles` exclut modele, paquet, manifeste, fichiers et runtime")
            vus: set[str] = set()
            for m in self.modeles:
                if vus & set(m.fichiers):
                    raise ValueError(f"{m.nom} : fichier déjà déclaré par un autre modèle")
                vus |= set(m.fichiers)
        elif any(v is None for v in paquet) or not self.fichiers:
            raise ValueError("modele, paquet, manifeste, fichiers et runtime requis sans `modeles`")
        return self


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


def designation(spec: Lecteur) -> str:
    """« modèle <nom>@<révision> » (paquet unique) ou « modèles <nom>, <nom>… » (Docling)."""
    if spec.modele is not None:
        return f"modèle {spec.modele.nom}@{spec.modele.revision}"
    return "modèles " + ", ".join(m.nom for m in spec.modeles)


def dossier_modeles(spec: Lecteur, bench_home: Path) -> Path:
    """Dossier donné à la bibliothèque (`LITEPARSE_MODEL_DIR` pour LiteParse, `artifacts_path`
    pour Docling)."""
    return bench_home / DOSSIER_MODELES / spec.dossier


def dossier_paquet(spec: Lecteur, bench_home: Path) -> Path:
    """Dossier auquel les fichiers de `lecteurs.yaml` sont relatifs : celui du paquet du modèle
    (LiteParse, ONNX Runtime compris), sinon le dossier des modèles lui-même (Docling)."""
    racine = dossier_modeles(spec, bench_home)
    return racine / spec.paquet if spec.paquet is not None else racine


def fichiers_attendus(spec: Lecteur, plateforme_cle: str | None = None) -> dict[str, str]:
    """Fichiers des modèles (et d'ONNX Runtime de la plateforme pour LiteParse), avec leur
    SHA-256 ; `ConfigError` si `lecteurs.yaml` ne connaît pas la plateforme."""
    if spec.runtime is None:
        return {rel: sha for m in spec.modeles for rel, sha in m.fichiers.items()}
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
    bibliothèque, LiteParse seulement) doit porter les champs de `manifeste`."""
    res: list[Ecart] = []
    for rel, attendu in sorted(fichiers_attendus(spec, plateforme_cle).items()):
        chemin = paquet / rel
        obtenu = sha256_fichier(chemin) if chemin.is_file() else None
        if obtenu != attendu:
            res.append(Ecart(rel, attendu, obtenu))
    if spec.manifeste is None:
        return res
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
    absent = "absent" if spec.modele is not None else "absents"
    return [
        f"lecteur {nom} : {designation(spec)} {absent} ou d'empreinte "
        f"différente dans {paquet} ({len(trouves)} fichier(s) : {detail}) ; lancez "
        f"`librarian-bench installer --lecteur {nom}`"
    ]
