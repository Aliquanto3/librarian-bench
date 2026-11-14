"""Expériences de maintenance du Mini-corpus (story 10.4) : validation statique, sans réseau."""

from pathlib import Path

import pytest
import yaml

from librarian_bench.config.validate import validate_file
from librarian_bench.core.errors import ValidationFailed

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
