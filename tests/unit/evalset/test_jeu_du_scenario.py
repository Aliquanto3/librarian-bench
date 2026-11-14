"""Dérivation du Jeu d'un Scénario, fusion des candidates et Jeux livrés (story 10.2)."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml

from librarian_bench.corpus.declare import declare
from librarian_bench.corpus.ingest import ingest
from librarian_bench.corpus.scenario import corpus_apres
from librarian_bench.evalset import check, io
from librarian_bench.evalset.freeze import empreinte, geler

RACINE = Path(__file__).resolve().parents[3]
LIVRE = RACINE / "corpora" / "doc-projet"


def _module(nom: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(nom, RACINE / "scripts" / f"{nom}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[nom] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def jeu() -> ModuleType:
    return _module("jeu_du_scenario")


@pytest.fixture(scope="module")
def fusion() -> ModuleType:
    return _module("fusionner_questions")


def _q(i: int, operation: str | None = None, **kw: Any) -> dict[str, Any]:
    brut: dict[str, Any] = {
        "id": f"q-{i:03d}",
        "type": "factual",
        "text": f"Question numéro {i} ?",
        "lang": "fr",
        "reference_answer": "Orvane",
        "answer_form": "short",
        "reference_anchors": [{"doc": "a.md", "headings": ["Guide"]}],
        "status": "validated",
        "origin": {"kind": "model", "name": "m"},
        "scenario_target": {"operation": operation, "state": "after"} if operation else None,
    }
    brut.update(kw)
    return brut


def _ecrire(chemin: Path, questions: list[dict[str, Any]], **kw: Any) -> Path:
    brut = {"corpus_id": "c", "target_count": len(questions), "questions": questions, **kw}
    chemin.write_text(yaml.safe_dump(brut, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return chemin


def _scenario(chemin: Path, *ids: str) -> Path:
    ops = [{"id": i, "op": "add", "source": f"u/{i}.md", "target": f"{i}.md"} for i in ids]
    chemin.write_text(
        yaml.safe_dump({"scenario_id": "s", "corpus_id": "c", "operations": ops}), encoding="utf-8"
    )
    return chemin


def test_derivation_filtre_garde_ids_et_split(jeu: ModuleType, tmp_path: Path) -> None:
    questions = [
        _q(1, split="dev"),
        _q(2, "op-a", split="test"),
        _q(3, "op-b", split="test"),
        _q(4, split="test", status="rejected"),
        _q(5, "op-a", status="generated"),
    ]
    source = io.load(_ecrire(tmp_path / "q.yaml", questions))
    derive = jeu.deriver(source, jeu.operations_du_scenario(_scenario(tmp_path / "s.yaml", "op-a")))
    assert [q.id for q in derive.questions] == ["q-001", "q-002", "q-004", "q-005"]
    assert [q.split for q in derive.questions] == ["dev", "test", "test", None]
    assert [q.status for q in derive.questions] == [
        "validated",
        "validated",
        "rejected",
        "generated",
    ]
    assert derive.questions[1] == source.questions[1]
    assert derive.target_count == 4
    assert derive.freeze is None


def test_derivation_recalcule_empreinte_du_gel(jeu: ModuleType, tmp_path: Path) -> None:
    questions = [_q(1), _q(2), _q(3, "op-a"), _q(4, "op-b")]
    gele = geler(io.load(_ecrire(tmp_path / "q.yaml", questions)), seed=7)
    assert gele.freeze is not None
    derive = jeu.deriver(gele, frozenset({"op-a"}))
    assert [q.id for q in derive.questions] == ["q-001", "q-002", "q-003"]
    assert derive.freeze is not None
    assert derive.freeze.sha256 != gele.freeze.sha256
    assert derive.freeze.sha256 == empreinte(derive.model_copy(update={"freeze": None}))
    assert (derive.freeze.seed, derive.freeze.dev_ratio, derive.freeze.at) == (
        gele.freeze.seed,
        gele.freeze.dev_ratio,
        gele.freeze.at,
    )
    assert [q.split for q in derive.questions] == [q.split for q in gele.questions[:3]]


def test_main_est_deterministe_et_signale_erreur(
    jeu: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    corpus, scn = _corpus_renomme(tmp_path, "Ancien", "Nouveau")
    cible = _q(2, "op-a", reference_anchors=[{"doc": "a.md", "headings": ["Nouveau", "Plan"]}])
    src = _ecrire(tmp_path / "q.yaml", [_q(1), cible, _q(3, "op-b")], corpus_id="c")
    for sortie in ("1.yaml", "2.yaml"):
        assert jeu.main([str(src), str(scn), str(tmp_path / sortie), "--corpus", str(corpus)]) == 0
    assert capsys.readouterr().out.splitlines()[0] == "2 Questions sur 3"
    assert (tmp_path / "1.yaml").read_bytes() == (tmp_path / "2.yaml").read_bytes()
    absent = str(tmp_path / "absent.yaml")
    assert jeu.main([str(src), absent, str(tmp_path / "3.yaml"), "--corpus", str(corpus)]) == 2
    assert not (tmp_path / "3.yaml").exists()
    assert "Erreur" in capsys.readouterr().err


def test_fusion_renumerote_et_deduit_la_cible(fusion: ModuleType, tmp_path: Path) -> None:
    base = io.load(_ecrire(tmp_path / "b.yaml", [_q(1), _q(7)]))
    ajout = io.load(
        _ecrire(
            tmp_path / "a.yaml",
            [
                _q(1, reference_anchors=[{"doc": "x.md", "headings": ["T"]}]),
                _q(2, "op-explicite"),
                _q(3),
                _q(
                    4,
                    reference_anchors=[
                        {"doc": "y.md", "headings": ["T"]},
                        {"doc": "x.md", "headings": ["T"]},
                    ],
                ),
            ],
        )
    )
    res = fusion.fusionner(base, ajout, {"x.md": "add-x", "y.md": "modify-y"})
    assert [q.id for q in res.questions] == ["q-001", "q-007", "q-008", "q-009", "q-010", "q-011"]
    assert res.target_count == 6
    cibles = [q.scenario_target for q in res.questions]
    assert cibles[:2] == [None, None]
    assert cibles[2] == {"operation": "add-x", "state": "after"}
    assert cibles[3] == {"operation": "op-explicite", "state": "after"}
    assert cibles[4] is None
    assert cibles[5] == {"operation": "modify-y", "state": "after"}


def test_jeux_livres_passent_le_controle_de_leur_scenario(jeu: ModuleType) -> None:
    declare_corpus = declare(LIVRE / "corpus.yaml")
    parsed = ingest(declare_corpus)
    lot = io.load(LIVRE / "questions.yaml")
    petite = io.load(LIVRE / "questions-maj-petite.yaml")
    assert lot.target_count == len(lot.questions)
    for jeu_livre, nom in ((lot, "maj-lot"), (petite, "maj-petite")):
        scenario = LIVRE / "scenario" / f"{nom}.yaml"
        apres = corpus_apres(parsed, scenario, lang=declare_corpus.spec.lang)
        res = check.controler(jeu_livre, parsed, apres)
        assert not res.echec, nom
    # Le Jeu de maj-petite est exactement la dérivation du Jeu de maj-lot.
    scenario = LIVRE / "scenario" / "maj-petite.yaml"
    apres = corpus_apres(parsed, scenario, lang=declare_corpus.spec.lang)
    attendu = jeu.deriver(lot, jeu.operations_du_scenario(scenario), apres)
    assert petite == attendu
    assert all(
        q.scenario_target is None or q.scenario_target["operation"] == "modify-cadrage"
        for q in petite.questions
    )
    assert sum(q.scenario_target is not None for q in lot.questions) >= 15


def _corpus_renomme(dossier: Path, avant: str, apres: str) -> tuple[Path, Path]:
    """Corpus d'un Document `a.md` dont le titre de niveau 1 change par un Scénario `modify`."""
    (dossier / "docs").mkdir(parents=True)
    (dossier / "docs" / "a.md").write_text(f"# {avant}\n\n## Plan\n\nTexte.\n", encoding="utf-8")
    (dossier / "corpus.yaml").write_text(
        "corpus_id: c\npath: docs\nlang: fr\nlicense: Apache-2.0\npublishable: true\n"
        "volatility: medium\n",
        encoding="utf-8",
    )
    ecrire_maj(dossier, f"# {apres}\n\n## Plan\n\nTexte changé.\n")
    scenario = dossier / "maj.yaml"
    op = {"id": "op-a", "op": "modify", "source": "maj.md", "target": "a.md"}
    scenario.write_text(
        yaml.safe_dump({"scenario_id": "s", "corpus_id": "c", "operations": [op]}),
        encoding="utf-8",
    )
    return dossier / "corpus.yaml", scenario


