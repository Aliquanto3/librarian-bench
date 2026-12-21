"""Socle des lecteurs PDF à moteur (stories 11.1 et 11.2) : compte des pages, assemblage du
`ParsedDocument` selon le contrat de `pdf_text` (un Block `text` et un Ancrage
`<doc_id>#p<page>` par page, AD-5), variables d'environnement posées le temps d'un appel.
"""

import os
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

import pypdfium2 as pdfium

from librarian_bench.components.parsers.pdf_text import normaliser
from librarian_bench.core.ids import sha16_bytes
from librarian_bench.core.types import Anchor, Block, DocMeta, ParsedDocument


@contextmanager
def environnement(valeurs: dict[str, str]) -> Iterator[None]:
    """Pose `valeurs` dans `os.environ` le temps du bloc, puis rend les anciennes valeurs (le
    banc tourne dans un seul fil, AD-11)."""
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


def nombre_de_pages(raw: bytes) -> int:
    """Pages du PDF (pypdfium2) ; `ValueError` si le PDF est illisible."""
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


def document_par_pages(
    source_path: str, raw: bytes, lang: str, meta: DocMeta, textes: Sequence[str], nb_pages: int
) -> ParsedDocument:
    """Un Ancrage par page (même sans texte) et un Block `text` par page non vide, texte passé
    par `normaliser` ; `ValueError` si le moteur n'a pas rendu une chaîne par page."""
    if len(textes) != nb_pages:
        raise ValueError(f"OCR incomplet : {len(textes)} page(s) lue(s) sur {nb_pages}")
    doc_id = sha16_bytes(raw)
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
