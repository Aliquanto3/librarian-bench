"""Lecteur `ocria_nano` (story 11.1, temps 1) : contrat des lecteurs PDF avec un faux moteur
LiteParse, `version`, préflight de `run`, `registre`, `installer --lecteur`.

Aucun appel à LiteParse ni au réseau : le moteur est remplacé par un faux (`creer_moteur`) et le
téléchargement par un double (`telecharger_lecteur`) qui écrit des fichiers.
"""

import hashlib
import importlib.metadata
import subprocess
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml
from fpdf import FPDF
from typer.testing import CliRunner

from librarian_bench import registry
from librarian_bench.cli import app
from librarian_bench.components.parsers import ocria_nano
from librarian_bench.components.parsers.ocria_nano import OcriaNanoParser
from librarian_bench.config.lecteurs import (
    Ecart,
    FichierRuntime,
    chemin_lecteurs,
    dossier_modeles,
    dossier_paquet,
    ecarts,
    fichiers_attendus,
    lecteur,
)
from librarian_bench.config.validate import validate_file
from librarian_bench.core.errors import ConfigError, LibrarianBenchError, ValidationFailed
from librarian_bench.core.ids import sha16_bytes
from librarian_bench.core.types import DocMeta
from librarian_bench.corpus.ingest import versions_parsers
from librarian_bench.runner import installer as inst
from librarian_bench.runner.index_cache import index_key

RACINE = Path(__file__).resolve().parents[3]
MINI = RACINE / "corpora" / "minicorpus"
SPEC = lecteur("ocria_nano")
LICENCE = "OCRia-nano Model License (OpenRAIL-M modifiée)"


def _pdf(pages: int) -> bytes:
    pdf = FPDF()
    for _ in range(pages):
        pdf.add_page()
    return bytes(pdf.output())


class _Faux:
    """Faux moteur LiteParse : rend des textes fixés, journalise ses appels."""

    def __init__(self, textes: Sequence[str]) -> None:
        self.textes = list(textes)
        self.appels: list[tuple[bytes, int]] = []

    def lire_pages(self, raw: bytes, nb_pages: int) -> list[str]:
        self.appels.append((raw, nb_pages))
        return self.textes


