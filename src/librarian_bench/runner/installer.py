"""`librarian-bench installer` (AD-16) : prépare les modèles locaux d'un profil, seule voie de
téléchargement.

Encodage tiktoken `o200k_base` et embedder du profil, puis comparaison de `ollama list` aux
modèles Ollama du profil (jamais de `ollama pull` automatique). Les trois accès au monde
extérieur sont des fonctions de module, remplacées par des doubles en test.

`--lecteur` (stories 11.1 et 11.2) : modèles d'un lecteur de `defaults/lecteurs.yaml` (et ONNX
Runtime pour LiteParse), téléchargés sous `<LIBRARIAN_BENCH_HOME>/modeles/` après la garde git,
puis vérifiés fichier par fichier (`telecharger_lecteur`, remplacé par un double en test ; pour
Docling, `snapshot_hf` et `telecharger_url` sont les deux accès au réseau).
"""

import http.client
import os
import shutil
import subprocess
import sys
import sysconfig
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from librarian_bench.config.catalog import load_catalog
from librarian_bench.config.defaults import load_profile
from librarian_bench.config.lecteurs import (
    Ecart,
    Lecteur,
    bibliotheque_installee,
    dossier_depot,
    dossier_modeles,
    dossier_paquet,
    ecarts,
    fichiers_attendus,
    lecteur,
    sha256_fichier,
)
from librarian_bench.core.errors import LibrarianBenchError, ProviderError
from librarian_bench.corpus.garde_licence import verifier_hors_suivi_git

ENCODAGE = "o200k_base"


@dataclass(frozen=True)
class InstallResult:
    profil: str
    encodage: str
    embedder: str  # dépôt Hugging Face
    ollama_manquants: tuple[str, ...]


def telecharger_encodage(nom: str) -> None:
    """Demande l'encodage à tiktoken, qui le télécharge et vérifie son empreinte."""
    try:
        import tiktoken

        tiktoken.get_encoding(nom)
    except Exception as exc:
        raise LibrarianBenchError(
            f"encodage tiktoken {nom} non téléchargé ({type(exc).__name__})"
        ) from exc


def telecharger_embedder(hf_repo: str) -> None:
    """Télécharge le dépôt Hugging Face dans le cache local (extra `local` requis)."""
    try:
        from huggingface_hub import snapshot_download  # pyright: ignore[reportMissingImports]
    except ImportError:
        raise LibrarianBenchError("installer l'extra local") from None
    try:
        snapshot_download(hf_repo)
    except Exception as exc:
        raise LibrarianBenchError(
            f"embedder {hf_repo} non téléchargé ({type(exc).__name__})"
        ) from exc


