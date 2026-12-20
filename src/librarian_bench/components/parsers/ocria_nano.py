"""Parser `ocria_nano` : OCRia-nano exécuté par LiteParse, sur CPU, sans réseau (FR-61, AD-5).

Choix d'appel (story 11.1) : **API Python de LiteParse**, dans le processus du banc, et non le
binaire `lit` en sous-processus. LiteParse 2.26.0 expose dans son module Python tout ce qu'il
faut (`LiteParse.screenshot`, `LiteParse.parse` sur des octets), ce qui évite environ 0,8 s de
lancement par appel et compte le temps CPU de l'OCR dans celui du processus (story 11.3).

Réglages figés (constantes écrites dans `version`, AD-10 : en changer un change la clé d'index
et invalide le cache de parsing) :
- OCR forcé sur chaque page : LiteParse n'OCRise que les pages sans couche texte ; chaque page
  est donc rendue en image par LiteParse (`screenshot`, PDFium) à `DPI`, puis cette image est
  lue par OCRia-nano (une image n'a pas de couche texte). Une page rendue uniforme (blanche)
  n'est pas soumise à l'OCR : texte vide.
- 200 dpi pour le rendu et l'OCR ; sortie texte ; autres réglages de LiteParse par défaut.
- CPU seul : ONNX Runtime de LiteParse est le build CPU (`Microsoft.ML.OnnxRuntime`, fournisseur
  `CPUExecutionProvider` seul, empreinte vérifiée par `lecteurs.yaml`) ; `CUDA_VISIBLE_DEVICES`
  est vidé pendant les appels.
- Modèle lu dans `<LIBRARIAN_BENCH_HOME>/modeles/liteparse/ocria-nano/` (variable
  `LITEPARSE_MODEL_DIR`, posée pendant les appels puis rendue à sa valeur), installé par
  `librarian-bench installer --lecteur ocria_nano`. Jamais de serveur OCR (`ocr_server_url`),
  aucune clé LlamaCloud, aucun téléchargement au parsing (NFR-1).

Les variables d'environnement sont posées le temps de chaque appel et restaurées : le code
applicatif du banc tourne dans un seul fil (AD-11), le Parser n'est pas fait pour un usage
concurrent. Import de LiteParse différé : le registre se charge sans l'extra `liteparse`.

Les sorties du modèle sont sous licence restreinte (`licence_sortie`, `lecteurs.yaml`) : aucune
ne doit entrer dans le dépôt public (docs/lecteurs.md).
"""

import os
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Protocol

import pypdfium2 as pdfium
from pydantic import BaseModel, ConfigDict

from librarian_bench.compat import dossier_home
from librarian_bench.components.parsers.pdf_text import normaliser
from librarian_bench.config.lecteurs import dossier_modeles, dossier_paquet, ecarts, lecteur
from librarian_bench.core.errors import LibrarianBenchError
from librarian_bench.core.ids import sha16_bytes
from librarian_bench.core.types import Anchor, Block, DocMeta, ParsedDocument
from librarian_bench.registry import register

NOM = "ocria_nano"
LITEPARSE_VERSION = "2.26.0"
MODELE = "ocria-nano"
MODELE_REVISION = "1.5.2"
DPI = 200
OCR_FORCE = True
BACKEND_OCR = "ocria-nano"


class Moteur(Protocol):
    """Lit le texte brut de chaque page d'un PDF (une chaîne par page, dans l'ordre)."""

    def lire_pages(self, raw: bytes, nb_pages: int) -> Sequence[str]: ...


@contextmanager
def _environnement(valeurs: dict[str, str]) -> Iterator[None]:
    anciennes = {cle: os.environ.get(cle) for cle in valeurs}
    os.environ.update(valeurs)
    try:
        yield
    finally:
        for cle, valeur in anciennes.items():
            if valeur is None:
                os.environ.pop(cle, None)
            else:
                os.environ[cle] = valeur