@pytest.fixture
def faux(bench_home: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Faux moteur (« A », « », « C ») et dossier du paquet présent dans `bench_home`."""
    dossier_paquet(SPEC, bench_home).mkdir(parents=True)
    etat: dict[str, Any] = {"moteur": _Faux(["A", "", "C"]), "dossiers": []}

    def creer(dossier: Path) -> _Faux:
        etat["dossiers"].append(dossier)
        return etat["moteur"]

    monkeypatch.setattr(ocria_nano, "creer_moteur", creer)
    return etat


# -- contrat des lecteurs PDF -------------------------------------------------------------------


def test_trois_pages_deux_blocks_trois_ancrages(faux: dict[str, Any], bench_home: Path) -> None:
    raw = _pdf(3)
    doc = OcriaNanoParser(OcriaNanoParser.Params(), None).parse("docs/s.pdf", raw, "fr", DocMeta())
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
    assert faux["dossiers"] == [bench_home / "modeles" / "liteparse"]


def test_texte_passe_par_normaliser(faux: dict[str, Any]) -> None:
    faux["moteur"].textes = ["  régle\x02ment ﬁn\u00a0\r\nsuite  ", " \n ", "C"]
    doc = OcriaNanoParser().parse("s.pdf", _pdf(3), "fr", DocMeta())
    assert [b.text for b in doc.blocks] == ["réglement fin\nsuite", "C"]
    assert len(doc.anchors) == 3


def test_moteur_cree_une_fois_par_parser(faux: dict[str, Any]) -> None:
    parser = OcriaNanoParser()
    parser.parse("a.pdf", _pdf(3), "fr", DocMeta())
    parser.parse("b.pdf", _pdf(3), "fr", DocMeta())
    assert len(faux["dossiers"]) == 1 and len(faux["moteur"].appels) == 2


def test_pdf_illisible_value_error_sans_appel_au_moteur(faux: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="PDF illisible"):
        OcriaNanoParser().parse("x.pdf", _pdf(1)[:40], "fr", DocMeta())
    with pytest.raises(ValueError, match="PDF illisible"):
        OcriaNanoParser().parse("x.pdf", b"pas un pdf", "fr", DocMeta())
    assert faux["moteur"].appels == []


def test_moteur_qui_rend_un_autre_nombre_de_pages_value_error(faux: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="2 page\\(s\\) lue\\(s\\) sur 3"):
        faux["moteur"].textes = ["A", "B"]
        OcriaNanoParser().parse("x.pdf", _pdf(3), "fr", DocMeta())


def test_modele_absent_au_parsing_donne_la_commande(
    bench_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ocria_nano, "creer_moteur", lambda _d: pytest.fail("moteur créé"))
    with pytest.raises(LibrarianBenchError, match="librarian-bench installer --lecteur ocria_nano"):
        OcriaNanoParser().parse("x.pdf", _pdf(1), "fr", DocMeta())


def test_moteur_reel_refuse_un_modele_partiel_avant_liteparse(tmp_path: Path) -> None:
    """Un paquet incomplet n'atteint pas LiteParse (qui en ferait des `ValueError` par page,
    donc des Documents « illisibles » ignorés par `ingest`) : erreur avec la commande."""
    paquet = dossier_paquet(SPEC, tmp_path / "home")
    paquet.mkdir(parents=True)
    (paquet / "det.onnx").write_bytes(b"partiel")
    with pytest.raises(LibrarianBenchError, match="installer --lecteur ocria_nano") as exc:
        ocria_nano.MoteurLiteParse(dossier_modeles(SPEC, tmp_path / "home"))
    assert not isinstance(exc.value, ValueError)


# -- enregistrement, version, licence ----------------------------------------------------------


def test_enregistre_format_pdf_params_vides_et_licence() -> None:
    registry.discover()
    assert registry.get("parser", "ocria_nano") is OcriaNanoParser
    assert OcriaNanoParser.formats == {"pdf"}
    assert OcriaNanoParser.Params.model_fields == {}
    assert OcriaNanoParser.licence_sortie == LICENCE == SPEC.licence_sortie
    assert getattr(registry.get("parser", "pdf_text"), "licence_sortie", None) is None


def test_version_porte_bibliotheque_modele_et_reglages() -> None:
    v = OcriaNanoParser.version
    assert v == "liteparse 2.26.0; ocria-nano 1.5.2; ocr force; 200dpi; cpu; texte"
    assert (SPEC.bibliotheque.nom, SPEC.bibliotheque.version) == ("liteparse", "2.26.0")
    assert SPEC.modele is not None
    assert (SPEC.modele.nom, SPEC.modele.revision) == ("ocria-nano", "1.5.2")
    assert versions_parsers("ocria_nano") == {"ocria_nano": v}
    assert registry.get("parser", "pdf_text").version == "1"  # inchangé (story 11.1)


def test_changer_la_version_change_la_cle_d_index(monkeypatch: pytest.MonkeyPatch) -> None:
    arch: Any = SimpleNamespace(
        name="bm25_only", index_key=lambda: {"k": 5}, ctx=SimpleNamespace(parser="ocria_nano")
    )
    avant = index_key("empreinte", arch)
    monkeypatch.setattr(OcriaNanoParser, "version", OcriaNanoParser.version.replace("200", "300"))
    assert index_key("empreinte", arch) != avant


def test_registre_liste_ocria_nano_et_sa_licence_sans_l_extra() -> None:
    res = CliRunner().invoke(app, ["registre", "--kind", "parser"])
    assert res.exit_code == 0, res.output
    blocs: dict[str, list[str]] = {}
    for ligne in res.output.splitlines():
        if ligne.startswith("parser / "):
            blocs[ligne.split(" : ")[0].removeprefix("parser / ")] = []
        else:
            list(blocs.values())[-1].append(ligne)
    assert f"    Licence des sorties : {LICENCE}" in blocs["ocria_nano"]
    assert blocs["ocria_nano"][-1] == "    Params : aucun"
    assert not any("Licence des sorties" in ligne for ligne in blocs["pdf_text"])
    infos = {c.name: c for c in registry.list_components("parser")}
    assert infos["ocria_nano"].licence_sortie == LICENCE
    assert infos["markdown"].licence_sortie is None


# -- contrôle des fichiers installés ------------------------------------------------------------


def _sha(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def test_ecarts_conforme_puis_faux_absent_et_manifeste(tmp_path: Path) -> None:
    assert SPEC.runtime is not None
    spec = SPEC.model_copy(
        update={
            "fichiers": {"m.onnx": _sha(b"poids"), "LICENSE": _sha(b"licence")},
            "runtime": SPEC.runtime.model_copy(
                update={
                    "fichiers": {
                        "essai-x": FichierRuntime(chemin="runtime/ort", sha256=_sha(b"ort"))
                    }
                }
            ),
        }
    )
    (tmp_path / "runtime").mkdir()
    (tmp_path / "m.onnx").write_bytes(b"poids")
    (tmp_path / "LICENSE").write_bytes(b"licence")
    (tmp_path / "runtime" / "ort").write_bytes(b"ort")
    manifeste = '{"package":"ocria-nano","version":"1.5.2","onnxruntime":"1.31.1"}'
    (tmp_path / "manifest.json").write_text(manifeste, encoding="utf-8")
    assert ecarts(spec, tmp_path, "essai-x") == []

    (tmp_path / "m.onnx").write_bytes(b"autres poids")
    (tmp_path / "LICENSE").unlink()
    (tmp_path / "manifest.json").write_text('{"package":"ocria-nano","version":"1.5.1"}', "utf-8")
    assert ecarts(spec, tmp_path, "essai-x") == [
        Ecart("LICENSE", _sha(b"licence"), None),
        Ecart("m.onnx", _sha(b"poids"), _sha(b"autres poids")),
        Ecart(
            "manifest.json",
            '{"onnxruntime": "1.31.1", "package": "ocria-nano", "version": "1.5.2"}',
            '{"package": "ocria-nano", "version": "1.5.1"}',
        ),
    ]


def test_plateforme_sans_onnx_runtime_refusee() -> None:
    with pytest.raises(ConfigError, match="plateforme windows-aarch64 non prise en charge"):
        fichiers_attendus(SPEC, "windows-aarch64")
    assert SPEC.runtime is not None
    assert set(SPEC.runtime.fichiers) == {
        "windows-x86_64",
        "linux-x86_64",
        "linux-aarch64",
        "macos-aarch64",
    }
    assert len(fichiers_attendus(SPEC, "linux-x86_64")) == 23  # 22 du modèle + ONNX Runtime


# -- validation et préflight de `run` -----------------------------------------------------------


def _experience(tmp_path: Path, parser: dict[str, Any]) -> Path:
    donnees = {
        "experiment_id": "ocr-preflight",
        "seed": 1,
        "profile": "test",
        "corpus": str(MINI / "corpus.yaml"),
        "questions": str(MINI / "questions.yaml"),
        "split": "test",
        "configurations": [{"id": "ocr", "architecture": "bm25_only", "parser": parser}],
    }
    chemin = tmp_path / "experience.yaml"
    chemin.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    return chemin


def _version_liteparse(monkeypatch: pytest.MonkeyPatch, version: str | None) -> None:
    """Métadonnées de paquets installés (frontière externe) : liteparse absent ou à `version`."""
    vraie = importlib.metadata.version

    def lue(nom: str) -> str:
        if nom != "liteparse":
            return vraie(nom)
        if version is None:
            raise importlib.metadata.PackageNotFoundError(nom)
        return version

    monkeypatch.setattr(importlib.metadata, "version", lue)


def test_params_donnes_a_ocria_nano_refuses_a_la_validation(
    tmp_path: Path, bench_home: Path
) -> None:
    exp = _experience(tmp_path, {"name": "ocria_nano", "params": {"dpi": 300}})
    with pytest.raises(ValidationFailed) as e:
        validate_file(exp)
    assert any("dpi" in err.path or "dpi" in err.message for err in e.value.errors)
    res = CliRunner().invoke(app, ["run", str(exp)])
    assert res.exit_code == 2, res.output
    assert "Expérience invalide" in res.output


def _sans_trace_de_parsing(bench_home: Path) -> None:
    assert not (bench_home / "parse_cache").exists()
    assert not (bench_home / "runs").exists()


@pytest.mark.parametrize("version", [None, "2.25.0"])
def test_preflight_extra_absent_code_4(
    tmp_path: Path, bench_home: Path, monkeypatch: pytest.MonkeyPatch, version: str | None
) -> None:
    _version_liteparse(monkeypatch, version)
    exp = _experience(tmp_path, {"name": "ocria_nano"})
    validate_file(exp)  # la validation passe sans l'extra
    res = CliRunner().invoke(app, ["run", str(exp)])
    assert res.exit_code == 4, res.output
    assert "Validation réussie." in res.output
    assert "Préflight échoué : 1 dépendance(s) manquante(s)." in res.output
    assert "lecteur ocria_nano : liteparse 2.26.0 absent" in res.output
    assert "`uv sync --extra liteparse`" in res.output
    _sans_trace_de_parsing(bench_home)


def test_preflight_modele_absent_code_4(
    tmp_path: Path, bench_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _version_liteparse(monkeypatch, "2.26.0")
    res = CliRunner().invoke(app, ["run", str(_experience(tmp_path, {"name": "ocria_nano"}))])
    assert res.exit_code == 4, res.output
    n = len(fichiers_attendus(SPEC)) + 1  # + manifest.json
    assert "modèle ocria-nano@1.5.2 absent ou d'empreinte différente" in res.output
    assert f"({n} fichier(s) : " in res.output
    assert "`librarian-bench installer --lecteur ocria_nano`" in res.output
    _sans_trace_de_parsing(bench_home)


def _paquet_faux(bench_home: Path) -> Path:
    """Paquet complet mais aux octets faux : mêmes noms que `lecteurs.yaml`, manifeste correct."""
    paquet = dossier_paquet(SPEC, bench_home)
    for rel in fichiers_attendus(SPEC):
        (paquet / rel).parent.mkdir(parents=True, exist_ok=True)
        (paquet / rel).write_bytes(b"faux " + rel.encode())
    (paquet / "manifest.json").write_text(
        '{"onnxruntime":"1.31.1","package":"ocria-nano","version":"1.5.2"}', encoding="utf-8"
    )
    return paquet


def test_preflight_modele_d_empreinte_differente_code_4(
    tmp_path: Path, bench_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _version_liteparse(monkeypatch, "2.26.0")
    _paquet_faux(bench_home)
    res = CliRunner().invoke(app, ["run", str(_experience(tmp_path, {"name": "ocria_nano"}))])
    assert res.exit_code == 4, res.output
    assert f"({len(fichiers_attendus(SPEC))} fichier(s) : LICENSE, det.meta.json" in res.output
    assert "`librarian-bench installer --lecteur ocria_nano`" in res.output
    assert not (bench_home / "runs").exists()


# -- `librarian-bench installer --lecteur` ------------------------------------------------------


@pytest.fixture
def telechargements(bench_home: Path, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, Path]]:
    """`lit models pull` remplacé : écrit un paquet aux octets faux, sans réseau."""
    _version_liteparse(monkeypatch, "2.26.0")
    journal: list[tuple[str, Path]] = []

    def pull(spec: Any, dossier: Path) -> None:
        journal.append((f"{spec.modele.nom}@{spec.modele.revision}", dossier))
        _paquet_faux(bench_home)

    monkeypatch.setattr(inst, "telecharger_lecteur", pull)
    return journal


def test_installer_ecart_d_empreinte_supprime_et_code_1(
    bench_home: Path, telechargements: list[tuple[str, Path]]
) -> None:
    avant = chemin_lecteurs().read_bytes()
    res = CliRunner().invoke(app, ["installer", "--lecteur", "ocria_nano"])
    assert res.exit_code == 1, res.output
    assert telechargements == [("ocria-nano@1.5.2", dossier_modeles(SPEC, bench_home))]
    paquet = dossier_paquet(SPEC, bench_home)
    attendus = fichiers_attendus(SPEC)
    for rel, sha in attendus.items():
        obtenu = hashlib.sha256(b"faux " + rel.encode()).hexdigest()
        assert f"  - {rel} : attendu {sha}, obtenu {obtenu} (fichier supprimé)" in res.output
        assert not (paquet / rel).exists()
    assert (paquet / "manifest.json").is_file()  # écrit par LiteParse, conforme : gardé
    assert f"{len(attendus)} fichier(s) absent(s) ou d'empreinte différente" in res.output
    assert chemin_lecteurs().read_bytes() == avant  # jamais réécrit


def test_installer_fichier_absent_apres_telechargement_code_1(
    bench_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _version_liteparse(monkeypatch, "2.26.0")
    monkeypatch.setattr(inst, "telecharger_lecteur", lambda _s, _d: None)
    res = CliRunner().invoke(app, ["installer", "--lecteur", "ocria_nano"])
    assert res.exit_code == 1
    assert f"  - det.onnx : attendu {SPEC.fichiers['det.onnx']}, absent" in res.output


def test_installer_extra_absent_code_4_sans_telechargement(
    bench_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _version_liteparse(monkeypatch, None)
    monkeypatch.setattr(inst, "telecharger_lecteur", lambda *_a: pytest.fail("téléchargé"))
    res = CliRunner().invoke(app, ["installer", "--lecteur", "ocria_nano"])
    assert res.exit_code == 4
    assert "`uv sync --extra liteparse`" in res.output


def test_installer_lecteur_inconnu_code_2(bench_home: Path) -> None:
    res = CliRunner().invoke(app, ["installer", "--lecteur", "tesseract"])
    assert res.exit_code == 2
    assert "lecteur inconnu « tesseract » ; lecteurs : docling, ocria_nano" in res.output


def test_installer_dossier_dans_un_depot_non_ignore_refuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, telechargements: list[tuple[str, Path]]
) -> None:
    depot = tmp_path / "depot"
    subprocess.run(["git", "init", "-q", str(depot)], check=True)  # noqa: S603, S607
    home = depot / "etat"
    monkeypatch.setenv("LIBRARIAN_BENCH_HOME", str(home))
    res = CliRunner().invoke(app, ["installer", "--lecteur", "ocria_nano"])
    assert res.exit_code == 2, res.output
    assert "sans y être ignoré" in res.output and "modèles du lecteur ocria_nano" in res.output
    assert telechargements == [] and not home.exists()

    (depot / ".gitignore").write_text("etat/\n", encoding="utf-8")  # ignoré : accepté
    res = CliRunner().invoke(app, ["installer", "--lecteur", "ocria_nano"])
    assert res.exit_code == 1 and len(telechargements) == 1  # téléchargé (octets faux ici)
