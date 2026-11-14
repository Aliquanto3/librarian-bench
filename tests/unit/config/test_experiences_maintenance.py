"""Expériences de maintenance du Mini-corpus (story 10.4) : validation statique, sans réseau."""

from pathlib import Path

import pytest
import yaml

from librarian_bench.config.validate import validate_file
from librarian_bench.core.errors import ValidationFailed
from librarian_bench.corpus.declare import declare
from librarian_bench.corpus.ingest import ingest
from librarian_bench.corpus.scenario import charger
from librarian_bench.runner.execute import load_questions
from librarian_bench.runner.rundir import resolve_parsers

EXPERIENCES = Path(__file__).resolve().parents[3] / "experiments"
NOMS = ["maintenance-mini", "maintenance-mini-nemotron", "maintenance-mini-local"]
GENERATOR = {
    "maintenance-mini": "qwen3.5:4b",
    "maintenance-mini-nemotron": "nemotron-3-nano:4b",
    "maintenance-mini-local": "qwen3.5:4b",
}


@pytest.mark.parametrize("nom", NOMS)
def test_experience_maintenance_valide(nom: str, bench_home: Path) -> None:
    res = validate_file(EXPERIENCES / f"{nom}.yaml", bench_home)
    r = res.resolved
    assert r.experiment_id == nom
    assert r.profile == "gpu"
    assert r.scenario is not None
    assert [c.id for c in r.configurations] == ["pageindex", "llm-wiki", "bm25", "agentic"]
    assert tuple(r.judges.pool or ()) == ("claude-opus-5-5",)
    assert {p for c in r.configurations for p in c.answer_producers} == {GENERATOR[nom]}
    assert (r.budget.per_run["anthropic"].amount, r.budget.per_run["anthropic"].currency) == (
        5,
        "USD",
    )
    assert res.panels


def test_variante_locale_sans_appel_api_hors_juge(bench_home: Path) -> None:
    res = validate_file(EXPERIENCES / "maintenance-mini-local.yaml", bench_home)
    modeles = {m for c in res.resolved.configurations for m in c.models}
    assert "claude-haiku-5-5" not in modeles


def test_agent_model_haiku_refuse(tmp_path: Path, bench_home: Path) -> None:
    brut = yaml.safe_load((EXPERIENCES / "maintenance-mini.yaml").read_text(encoding="utf-8"))
    for chemin in ("corpus", "questions", "scenario"):
        brut[chemin] = (EXPERIENCES / brut[chemin]).resolve().as_posix()
    brut["judges"]["excluded_from"] = (
        (EXPERIENCES / brut["judges"]["excluded_from"]).resolve().as_posix()
    )
    agentic = next(c for c in brut["configurations"] if c["id"] == "agentic")
    agentic["params"]["agent_model"] = "claude-haiku-5-5"
    cible = tmp_path / "haiku.yaml"
    cible.write_text(yaml.safe_dump(brut), encoding="utf-8")
    with pytest.raises(ValidationFailed, match="aucun Juge unique admissible"):
        validate_file(cible, bench_home)


# -- Expériences du doc-projet (story 10.5) -----------------------------------------------------

DOC_PROJET = {
    "maintenance-doc-projet-petite": ("questions-maj-petite.yaml", "maj-petite.yaml", "qwen3.5:4b"),
    "maintenance-doc-projet-lot": ("questions.yaml", "maj-lot.yaml", "qwen3.5:4b"),
    "maintenance-doc-projet-lot-nemotron": ("questions.yaml", "maj-lot.yaml", "nemotron-3-nano:4b"),
}
# Questions du split test (dont celles à `scenario_target`), comptées sur les Jeux gelés.
QUESTIONS_TEST = {
    "maintenance-doc-projet-petite": (18, 5),
    "maintenance-doc-projet-lot": (34, 21),
    "maintenance-doc-projet-lot-nemotron": (34, 21),
}


@pytest.mark.parametrize("nom", list(DOC_PROJET))
def test_experience_doc_projet_valide(nom: str, bench_home: Path) -> None:
    questions, scenario, generator = DOC_PROJET[nom]
    r = validate_file(EXPERIENCES / f"{nom}.yaml", bench_home).resolved
    assert r.experiment_id == nom
    assert r.split == "test"
    assert Path(r.questions) == (EXPERIENCES.parent / "corpora/doc-projet" / questions).resolve()
    assert (
        Path(r.scenario or "")
        == (EXPERIENCES.parent / "corpora/doc-projet/scenario" / scenario).resolve()
    )
    assert [c.id for c in r.configurations] == ["pageindex", "llm-wiki", "bm25", "agentic"]
    assert {p for c in r.configurations for p in c.answer_producers} == {generator}
    assert tuple(r.judges.pool or ()) == ("claude-opus-5-5",)
    params = {c.id: c.params for c in r.configurations}
    assert (
        params["llm-wiki"]["compile_max_tokens"] == 32768
    )  # doc-projet : gros Documents (run 20261114-212415-a203f7)
    assert params["pageindex"]["summary_max_tokens"] == 1024
    assert params["agentic"]["max_cost_per_question"]["currency"] == "EUR"


@pytest.mark.parametrize("nom", list(DOC_PROJET))
def test_jeu_gele_et_scenario_coherents(nom: str, bench_home: Path) -> None:
    r = validate_file(EXPERIENCES / f"{nom}.yaml", bench_home).resolved
    corpus = declare(Path(r.corpus))
    r = resolve_parsers(r, corpus)
    gele = load_questions(r)  # lève si le Jeu n'est pas Gelé ou a été modifié
    assert (len(gele.questions), sum(1 for q in gele.questions if q.scenario_target)) == (
        QUESTIONS_TEST[nom]
    )
    parse = ingest(corpus, r.configurations[0].parser.name, bench_home=bench_home)
    operations = {o.id for o in charger(Path(r.scenario or ""), parse).scenario.operations}
    for q in gele.questions:
        if q.scenario_target:
            assert q.scenario_target["operation"] in operations, q.id


def test_petite_et_lot_partagent_les_parametres_d_index(bench_home: Path) -> None:
    """Même Corpus de base et mêmes params, donc mêmes clés d'index : la phase `base` du lot est
    servie par les caches de la petite. `index_key` exige une Architecture instanciée (hors de
    cette validation statique) : on compare ses entrées. Seul le Generator distingue nemotron."""
    exp = {n: validate_file(EXPERIENCES / f"{n}.yaml", bench_home).resolved for n in DOC_PROJET}
    petite = exp["maintenance-doc-projet-petite"]
    lot = exp["maintenance-doc-projet-lot"]
    assert petite.corpus == lot.corpus and petite.seed == lot.seed
    assert petite.profile == lot.profile
    assert [c.params for c in petite.configurations] == [c.params for c in lot.configurations]
    nemotron = exp["maintenance-doc-projet-lot-nemotron"]
    assert [c.params for c in nemotron.configurations] != [c.params for c in lot.configurations]