class MoteurLiteParse:
    """LiteParse en processus : chaque page rendue à `DPI`, puis lue par OCRia-nano."""

    def __init__(self, dossier: Path) -> None:
        # Paquet complet et conforme à `lecteurs.yaml` avant tout chargement : LiteParse ne
        # télécharge rien au parsing, mais un fichier manquant y lève une `ParseError` à chaque
        # page, que `lire_pages` traduirait en `ValueError` (« Document illisible ignoré » par
        # `ingest`) ; sans ce contrôle, un modèle partiel viderait le Corpus en silence hors
        # de `run` (seul à avoir le préflight des lecteurs).
        paquet = dossier / _SPEC.paquet
        trouves = ecarts(_SPEC, paquet)
        if trouves:
            raise LibrarianBenchError(
                f"lecteur {NOM} : modèle {MODELE}@{MODELE_REVISION} absent ou d'empreinte "
                f"différente dans {paquet} ({len(trouves)} fichier(s), dont "
                f"{trouves[0].fichier}) ; lancez `librarian-bench installer --lecteur {NOM}`"
            )
        self._env = {"LITEPARSE_MODEL_DIR": str(dossier), "CUDA_VISIBLE_DEVICES": ""}
        try:
            from liteparse.parser import LiteParse  # pyright: ignore[reportMissingImports]
        except ImportError:
            raise LibrarianBenchError(
                f"lecteur {NOM} : LiteParse {LITEPARSE_VERSION} absent ; "
                "lancez `uv sync --extra liteparse`"
            ) from None
        with _environnement(self._env):
            self._lp: Any = LiteParse(
                ocr_enabled=True,
                ocr_backend=BACKEND_OCR,
                dpi=DPI,
                output_format="text",
                quiet=True,
            )

    def lire_pages(self, raw: bytes, nb_pages: int) -> list[str]:
        from liteparse.types import ParseError  # pyright: ignore[reportMissingImports]

        textes: list[str] = []
        with tempfile.TemporaryDirectory(prefix="lb-ocria-") as tmp, _environnement(self._env):
            source = Path(tmp) / "document.pdf"  # copie de l'entrée : `screenshot` lit un chemin
            source.write_bytes(raw)
            for numero in range(1, nb_pages + 1):
                try:
                    images = self._lp.screenshot(source, page_numbers=[numero])
                except ParseError as exc:
                    raise ValueError(f"PDF illisible (page {numero}) : {exc}") from exc
                if not images:
                    raise ValueError(f"PDF illisible (page {numero} non rendue)")
                if images[0].is_solid_fill:
                    textes.append("")
                    continue
                try:
                    resultat = self._lp.parse(images[0].image_bytes)
                except ParseError as exc:
                    raise ValueError(f"OCR impossible (page {numero}) : {exc}") from exc
                textes.append("\n".join(page.text for page in resultat.pages))
        return textes


def creer_moteur(dossier: Path) -> Moteur:
    """Point d'injection : les tests le remplacent par un faux moteur (sans LiteParse)."""
    return MoteurLiteParse(dossier)


def _nombre_de_pages(raw: bytes) -> int:
    try:
        pdf = pdfium.PdfDocument(raw)
    except (pdfium.PdfiumError, RuntimeError, OSError) as exc:
        raise ValueError(f"PDF illisible : {exc}") from exc
    try:
        return len(pdf)
    except (pdfium.PdfiumError, RuntimeError) as exc:
        raise ValueError(f"PDF illisible : {exc}") from exc
    finally:
        pdf.close()


_SPEC = lecteur(NOM)


@register("parser", NOM)
class OcriaNanoParser:
    """OCR de chaque page par OCRia-nano (LiteParse), à 200 dpi, sur CPU ; sorties sous licence
    restreinte (`licence_sortie`). Extra `liteparse` et modèle installé requis."""

    formats = frozenset({"pdf"})
    version = (
        f"liteparse {LITEPARSE_VERSION}; {MODELE} {MODELE_REVISION}; "
        f"ocr {'force' if OCR_FORCE else 'auto'}; {DPI}dpi; cpu; texte"
    )
    licence_sortie: str | None = _SPEC.licence_sortie

    class Params(BaseModel):
        model_config = ConfigDict(extra="forbid", frozen=True)

    def __init__(self, params: Any = None, ctx: Any = None) -> None:
        self._moteur: Moteur | None = None

    def _moteur_pret(self) -> Moteur:
        if self._moteur is None:
            home = dossier_home()
            if not dossier_paquet(_SPEC, home).is_dir():
                raise LibrarianBenchError(
                    f"lecteur {NOM} : modèle {MODELE}@{MODELE_REVISION} absent de "
                    f"{dossier_paquet(_SPEC, home)} ; lancez "
                    f"`librarian-bench installer --lecteur {NOM}`"
                )
            self._moteur = creer_moteur(dossier_modeles(_SPEC, home))
        return self._moteur

    def parse(self, source_path: str, raw: bytes, lang: str, meta: DocMeta) -> ParsedDocument:
        """`ValueError` si le PDF est illisible : l'ingestion signale le Document et l'ignore."""
        doc_id = sha16_bytes(raw)
        nb_pages = _nombre_de_pages(raw)
        textes = list(self._moteur_pret().lire_pages(raw, nb_pages))
        if len(textes) != nb_pages:
            raise ValueError(f"OCR incomplet : {len(textes)} page(s) lue(s) sur {nb_pages}")
        blocks: list[Block] = []
        anchors: dict[str, Anchor] = {}
        for numero, brut in enumerate(textes, start=1):
            anchor_id = f"{doc_id}#p{numero}"
            # L'Ancrage existe même pour une page sans texte (alors sans Block).
            anchors[anchor_id] = Anchor(
                anchor_id=anchor_id, doc_id=doc_id, source_path=source_path, page=numero
            )
            texte = normaliser(brut)
            if texte:
                blocks.append(Block(text=texte, anchor_id=anchor_id, kind="text"))
        return ParsedDocument(
            doc_id=doc_id,
            source_path=source_path,
            format="pdf",
            lang=lang,
            blocks=tuple(blocks),
            anchors=anchors,
            meta=meta,
        )