def ecrire_maj(dossier: Path, texte: str) -> None:
    (dossier / "maj.md").write_text(texte, encoding="utf-8")


def _jeu_ancre(dossier: Path, headings: list[str]) -> Path:
    q = _q(1, "op-a", reference_anchors=[{"doc": "a.md", "headings": headings}])
    return _ecrire(dossier / "q.yaml", [q], corpus_id="c")


def _lancer(jeu: ModuleType, tmp_path: Path, source: Path, scenario: Path, corpus: Path) -> int:
    args = [str(source), str(scenario), str(tmp_path / "o.yaml"), "--corpus", str(corpus)]
    return jeu.main(args)


def test_reancrage_au_niveau_1(
    jeu: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    corpus, scenario = _corpus_renomme(tmp_path, "Ancien", "Nouveau")
    # Un Ancrage qui résout déjà n'est pas touché et rien n'est journalisé.
    source = _jeu_ancre(tmp_path, ["Nouveau", "Plan"])
    assert _lancer(jeu, tmp_path, source, scenario, corpus) == 0
    assert capsys.readouterr().out == "1 Questions sur 1\n"
    # L'autre est réécrit au niveau 1, puis journalisé.
    source = _jeu_ancre(tmp_path, ["Ancien", "Plan"])
    assert _lancer(jeu, tmp_path, source, scenario, corpus) == 0
    sortie = capsys.readouterr().out.splitlines()
    assert sortie[0] == "Ré-ancrée q-001 : ['Ancien', 'Plan'] -> ['Nouveau', 'Plan']"
    ancrage = io.load(tmp_path / "o.yaml").questions[0].reference_anchors[0]
    assert ancrage.headings == ("Nouveau", "Plan")


def test_reancrage_deterministe_et_empreinte(jeu: ModuleType, tmp_path: Path) -> None:
    corpus, scenario = _corpus_renomme(tmp_path, "Ancien", "Nouveau")
    gele = geler(io.load(_jeu_ancre(tmp_path, ["Ancien", "Plan"])))
    assert gele.freeze is not None
    io.save(tmp_path / "g.yaml", gele)
    for sortie in ("1.yaml", "2.yaml"):
        args = [str(tmp_path / "g.yaml"), str(scenario), str(tmp_path / sortie)]
        assert jeu.main([*args, "--corpus", str(corpus)]) == 0
    assert (tmp_path / "1.yaml").read_bytes() == (tmp_path / "2.yaml").read_bytes()
    derive = io.load(tmp_path / "1.yaml")
    assert derive.freeze is not None
    assert derive.freeze.sha256 == empreinte(derive.model_copy(update={"freeze": None}))
    assert derive.freeze.sha256 != gele.freeze.sha256


def test_reancrage_ambigu_echoue(
    jeu: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    corpus, scenario = _corpus_renomme(tmp_path, "Ancien", "Nouveau")
    ecrire_maj(tmp_path, "# Nouveau\n\n## Plan\n\nA.\n\n# Autre\n\n## Plan\n\nB.\n")
    source = _jeu_ancre(tmp_path, ["Ancien", "Plan"])
    assert _lancer(jeu, tmp_path, source, scenario, corpus) == 2
    assert "ambigu (2 passages)" in capsys.readouterr().err
    assert not (tmp_path / "o.yaml").exists()


def test_reancrage_introuvable_echoue(
    jeu: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    corpus, scenario = _corpus_renomme(tmp_path, "Ancien", "Nouveau")
    source = _jeu_ancre(tmp_path, ["Ancien", "Absent"])
    assert _lancer(jeu, tmp_path, source, scenario, corpus) == 2
    assert "introuvable après le Scénario" in capsys.readouterr().err
    assert not (tmp_path / "o.yaml").exists()
