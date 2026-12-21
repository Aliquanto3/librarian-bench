"""Parser `docling` : Docling sur CPU, OCR de pleine page forcé, hors ligne (FR-63, AD-5).

Référence de lecture de documents du cadrage (niveau 4, « Formats »), comparée à `ocria_nano`
(story 11.3). Appel par l'API Python de Docling, dans le processus du banc : le temps CPU de
l'extraction est compté dans celui du processus.

Réglages figés (constantes écrites dans `version`, AD-10 : en changer un change la clé d'index
et invalide le cache de parsing) :
- OCR de pleine page forcé (`OcrMode.FULL_PAGE`) : la couche texte d'un PDF n'est jamais lue,
  chaque page est rendue à `OCR_ECHELLE` x 72 dpi (216 dpi) et lue par RapidOCR ; le PDF
  numérique et son scan passent par le même chemin.
- Moteur d'OCR : RapidOCR (PP-OCRv6 small : détection et reconnaissance) sur ONNX Runtime,
  build CPU de PyPI (`CPUExecutionProvider`), sans installation système ; classifieur
  d'orientation des lignes désactivé (`OCR_ORIENTATION`).
- Mise en page : modèle `heron` (transformers, torch CPU) ; ordre de lecture de Docling.
- Tableaux reconnus par TableFormer en mode précis (`accurate`), écrits en Markdown dans le
  texte de leur page.
- `NB_THREADS` fils de calcul (torch, ONNX Runtime), le même à chaque mesure ; appareil `cpu`
  (`AcceleratorDevice.CPU`), `CUDA_VISIBLE_DEVICES` vidé pendant les appels.
- Ni enrichissement de code ou de formules, ni classification ou description d'images, ni
  service distant ni greffon externe.

Modèles lus dans `<LIBRARIAN_BENCH_HOME>/modeles/docling/` (`artifacts_path`), installés par
`librarian-bench installer --lecteur docling`, empreintes contrôlées avant tout chargement ;
`HF_HUB_OFFLINE=1` pendant les appels : aucun téléchargement au parsing (NFR-1).

Texte d'une page : éléments de la page dans l'ordre de lecture de Docling (corps et
« mobilier » : en-têtes et pieds de page compris, comme `pdf_text`), texte des éléments
textuels, tableaux en Markdown, un élément par ligne ; les images ne rendent que le texte
qu'elles contiennent.

Les variables d'environnement sont posées le temps de chaque appel puis restaurées : le code du
banc tourne dans un seul fil (AD-11). Import de Docling différé : le registre se charge sans
l'extra `docling`.

Les sorties n'ont pas de licence restreinte (`licence_sortie` nulle dans `lecteurs.yaml`) : la
garde de la story 11.1 ne s'applique pas (docs/lecteurs.md).
"""

import io
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict

from librarian_bench.compat import dossier_home
from librarian_bench.components.parsers._pages import (
    document_par_pages,
    environnement,
    nombre_de_pages,
)
from librarian_bench.config.lecteurs import designation, dossier_modeles, ecarts, lecteur
from librarian_bench.core.errors import LibrarianBenchError
from librarian_bench.core.types import DocMeta, ParsedDocument
from librarian_bench.registry import register

NOM = "docling"
DOCLING_VERSION = "2.140.0"
# Bibliothèques du moteur d'OCR, épinglées dans l'extra `docling` (`pyproject.toml`) et écrites
# dans `version` : RapidOCR n'est borné par Docling qu'à `<4` ; une mise à jour de l'une d'elles
# change le texte lu, donc invalide le cache de parsing et la clé d'index (AD-10).
RAPIDOCR_VERSION = "3.10.0"
ONNXRUNTIME_VERSION = "1.32.0"
NB_THREADS = 4
OCR = f"rapidocr {RAPIDOCR_VERSION} pp-ocrv6 small onnxruntime {ONNXRUNTIME_VERSION}"
OCR_ECHELLE = 3.0  # x 72 dpi : 216 dpi
# Classifieur d'orientation des lignes de RapidOCR désactivé : il retournait à tort une ligne
# droite d'`affiche-regate.pdf` (lue alors à l'envers, mesuré à la story 11.2). Son modèle reste
# installé : Docling l'exige au chargement.
OCR_ORIENTATION = False
TABLEAUX = "tableformer accurate"

_SPEC = lecteur(NOM)


class Moteur(Protocol):
    """Lit le texte de chaque page d'un PDF (une chaîne par page, dans l'ordre)."""

    def lire_pages(self, raw: bytes, nb_pages: int) -> Sequence[str]: ...


def texte_page(document: Any, page: int) -> str:
    """Texte d'une page d'un `DoclingDocument` : éléments dans l'ordre de lecture, texte des
    éléments textuels, tableaux en Markdown, un élément par ligne."""
    from docling_core.types.doc.common.content_layer import (  # pyright: ignore[reportMissingImports]
        ContentLayer,
    )
    from docling_core.types.doc.items.table.table import (  # pyright: ignore[reportMissingImports]
        TableItem,
    )
    from docling_core.types.doc.items.text import TextItem  # pyright: ignore[reportMissingImports]

    morceaux: list[str] = []
    for element, _niveau in document.iterate_items(
        page_no=page,
        traverse_pictures=True,
        included_content_layers={ContentLayer.BODY, ContentLayer.FURNITURE},
    ):
        if isinstance(element, TableItem):
            morceaux.append(element.export_to_markdown(doc=document))
        elif isinstance(element, TextItem):
            morceaux.append(element.text)
    return "\n".join(m for m in morceaux if m.strip())


