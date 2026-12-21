"""Lecteur `docling` (story 11.2) : contrat des lecteurs PDF avec un faux convertisseur, texte
d'une page, `version`, licences des modèles, préflight de `run`, `registre`,
`installer --lecteur docling`.

Aucun appel à Docling ni au réseau : le moteur est remplacé par un faux (`creer_moteur`) et les
deux accès au réseau de l'installeur (`snapshot_hf`, `telecharger_url`) par des doubles qui
écrivent des fichiers.
"""

import hashlib
import importlib.metadata
import re
import tomllib
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml
from fpdf import FPDF
from pydantic import ValidationError
from typer.testing import CliRunner

from librarian_bench import registry
from librarian_bench.cli import app
from librarian_bench.components.parsers import docling
from librarian_bench.components.parsers.docling import DoclingParser, texte_page
from librarian_bench.config.lecteurs import (
    Ecart,
    Lecteur,
    ModeleTelecharge,
    chemin_lecteurs,
    dossier_modeles,
    dossier_paquet,
    ecarts,
    fichiers_attendus,
    lecteur,
)
from librarian_bench.config.validate import validate_file
from librarian_bench.core.errors import LibrarianBenchError, ValidationFailed
from librarian_bench.core.ids import sha16_bytes
from librarian_bench.core.types import DocMeta
from librarian_bench.corpus.declare import licence_restrictive
from librarian_bench.corpus.ingest import versions_parsers
from librarian_bench.runner import installer as inst
from librarian_bench.runner.index_cache import index_key

RACINE = Path(__file__).resolve().parents[3]
MINI = RACINE / "corpora" / "minicorpus"
SPEC = lecteur("docling")
HERON = "8f39ad3c0b4c58e9c2d2c84a38465abf757272d8"
TABLEFORMER = "fc0f2d45e2218ea24bce5045f58a389aed16dc23"
NOMS = "docling-layout-heron, tableformer-accurate, rapidocr-pp-ocrv6-small"


def _pdf(pages: int) -> bytes:
    pdf = FPDF()
    for _ in range(pages):
        pdf.add_page()
    return bytes(pdf.output())


class _Faux:
    """Faux convertisseur Docling : rend des textes de page fixés, journalise ses appels."""

    def __init__(self, textes: Sequence[str]) -> None:
        self.textes = list(textes)
        self.appels: list[tuple[bytes, int]] = []

    def lire_pages(self, raw: bytes, nb_pages: int) -> list[str]:
        self.appels.append((raw, nb_pages))
        return self.textes