def ollama_list() -> str:
    """Sortie de `ollama list` ; `ProviderError` (Ollama injoignable, code 4) si la commande
    est introuvable ou échoue."""
    try:
        res = subprocess.run(
            ["ollama", "list"], capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ProviderError(f"`ollama list` impossible ({type(exc).__name__})") from exc
    if res.returncode != 0:
        raise ProviderError("`ollama list` a échoué : Ollama est-il démarré ?")
    return res.stdout


def _noms(sortie: str) -> set[str]:
    noms: set[str] = set()
    for ligne in sortie.splitlines()[1:]:  # la première ligne est l'en-tête (NAME ID SIZE ...)
        if ligne.split():
            nom = ligne.split()[0]
            noms.add(nom)
            noms.add(nom.removesuffix(":latest"))
    return noms


def installer(profil: str) -> InstallResult:
    """Prépare le profil `cpu` ou `gpu` ; renvoie les modèles Ollama encore à tirer."""
    if profil not in ("cpu", "gpu"):
        raise LibrarianBenchError(f"profil à installer inconnu : {profil!r} (attendu : cpu, gpu)")
    reglages = load_profile(profil)
    catalogue = load_catalog()
    embedder = catalogue.get(reglages.defaults.embedder)
    if not embedder.hf_repo:
        raise LibrarianBenchError(
            f"embedder {embedder.id} sans dépôt Hugging Face dans le Catalogue"
        )
    telecharger_encodage(ENCODAGE)
    telecharger_embedder(embedder.hf_repo)
    attendus = sorted(m for m in reglages.model_ids() if catalogue.get(m).provider == "ollama")
    presents = _noms(ollama_list())
    manquants = tuple(m for m in attendus if m not in presents)
    return InstallResult(profil, ENCODAGE, embedder.hf_repo, manquants)


# -- Lecteurs à modèle (story 11.1) -------------------------------------------------------------


class DependanceManquante(LibrarianBenchError):
    """Bibliothèque d'un lecteur absente (code 4, comme le préflight)."""


@dataclass(frozen=True)
class LecteurInstalle:
    nom: str
    dossier: Path  # dossier du paquet du modèle
    fichiers: int  # fichiers vérifiés
    telecharge: bool  # faux si le modèle était déjà installé et conforme
    ecarts: tuple[Ecart, ...]  # fichiers absents ou d'empreinte différente (ceux-ci supprimés)


def _binaire_lit() -> str:
    """Binaire `lit` de l'extra, à côté de l'interpréteur (sinon cherché dans le PATH)."""
    nom = "lit.exe" if sys.platform == "win32" else "lit"
    voisin = Path(sysconfig.get_path("scripts")) / nom
    return str(voisin) if voisin.is_file() else (shutil.which("lit") or nom)


def telecharger_lecteur(spec: Lecteur, dossier: Path) -> None:
    """Télécharge les modèles d'un lecteur dans `dossier` : paquet unique par `lit models pull`
    (LiteParse), sinon chaque modèle de `modeles` (Docling)."""
    if spec.modele is None:
        _telecharger_modeles(spec, dossier)
        return
    _lit_models_pull(f"{spec.modele.nom}@{spec.modele.revision}", dossier)


def snapshot_hf(depot: str, revision: str, dossier: Path, motifs: list[str]) -> None:
    """Fichiers `motifs` du dépôt Hugging Face `depot` à la révision figée, dans `dossier`
    (huggingface.co et ses CDN). Ne télécharge rien d'autre du dépôt."""
    try:
        from huggingface_hub import snapshot_download  # pyright: ignore[reportMissingImports]
    except ImportError:
        raise DependanceManquante(
            "huggingface_hub absent : lancez `uv sync --extra docling`"
        ) from None
    try:
        snapshot_download(
            repo_id=depot, revision=revision, local_dir=dossier, allow_patterns=motifs
        )
    except Exception as exc:
        raise LibrarianBenchError(
            f"{depot}@{revision} non téléchargé ({type(exc).__name__})"
        ) from exc


def telecharger_url(url: str, chemin: Path) -> None:
    """Télécharge `url` dans `chemin` (fichier temporaire voisin, puis renommage)."""
    partiel = chemin.with_name(chemin.name + ".part")
    try:
        with urllib.request.urlopen(url, timeout=60) as reponse, partiel.open("wb") as f:  # noqa: S310
            shutil.copyfileobj(reponse, f, 1 << 20)
        partiel.replace(chemin)
    except (OSError, http.client.HTTPException) as exc:
        raise LibrarianBenchError(f"{url} non téléchargé ({type(exc).__name__})") from exc
    finally:
        partiel.unlink(missing_ok=True)


def _telecharger_modeles(spec: Lecteur, dossier: Path) -> None:
    """Chaque modèle de `spec.modeles` : dépôt Hugging Face (seuls les fichiers déclarés), ou
    une URL par fichier ; un fichier déjà conforme n'est pas retéléchargé."""
    for m in spec.modeles:
        manquants = [
            rel
            for rel, sha in sorted(m.fichiers.items())
            if not ((dossier / rel).is_file() and sha256_fichier(dossier / rel) == sha)
        ]
        if not manquants:
            continue
        if m.depot_hf is not None:
            local = dossier_depot(m.depot_hf)
            motifs = [rel.removeprefix(local + "/") for rel in manquants]
            snapshot_hf(m.depot_hf, m.revision, dossier / local, motifs)
            continue
        for rel in manquants:
            (dossier / rel).parent.mkdir(parents=True, exist_ok=True)
            telecharger_url(m.urls[rel], dossier / rel)


def _lit_models_pull(modele: str, dossier: Path) -> None:
    """`lit models pull <modèle>@<révision>` vers `dossier` (`LITEPARSE_MODEL_DIR`), sans clé :
    toute variable `LLAMA_CLOUD_*` est retirée de l'environnement du sous-processus. LiteParse
    contacte huggingface.co (poids) puis api.nuget.org ou github.com (ONNX Runtime)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("LLAMA_CLOUD")}
    env |= {"LITEPARSE_MODEL_DIR": str(dossier), "CUDA_VISIBLE_DEVICES": ""}
    commande = [_binaire_lit(), "models", "pull", modele]
    try:
        res = subprocess.run(commande, env=env, capture_output=True, text=True, check=False)
    except OSError as exc:
        raise LibrarianBenchError(f"`lit models pull` impossible ({type(exc).__name__})") from exc
    if res.returncode != 0:
        fin = (res.stderr or res.stdout).strip().splitlines()[-1:] or ["(sans message)"]
        raise LibrarianBenchError(f"`lit models pull` a échoué (code {res.returncode}) : {fin[0]}")


def installer_lecteur(nom: str, bench_home: Path) -> LecteurInstalle:
    """Télécharge les modèles d'un lecteur hors du dépôt, puis compare chaque fichier à
    `lecteurs.yaml` (jamais réécrit) ; un fichier d'empreinte différente est supprimé.

    `ConfigError` : lecteur inconnu, plateforme non prise en charge, ou dossier cible suivi
    (ou suivable) par git ; `DependanceManquante` : extra absent.
    """
    spec = lecteur(nom)
    racine = dossier_modeles(spec, bench_home)
    verifier_hors_suivi_git(
        racine,
        f"le dossier des modèles du lecteur {nom}",
        "placez LIBRARIAN_BENCH_HOME hors du dépôt ou dans un dossier ignoré (.gitignore), "
        "sinon les poids des modèles risquent d'être publiés",
    )
    attendus = fichiers_attendus(spec)
    if not bibliotheque_installee(spec):
        bib = spec.bibliotheque
        raise DependanceManquante(
            f"{bib.nom} {bib.version} absent (extra « {bib.extra} ») : "
            f"lancez `uv sync --extra {bib.extra}`"
        )
    paquet = dossier_paquet(spec, bench_home)
    telecharge = False
    if ecarts(spec, paquet):
        racine.mkdir(parents=True, exist_ok=True)
        telecharger_lecteur(spec, racine)
        telecharge = True
    trouves = tuple(ecarts(spec, paquet))
    for e in trouves:  # `manifest.json` compris : le message dit « fichier supprimé »
        if e.obtenu is not None:
            (paquet / e.fichier).unlink(missing_ok=True)
    return LecteurInstalle(nom, paquet, len(attendus), telecharge, trouves)
