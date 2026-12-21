"""Test réel du lecteur `docling` (story 11.2) : Docling sur CPU, OCR de pleine page, hors ligne.

`uv run pytest -q -m real_local tests/real/test_real_docling.py`. Sauté si l'extra `docling` ou
les modèles (installés par `librarian-bench installer --lecteur docling` dans
`<LIBRARIAN_BENCH_HOME>/modeles/docling/`) manquent. Le marqueur `real_local` rouvre les sockets
(`tests/conftest.py`) : le test les referme avant de parser.

Licence des sorties (docs/lecteurs.md) : le texte extrait n'est jamais affiché ni écrit, ni dans
une assertion, ni dans un message d'échec, ni dans un fichier ; seuls les ratios et les temps
sont affichés.
"""

import difflib
import io
import re
import time
import unicodedata
from pathlib import Path

import pypdfium2 as pdfium
import pytest
import pytest_socket

from librarian_bench.compat import dossier_home
from librarian_bench.config.lecteurs import bibliotheque_installee, dossier_modeles, ecarts, lecteur
from librarian_bench.core.types import DocMeta

pytestmark = pytest.mark.real_local

PDF_SRC = Path(__file__).resolve().parents[2] / "corpora" / "minicorpus" / "pdf-src"
DOCS = PDF_SRC.parent / "docs"
DPI = 200
SEUIL = 0.95


def _mots(texte: str) -> list[str]:
    return re.findall(r"\w+", unicodedata.normalize("NFKC", texte).lower())


def _scan_200_dpi(pdf: Path) -> bytes:
    """La page du PDF rendue en image à 200 dpi, puis remise en PDF image seule (un « scan »)."""
    pytest.importorskip("PIL")
    doc = pdfium.PdfDocument(pdf)
    try:
        assert len(doc) == 1
        page = doc[0].render(scale=DPI / 72)  # pyright: ignore[reportArgumentType]  (float admis)
        image = page.to_pil().convert("L")
    finally:
        doc.close()
    tampon = io.BytesIO()
    image.save(tampon, format="PDF", resolution=float(DPI))
    return tampon.getvalue()


def _etat(dossier: Path) -> dict[str, tuple[int, int]]:
    """Fichiers du dossier des modèles, avec taille et date : rien ne doit y changer."""
    return {
        str(p.relative_to(dossier)): (p.stat().st_size, p.stat().st_mtime_ns)
        for p in sorted(dossier.rglob("*"))
        if p.is_file()
    }


def test_affiche_regate_scannee_puis_numerique_lue_hors_ligne_sur_cpu(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spec = lecteur("docling")
    if not bibliotheque_installee(spec):
        pytest.skip("extra docling absent : uv sync --extra docling")
    dossier = dossier_modeles(spec, dossier_home())
    if ecarts(spec, dossier):
        pytest.skip(f"modèles absents ou incomplets dans {dossier} : installer --lecteur docling")

    from librarian_bench.components.parsers.docling import DoclingParser

    reference = _mots((PDF_SRC / "affiche-regate.txt").read_text(encoding="utf-8"))
    sources = {
        "image 200 dpi": _scan_200_dpi(DOCS / "affiche-regate.pdf"),
        "pdf d'origine": (DOCS / "affiche-regate.pdf").read_bytes(),
    }
    avant = _etat(dossier)
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")
    # `disable_socket` ne couvre que les sockets Python ; un client HTTP natif (hf_xet) suit les
    # variables de proxy : un proxy fermé fait échouer tout téléchargement natif.
    for cle in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy", "all_proxy"):
        monkeypatch.setenv(cle, "http://127.0.0.1:9")
    for cle in ("NO_PROXY", "no_proxy"):
        monkeypatch.delenv(cle, raising=False)

    parser = DoclingParser()
    ratios: dict[str, float] = {}
    temps: dict[str, float] = {}
    pytest_socket.disable_socket()
    try:
        for nom, raw in sources.items():
            debut = time.perf_counter()
            doc = parser.parse(f"affiche-regate ({nom}).pdf", raw, "fr", DocMeta())
            temps[nom] = time.perf_counter() - debut
            n_ancrages, n_blocks = len(doc.anchors), len(doc.blocks)  # jamais `doc` en assert
            assert (n_ancrages, n_blocks) == (1, 1), nom
            hypothese = _mots("\n".join(b.text for b in doc.blocks))
            ratios[nom] = difflib.SequenceMatcher(
                None, reference, hypothese, autojunk=False
            ).ratio()
            del hypothese, doc
    finally:
        pytest_socket.enable_socket()

    moteur = parser._moteur  # pyright: ignore[reportPrivateUsage]
    assert getattr(moteur, "appareil", None) == "cpu"
    import torch  # pyright: ignore[reportMissingImports]

    assert not torch.cuda.is_initialized()
    assert _etat(dossier) == avant  # aucun fichier téléchargé ni modifié
    for nom in sources:
        print(f"docling affiche-regate, {nom} : ratio {ratios[nom]:.3f}, {temps[nom]:.1f} s")
    assert all(r >= SEUIL for r in ratios.values()), {k: round(v, 3) for k, v in ratios.items()}