@pytest.fixture
def faux(bench_home: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Faux convertisseur qui rend 3 pages dont une vide (« A », « », « C »)."""
    etat: dict[str, Any] = {"moteur": _Faux(["A", "", "C"]), "dossiers": []}

    def creer(dossier: Path) -> _Faux:
        etat["dossiers"].append(dossier)
        return etat["moteur"]

    monkeypatch.setattr(docling, "creer_moteur", creer)
    return etat


# -- contrat des lecteurs PDF -------------------------------------------------------------------


def test_trois_pages_dont_une_vide(faux: dict[str, Any], bench_home: Path) -> None:
    raw = _pdf(3)
    doc = DoclingParser(DoclingParser.Params(), None).parse("docs/s.pdf", raw, "fr", DocMeta())
    did = sha16_bytes(raw)
    assert doc.doc_id == did and doc.format == "pdf" and doc.lang == "fr"
    assert list(doc.anchors) == [f"{did}#p1", f"{did}#p2", f"{did}#p3"]
    assert [a.page for a in doc.anchors.values()] == [1, 2, 3]
    assert all(a.source_path == "docs/s.pdf" for a in doc.anchors.values())
    assert [(b.anchor_id, b.text, b.kind) for b in doc.blocks] == [
        (f"{did}#p1", "A", "text"),
        (f"{did}#p3", "C", "text"),
    ]
    assert faux["moteur"].appels == [(raw, 3)]
    assert faux["dossiers"] == [bench_home / "modeles" / "docling"]


def test_texte_passe_par_normaliser(faux: dict[str, Any]) -> None:
    faux["moteur"].textes = ["  régle\x02ment ﬁn\u00a0\r\n| a | b |  ", " \n ", "C"]
    doc = DoclingParser().parse("s.pdf", _pdf(3), "fr", DocMeta())
    assert [b.text for b in doc.blocks] == ["réglement fin\n| a | b |", "C"]
    assert len(doc.anchors) == 3


def test_convertisseur_cree_une_fois_par_parser(faux: dict[str, Any]) -> None:
    parser = DoclingParser()
    parser.parse("a.pdf", _pdf(3), "fr", DocMeta())
    parser.parse("b.pdf", _pdf(3), "fr", DocMeta())
    assert len(faux["dossiers"]) == 1 and len(faux["moteur"].appels) == 2


def test_pdf_illisible_value_error_sans_appel_au_moteur(faux: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="PDF illisible"):
        DoclingParser().parse("x.pdf", _pdf(1)[:40], "fr", DocMeta())
    with pytest.raises(ValueError, match="PDF illisible"):
        DoclingParser().parse("x.pdf", b"pas un pdf", "fr", DocMeta())
    assert faux["moteur"].appels == [] and faux["dossiers"] == []


def test_moteur_qui_rend_un_autre_nombre_de_pages_value_error(faux: dict[str, Any]) -> None:
    faux["moteur"].textes = ["A", "B"]
    with pytest.raises(ValueError, match="2 page\\(s\\) lue\\(s\\) sur 3"):
        DoclingParser().parse("x.pdf", _pdf(3), "fr", DocMeta())


def test_moteur_reel_refuse_des_modeles_partiels_avant_docling(tmp_path: Path) -> None:
    """Des modèles incomplets n'atteignent pas Docling : erreur avec la commande à lancer, qui
    n'est pas une `ValueError` (sinon `ingest` ignorerait chaque Document comme illisible)."""
    (tmp_path / "RapidOcr").mkdir()
    (tmp_path / "RapidOcr" / "PP-OCRv6_det_small.onnx").write_bytes(b"partiel")
    with pytest.raises(LibrarianBenchError) as exc:
        docling.MoteurDocling(tmp_path)
    assert not isinstance(exc.value, ValueError)
    assert f"modèles {NOMS} absents ou d'empreinte différente" in str(exc.value)
    assert "(8 fichier(s), dont " in str(exc.value)
    assert "`librarian-bench installer --lecteur docling`" in str(exc.value)


def test_texte_d_une_page_ordre_de_lecture_et_tableau_en_markdown() -> None:
    pytest.importorskip("docling_core")
    from docling_core.types.doc.base import (  # pyright: ignore[reportMissingImports]
        BoundingBox,
        Size,
    )
    from docling_core.types.doc.common.content_layer import (  # pyright: ignore[reportMissingImports]
        ContentLayer,
    )
    from docling_core.types.doc.common.reference import (  # pyright: ignore[reportMissingImports]
        ProvenanceItem,
    )
    from docling_core.types.doc.document import (  # pyright: ignore[reportMissingImports]
        DoclingDocument,
    )
    from docling_core.types.doc.items.table.table_data import (  # pyright: ignore[reportMissingImports]
        TableCell,
        TableData,
    )
    from docling_core.types.doc.labels import (  # pyright: ignore[reportMissingImports]
        DocItemLabel,
    )

    doc = DoclingDocument(name="t")
    for n in (1, 2, 3):
        doc.add_page(page_no=n, size=Size(width=100, height=100))

    def prov(page: int) -> Any:
        return ProvenanceItem(page_no=page, bbox=BoundingBox(l=0, t=0, r=1, b=1), charspan=(0, 1))

    doc.add_text(
        label=DocItemLabel.PAGE_HEADER,
        text="Club nautique",
        prov=prov(1),
        content_layer=ContentLayer.FURNITURE,
    )
    doc.add_title(text="Régate", prov=prov(1))
    doc.add_text(label=DocItemLabel.TEXT, text="Départ à 10 h.", prov=prov(1))
    lignes = [["Série", "Heure"], ["Optimist", "10 h"]]
    cellules = [
        TableCell(
            text=t,
            start_row_offset_idx=r,
            end_row_offset_idx=r + 1,
            start_col_offset_idx=c,
            end_col_offset_idx=c + 1,
            column_header=r == 0,
        )
        for r, ligne in enumerate(lignes)
        for c, t in enumerate(ligne)
    ]
    doc.add_table(data=TableData(num_rows=2, num_cols=2, table_cells=cellules), prov=prov(1))
    doc.add_text(label=DocItemLabel.TEXT, text="Page deux.", prov=prov(2))

    assert texte_page(doc, 1) == (
        "Club nautique\nRégate\nDépart à 10 h.\n"
        "| Série    | Heure   |\n|----------|---------|\n| Optimist | 10 h    |"
    )
    assert texte_page(doc, 2) == "Page deux."
    assert texte_page(doc, 3) == ""


# -- enregistrement, version, licences ---------------------------------------------------------


def test_enregistre_format_pdf_params_vides_et_licence() -> None:
    registry.discover()
    assert registry.get("parser", "docling") is DoclingParser
    assert DoclingParser.formats == {"pdf"}
    assert DoclingParser.Params.model_fields == {}
    assert DoclingParser.licence_sortie is None
    assert SPEC.licence_sortie is None


def test_version_porte_docling_revisions_et_reglages() -> None:
    v = DoclingParser.version
    assert v == (
        f"docling 2.140.0; docling-layout-heron {HERON}; tableformer-accurate {TABLEFORMER}; "
        "rapidocr-pp-ocrv6-small v3.10.0; ocr pleine page rapidocr 3.10.0 pp-ocrv6 small "
        "onnxruntime 1.32.0 216dpi sans orientation; tableaux tableformer accurate markdown; "
        "4 threads; cpu; texte"
    )
    assert (SPEC.bibliotheque.nom, SPEC.bibliotheque.version) == ("docling", "2.140.0")
    assert versions_parsers("docling") == {"docling": v}


def test_versions_de_version_epinglees_dans_l_extra() -> None:
    """Docling, RapidOCR et ONNX Runtime : la version écrite dans `version` est celle épinglée
    dans l'extra `docling` (et dans `lecteurs.yaml` pour Docling) ; sinon une mise à jour
    changerait le texte lu sans invalider le cache de parsing (AD-10)."""
    projet = tomllib.loads((RACINE / "pyproject.toml").read_text(encoding="utf-8"))
    extra = projet["project"]["optional-dependencies"]["docling"]
    epingles = dict(re.fullmatch(r"([a-z0-9_.-]+)==(\S+)", r).groups() for r in extra)  # type: ignore[misc]
    assert epingles == {
        "docling": docling.DOCLING_VERSION,
        "rapidocr": docling.RAPIDOCR_VERSION,
        "onnxruntime": docling.ONNXRUNTIME_VERSION,
    }
    assert SPEC.bibliotheque.version == docling.DOCLING_VERSION
    for nom, version in epingles.items():
        assert f"{nom} {version}" in DoclingParser.version


def test_changer_la_version_change_la_cle_d_index(monkeypatch: pytest.MonkeyPatch) -> None:
    arch: Any = SimpleNamespace(
        name="bm25_only", index_key=lambda: {"k": 5}, ctx=SimpleNamespace(parser="docling")
    )
    avant = index_key("empreinte", arch)
    monkeypatch.setattr(DoclingParser, "version", DoclingParser.version.replace("4 thr", "8 thr"))
    assert index_key("empreinte", arch) != avant


def test_licence_sortie_suit_la_liste_blanche_spdx_sur_le_fichier_livre() -> None:
    """`licence_sortie` vaut la licence des modèles hors de la liste blanche SPDX de la story
    8.1, sinon `null` ; licences relevées sur les fiches Hugging Face et ModelScope."""
    brut = yaml.safe_load(chemin_lecteurs().read_text(encoding="utf-8"))["docling"]
    licences = {m["nom"]: m["licence"] for m in brut["modeles"]}
    assert licences == {
        "docling-layout-heron": "Apache-2.0",
        "tableformer-accurate": "CDLA-Permissive-2.0",
        "rapidocr-pp-ocrv6-small": "Apache-2.0",
    }
    fautives = sorted({lic for lic in licences.values() if licence_restrictive(lic)})
    assert fautives == []
    assert brut["licence_sortie"] == (", ".join(fautives) or None) is None


def test_docs_lecteurs_reprend_chaque_licence() -> None:
    docs = (RACINE / "docs" / "lecteurs.md").read_text(encoding="utf-8")
    section = docs[docs.index("## Docling") :]
    for m in SPEC.modeles:
        assert re.search(rf"`{re.escape(m.nom)}`[^\n]*{re.escape(m.licence)}", section), m.nom
    assert "CDLA-Permissive-2.0" in section and "www.modelscope.cn" in section


def test_registre_liste_docling_sans_licence_de_sortie() -> None:
    res = CliRunner().invoke(app, ["registre", "--kind", "parser"])
    assert res.exit_code == 0, res.output
    blocs: dict[str, list[str]] = {}
    for ligne in res.output.splitlines():
        if ligne.startswith("parser / "):
            blocs[ligne.split(" : ")[0].removeprefix("parser / ")] = []
        else:
            list(blocs.values())[-1].append(ligne)
    assert not any("Licence des sorties" in ligne for ligne in blocs["docling"])
    assert blocs["docling"][-1] == "    Params : aucun"


# -- forme de `lecteurs.yaml` -------------------------------------------------------------------


def test_fichiers_attendus_relatifs_au_dossier_des_modeles(bench_home: Path) -> None:
    attendus = fichiers_attendus(SPEC, "plateforme-quelconque")  # pas d'ONNX Runtime à part
    assert len(attendus) == 8
    assert attendus["RapidOcr/PP-OCRv6_rec_small.onnx"] == (
        "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884"
    )
    assert dossier_paquet(SPEC, bench_home) == dossier_modeles(SPEC, bench_home)
    assert dossier_modeles(SPEC, bench_home) == bench_home / "modeles" / "docling"


@pytest.mark.parametrize(
    ("modifs", "message"),
    [
        ({"urls": {"a/x": "https://exemple/x"}}, "l'un des deux exactement"),
        ({"fichiers": {"ailleurs/x": "0" * 64}}, "fichiers hors de docling-project--docling-"),
    ],
)
def test_modele_d_origine_ambigue_refuse(modifs: dict[str, Any], message: str) -> None:
    brut = SPEC.modeles[0].model_dump() | modifs
    with pytest.raises(ValidationError, match=message):
        ModeleTelecharge.model_validate(brut)


def test_lecteur_a_la_fois_paquet_et_modeles_refuse() -> None:
    brut = SPEC.model_dump() | {"paquet": "x"}
    with pytest.raises(ValidationError, match="`modeles` exclut"):
        Lecteur.model_validate(brut)


# -- validation et préflight de `run` -----------------------------------------------------------


def _experience(tmp_path: Path, parser: dict[str, Any]) -> Path:
    donnees = {
        "experiment_id": "docling-preflight",
        "seed": 1,
        "profile": "test",
        "corpus": str(MINI / "corpus.yaml"),
        "questions": str(MINI / "questions.yaml"),
        "split": "test",
        "configurations": [{"id": "dl", "architecture": "bm25_only", "parser": parser}],
    }
    chemin = tmp_path / "experience.yaml"
    chemin.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    return chemin


def _version_docling(monkeypatch: pytest.MonkeyPatch, version: str | None) -> None:
    """Métadonnées de paquets installés (frontière externe) : docling absent ou à `version`."""
    vraie = importlib.metadata.version

    def lue(nom: str) -> str:
        if nom != "docling":
            return vraie(nom)
        if version is None:
            raise importlib.metadata.PackageNotFoundError(nom)
        return version

    monkeypatch.setattr(importlib.metadata, "version", lue)


def test_params_donnes_a_docling_refuses_a_la_validation(tmp_path: Path, bench_home: Path) -> None:
    exp = _experience(tmp_path, {"name": "docling", "params": {"threads": 8}})
    with pytest.raises(ValidationFailed) as e:
        validate_file(exp)
    assert any("threads" in err.path or "threads" in err.message for err in e.value.errors)
    res = CliRunner().invoke(app, ["run", str(exp)])
    assert res.exit_code == 2, res.output
    assert "Expérience invalide" in res.output


def _sans_trace_de_parsing(bench_home: Path) -> None:
    assert not (bench_home / "parse_cache").exists()
    assert not (bench_home / "runs").exists()


@pytest.mark.parametrize("version", [None, "2.139.0"])
def test_preflight_extra_absent_code_4(
    tmp_path: Path, bench_home: Path, monkeypatch: pytest.MonkeyPatch, version: str | None
) -> None:
    _version_docling(monkeypatch, version)
    exp = _experience(tmp_path, {"name": "docling"})
    validate_file(exp)  # la validation passe sans l'extra
    res = CliRunner().invoke(app, ["run", str(exp)])
    assert res.exit_code == 4, res.output
    assert "Validation réussie." in res.output
    assert "Préflight échoué : 1 dépendance(s) manquante(s)." in res.output
    assert "lecteur docling : docling 2.140.0 absent (extra « docling ») ; " in res.output
    assert "`uv sync --extra docling`" in res.output
    _sans_trace_de_parsing(bench_home)


def test_preflight_modeles_absents_code_4(
    tmp_path: Path, bench_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _version_docling(monkeypatch, "2.140.0")
    res = CliRunner().invoke(app, ["run", str(_experience(tmp_path, {"name": "docling"}))])
    assert res.exit_code == 4, res.output
    assert f"lecteur docling : modèles {NOMS} absents ou d'empreinte différente" in res.output
    assert "(8 fichier(s) : RapidOcr/PP-OCRv6_det_small.onnx, " in res.output
    assert "`librarian-bench installer --lecteur docling`" in res.output
    _sans_trace_de_parsing(bench_home)


# -- `librarian-bench installer --lecteur docling` ----------------------------------------------


def _ecrire(chemin: Path, octets: bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_bytes(octets)


@pytest.fixture
def reseau(bench_home: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, list[Any]]:
    """Les deux accès au réseau de l'installeur remplacés : chaque fichier demandé est écrit
    avec des octets faux (« faux <chemin> »)."""
    _version_docling(monkeypatch, "2.140.0")
    journal: dict[str, list[Any]] = {"hf": [], "url": []}

    def snapshot(depot: str, revision: str, dossier: Path, motifs: list[str]) -> None:
        journal["hf"].append((depot, revision, dossier, motifs))
        for motif in motifs:
            _ecrire(dossier / motif, b"faux " + motif.encode())

    def url(adresse: str, chemin: Path) -> None:
        journal["url"].append((adresse, chemin))
        _ecrire(chemin, b"faux " + chemin.name.encode())

    monkeypatch.setattr(inst, "snapshot_hf", snapshot)
    monkeypatch.setattr(inst, "telecharger_url", url)
    return journal


def test_installer_ecart_d_empreinte_supprime_et_code_1(
    bench_home: Path, reseau: dict[str, list[Any]]
) -> None:
    avant = chemin_lecteurs().read_bytes()
    res = CliRunner().invoke(app, ["installer", "--lecteur", "docling"])
    assert res.exit_code == 1, res.output
    racine = dossier_modeles(SPEC, bench_home)
    assert reseau["hf"] == [
        (
            "docling-project/docling-layout-heron",
            HERON,
            racine / "docling-project--docling-layout-heron",
            ["config.json", "model.safetensors", "preprocessor_config.json"],
        ),
        (
            "docling-project/docling-models",
            TABLEFORMER,
            racine / "docling-project--docling-models",
            [
                "model_artifacts/tableformer/accurate/tableformer_accurate.safetensors",
                "model_artifacts/tableformer/accurate/tm_config.json",
            ],
        ),
    ]
    base = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/"
    assert reseau["url"] == [
        (
            f"{base}PP-OCRv6/det/PP-OCRv6_det_small.onnx",
            racine / "RapidOcr/PP-OCRv6_det_small.onnx",
        ),
        (
            f"{base}PP-OCRv6/rec/PP-OCRv6_rec_small.onnx",
            racine / "RapidOcr/PP-OCRv6_rec_small.onnx",
        ),
        (
            f"{base}PP-OCRv4/cls/ch_ppocr_mobile_v2.0_cls_mobile.onnx",
            racine / "RapidOcr/ch_ppocr_mobile_v2.0_cls_mobile.onnx",
        ),
    ]
    assert "Lecteur docling : 8 fichier(s) absent(s) ou d'empreinte différente" in res.output
    for rel, sha in fichiers_attendus(SPEC).items():
        assert f"  - {rel} : attendu {sha}, obtenu " in res.output
        assert not (racine / rel).exists()
    assert res.output.count("(fichier supprimé)") == 8
    assert chemin_lecteurs().read_bytes() == avant  # jamais réécrit


def test_installer_fichier_absent_apres_telechargement_code_1(
    bench_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _version_docling(monkeypatch, "2.140.0")
    monkeypatch.setattr(inst, "snapshot_hf", lambda *_a: None)
    monkeypatch.setattr(inst, "telecharger_url", lambda *_a: None)
    res = CliRunner().invoke(app, ["installer", "--lecteur", "docling"])
    assert res.exit_code == 1
    rel = "RapidOcr/PP-OCRv6_rec_small.onnx"
    assert f"  - {rel} : attendu {fichiers_attendus(SPEC)[rel]}, absent" in res.output


def test_installer_extra_absent_code_4_sans_telechargement(
    bench_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _version_docling(monkeypatch, None)
    monkeypatch.setattr(inst, "telecharger_lecteur", lambda *_a: pytest.fail("téléchargé"))
    res = CliRunner().invoke(app, ["installer", "--lecteur", "docling"])
    assert res.exit_code == 4
    assert "`uv sync --extra docling`" in res.output


def test_installer_dossier_dans_un_depot_non_ignore_refuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reseau: dict[str, list[Any]]
) -> None:
    import subprocess

    depot = tmp_path / "depot"
    subprocess.run(["git", "init", "-q", str(depot)], check=True)  # noqa: S603, S607
    home = depot / "etat"
    monkeypatch.setenv("LIBRARIAN_BENCH_HOME", str(home))
    res = CliRunner().invoke(app, ["installer", "--lecteur", "docling"])
    assert res.exit_code == 2, res.output
    assert "sans y être ignoré" in res.output and "modèles du lecteur docling" in res.output
    assert reseau == {"hf": [], "url": []} and not home.exists()


def _sha(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def test_fichier_deja_conforme_pas_retelecharge(
    tmp_path: Path, reseau: dict[str, list[Any]]
) -> None:
    """Seuls les fichiers absents ou faux sont redemandés ; ensuite tout est conforme."""
    heron = SPEC.modeles[0].model_copy(
        update={
            "fichiers": {
                "docling-project--docling-layout-heron/config.json": _sha(b"faux config.json"),
                "docling-project--docling-layout-heron/model.safetensors": _sha(
                    b"faux model.safetensors"
                ),
            }
        }
    )
    ocr = SPEC.modeles[2].model_copy(
        update={
            "urls": {"RapidOcr/rec.onnx": "https://exemple/rec.onnx"},
            "fichiers": {"RapidOcr/rec.onnx": _sha(b"faux rec.onnx")},
        }
    )
    spec = SPEC.model_copy(update={"modeles": (heron, ocr)})
    _ecrire(tmp_path / "docling-project--docling-layout-heron/config.json", b"faux config.json")
    inst.telecharger_lecteur(spec, tmp_path)
    assert [motifs for *_d, motifs in reseau["hf"]] == [["model.safetensors"]]
    assert reseau["url"] == [("https://exemple/rec.onnx", tmp_path / "RapidOcr/rec.onnx")]
    assert ecarts(spec, tmp_path) == []

    inst.telecharger_lecteur(spec, tmp_path)  # tout est conforme : aucun appel
    assert len(reseau["hf"]) == 1 and len(reseau["url"]) == 1
    assert ecarts(spec, tmp_path / "ailleurs") == [
        Ecart(rel, sha, None) for rel, sha in sorted(fichiers_attendus(spec).items())
    ]
