"""Test réel du lecteur `ocria_nano` (story 11.1) : OCRia-nano par LiteParse, sur CPU, hors ligne.

`uv run pytest -q -m real_local tests/real/test_real_ocria_nano.py`. Sauté si l'extra `liteparse`
ou le modèle (installé par `librarian-bench installer --lecteur ocria_nano` dans
`<LIBRARIAN_BENCH_HOME>/modeles/`) manque. Le marqueur `real_local` rouvre les sockets
(`tests/conftest.py`) : le test les referme avant de parser.

Licence du modèle (docs/lecteurs.md) : le texte extrait n'est jamais affiché ni écrit, ni dans
une assertion, ni dans un message d'échec, ni dans un fichier ; seul le ratio est affiché.
"""

import ctypes
import difflib
import io
import re
import sys
import unicodedata
from pathlib import Path

import pypdfium2 as pdfium
import pytest
import pytest_socket

from librarian_bench.compat import dossier_home
from librarian_bench.config.lecteurs import (
    bibliotheque_installee,
    dossier_paquet,
    ecarts,
    fichiers_attendus,
    lecteur,
)
from librarian_bench.core.types import DocMeta

pytestmark = pytest.mark.real_local

PDF_SRC = Path(__file__).resolve().parents[2] / "corpora" / "minicorpus" / "pdf-src"
DOCS = PDF_SRC.parent / "docs"
DPI = 200
SEUIL = 0.95


def _mots(texte: str) -> list[str]:
    return re.findall(r"\w+", unicodedata.normalize("NFKC", texte).lower())


def _modules_charges() -> list[str] | None:
    """Bibliothèques chargées dans le processus (Windows, Linux) ; `None` ailleurs."""
    if sys.platform == "win32":
        from ctypes import wintypes

        k32 = ctypes.WinDLL("kernel32")
        psapi = ctypes.WinDLL("psapi")
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.EnumProcessModules.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(wintypes.HMODULE),
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
        ]
        k32.GetModuleFileNameW.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
        modules = (wintypes.HMODULE * 4096)()
        taille = wintypes.DWORD()
        if not psapi.EnumProcessModules(
            k32.GetCurrentProcess(), modules, ctypes.sizeof(modules), ctypes.byref(taille)
        ):
            return None
        noms = []
        for i in range(taille.value // ctypes.sizeof(wintypes.HMODULE)):
            tampon = ctypes.create_unicode_buffer(1024)
            k32.GetModuleFileNameW(modules[i], tampon, 1024)
            noms.append(tampon.value)
        return noms
    maps = Path("/proc/self/maps")
    if maps.is_file():
        return sorted(
            {ligne.split()[-1] for ligne in maps.read_text().splitlines() if "/" in ligne}
        )
    return None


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


def test_affiche_regate_scannee_lue_hors_ligne_sur_cpu(monkeypatch: pytest.MonkeyPatch) -> None:
    spec = lecteur("ocria_nano")
    if not bibliotheque_installee(spec):
        pytest.skip("extra liteparse absent : uv sync --extra liteparse")
    home = dossier_home()
    paquet = dossier_paquet(spec, home)
    if ecarts(spec, paquet):
        pytest.skip(
            f"modèle absent ou incomplet dans {paquet} : librarian-bench installer --lecteur"
        )
    if _modules_charges() is None:
        pytest.skip("liste des bibliothèques chargées indisponible sur cette plateforme")

    from librarian_bench.components.parsers.ocria_nano import OcriaNanoParser

    raw = _scan_200_dpi(DOCS / "affiche-regate.pdf")
    # `disable_socket` ne couvre que les sockets Python ; le client HTTP natif de LiteParse
    # (reqwest) suit les variables de proxy : un proxy fermé fait échouer tout téléchargement
    # natif (vérifié à la revue : `models.pull` y échoue, « error sending request »).
    for cle in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy", "all_proxy"):
        monkeypatch.setenv(cle, "http://127.0.0.1:9")
    for cle in ("NO_PROXY", "no_proxy"):
        monkeypatch.delenv(cle, raising=False)
    pytest_socket.disable_socket()
    try:
        doc = OcriaNanoParser().parse("affiche-regate-scan.pdf", raw, "fr", DocMeta())
        modules = _modules_charges() or []
    finally:
        pytest_socket.enable_socket()

    # ONNX Runtime chargé : celui du paquet installé (build CPU, empreinte de `lecteurs.yaml`,
    # fournisseur CPUExecutionProvider seul), sans bibliothèque de fournisseur GPU.
    ort = [m for m in modules if "onnxruntime" in Path(m).name.lower()]
    runtime = next(r for r in fichiers_attendus(spec) if r.startswith("runtime/"))
    assert [Path(m).resolve() for m in ort] == [(paquet / runtime).resolve()]
    assert not [m for m in modules if "providers" in Path(m).name.lower()]

    n_ancrages, n_blocks = len(doc.anchors), len(doc.blocks)  # jamais `doc` dans un assert
    assert (n_ancrages, n_blocks) == (1, 1)
    reference = (PDF_SRC / "affiche-regate.txt").read_text(encoding="utf-8")
    hypothese = "\n".join(b.text for b in doc.blocks)
    ratio = difflib.SequenceMatcher(
        None, _mots(reference), _mots(hypothese), autojunk=False
    ).ratio()
    del hypothese, doc
    print(f"ocria_nano affiche-regate : ratio {ratio:.3f}")
    assert ratio >= SEUIL, f"ratio {ratio:.3f} < {SEUIL}"