class MoteurDocling:
    """Docling en processus, réglé par les constantes du module, modèles lus dans `dossier`."""

    def __init__(self, dossier: Path) -> None:
        # Modèles complets et conformes à `lecteurs.yaml` avant tout chargement : Docling lève
        # sinon une erreur par Document, qu'`ingest` ne doit pas prendre pour un PDF illisible.
        trouves = ecarts(_SPEC, dossier)
        if trouves:
            raise LibrarianBenchError(
                f"lecteur {NOM} : {designation(_SPEC)} absents ou d'empreinte différente dans "
                f"{dossier} ({len(trouves)} fichier(s), dont {trouves[0].fichier}) ; lancez "
                f"`librarian-bench installer --lecteur {NOM}`"
            )
        self._env = {"HF_HUB_OFFLINE": "1", "CUDA_VISIBLE_DEVICES": ""}
        with environnement(self._env):
            try:
                from docling.datamodel.accelerator_options import (  # pyright: ignore[reportMissingImports]
                    AcceleratorDevice,
                    AcceleratorOptions,
                )
                from docling.datamodel.base_models import (  # pyright: ignore[reportMissingImports]
                    InputFormat,
                )
                from docling.datamodel.pipeline_options import (  # pyright: ignore[reportMissingImports]
                    OcrMode,
                    PdfPipelineOptions,
                    RapidOcrOptions,
                    TableFormerMode,
                    TableStructureOptions,
                )
                from docling.document_converter import (  # pyright: ignore[reportMissingImports]
                    DocumentConverter,
                    PdfFormatOption,
                )
                from docling.utils.accelerator_utils import (  # pyright: ignore[reportMissingImports]
                    decide_device,
                )
            except ImportError:
                raise LibrarianBenchError(
                    f"lecteur {NOM} : Docling {DOCLING_VERSION} absent ; "
                    "lancez `uv sync --extra docling`"
                ) from None
            options = PdfPipelineOptions(
                artifacts_path=dossier,
                enable_remote_services=False,
                allow_external_plugins=False,
                accelerator_options=AcceleratorOptions(
                    device=AcceleratorDevice.CPU, num_threads=NB_THREADS
                ),
                do_ocr=True,
                ocr_options=RapidOcrOptions(
                    backend="onnxruntime",
                    mode=OcrMode.FULL_PAGE,
                    model_size="small",
                    scale=OCR_ECHELLE,
                    use_cls=OCR_ORIENTATION,
                ),
                do_table_structure=True,
                table_structure_options=TableStructureOptions(mode=TableFormerMode.ACCURATE),
                do_code_enrichment=False,
                do_formula_enrichment=False,
                do_picture_classification=False,
                do_picture_description=False,
                do_chart_extraction=False,
                generate_page_images=False,
                generate_picture_images=False,
            )
            # Appareil retenu par Docling pour ses modèles (« cpu » attendu, test réel).
            self.appareil: str = decide_device(options.accelerator_options.device)
            self._convertisseur: Any = DocumentConverter(
                format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
            )
            self._convertisseur.initialize_pipeline(InputFormat.PDF)

    def lire_pages(self, raw: bytes, nb_pages: int) -> list[str]:
        from docling.datamodel.base_models import (  # pyright: ignore[reportMissingImports]
            ConversionStatus,
            DocumentStream,
        )
        from docling.exceptions import ConversionError  # pyright: ignore[reportMissingImports]

        source = DocumentStream(name="document.pdf", stream=io.BytesIO(raw))
        with environnement(self._env):
            try:
                resultat = self._convertisseur.convert(source, raises_on_error=True)
            except ConversionError as exc:
                raise ValueError(f"PDF illisible : {exc}") from exc
        if resultat.status != ConversionStatus.SUCCESS:
            raise ValueError(f"PDF illisible : conversion {resultat.status.value}")
        return [texte_page(resultat.document, n) for n in range(1, nb_pages + 1)]


def creer_moteur(dossier: Path) -> Moteur:
    """Point d'injection : les tests le remplacent par un faux moteur (sans Docling)."""
    return MoteurDocling(dossier)


def _version() -> str:
    modeles = "; ".join(f"{m.nom} {m.revision}" for m in _SPEC.modeles)
    dpi = round(72 * OCR_ECHELLE)
    orientation = "avec" if OCR_ORIENTATION else "sans"
    return (
        f"docling {DOCLING_VERSION}; {modeles}; ocr pleine page {OCR} {dpi}dpi "
        f"{orientation} orientation; "
        f"tableaux {TABLEAUX} markdown; {NB_THREADS} threads; cpu; texte"
    )


@register("parser", NOM)
class DoclingParser:
    """Docling sur CPU : OCR de pleine page (RapidOCR), mise en page et tableaux (Markdown),
    hors ligne. Extra `docling` et modèles installés requis."""

    formats = frozenset({"pdf"})
    version = _version()
    licence_sortie: str | None = _SPEC.licence_sortie

    class Params(BaseModel):
        model_config = ConfigDict(extra="forbid", frozen=True)

    def __init__(self, params: Any = None, ctx: Any = None) -> None:
        self._moteur: Moteur | None = None

    def _moteur_pret(self) -> Moteur:
        if self._moteur is None:
            self._moteur = creer_moteur(dossier_modeles(_SPEC, dossier_home()))
        return self._moteur

    def parse(self, source_path: str, raw: bytes, lang: str, meta: DocMeta) -> ParsedDocument:
        """`ValueError` si le PDF est illisible : l'ingestion signale le Document et l'ignore."""
        nb_pages = nombre_de_pages(raw)
        textes = list(self._moteur_pret().lire_pages(raw, nb_pages))
        return document_par_pages(source_path, raw, lang, meta, textes, nb_pages)
