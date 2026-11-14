"""Écart de Qualité apparié entre deux Configurations d'une Exécution (story 10.6, verdict FR-60).

Écart a − b sur les Questions communes notées : Condition standard, Questions non contaminées,
Réponses `ok`, Qualité au sens du Rapport (`report.scores.qualite`), les mêmes vecteurs que la
section Maintenance. Bootstrap apparié (`stats.bootstrap.paired_bootstrap`) au niveau de confiance
et avec autant de rééchantillonnages que l'Expérience (`stats.confidence`, `stats.resamples`),
graine `graine_derivee(seed de l'Expérience, a, b, scenario_id)`. Sortie JSON déterministe
(clés triées), sur stdout ou dans `--sortie`.

    uv run python scripts/ecart_apparie.py .librarian-bench/runs/<run_id> \
        --a pageindex --b llm-wiki [--phase after_update] [--tier N] [--sortie ecart.json]

Code de sortie 2 : Exécution illisible, Configuration absente, Palier ambigu ou aucune Question
commune notée.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from librarian_bench.core.errors import LibrarianBenchError
from librarian_bench.report.lecture import Execution, charger
from librarian_bench.report.section_maintenance import qualite_par_question
from librarian_bench.stats.bootstrap import graine_derivee, paired_bootstrap

CONDITION = "standard"


class EcartImpossible(Exception):
    """Écart non calculable (message pour l'utilisateur)."""


def scenario_id(ex: Execution) -> str:
    """`scenario_id` du Scénario déclaré par l'Expérience résolue."""
    if not ex.experience.scenario:
        raise EcartImpossible("l'Expérience ne déclare aucun Scénario")
    try:
        brut = yaml.safe_load(Path(ex.experience.scenario).read_text(encoding="utf-8"))
        return str(brut["scenario_id"])
    except (OSError, yaml.YAMLError, KeyError, TypeError) as exc:
        raise EcartImpossible(f"Scénario illisible : {exc}") from exc


def _palier(ex: Execution, configs: tuple[str, str], phase: str, tier: int | None) -> int | None:
    paliers = {
        a.tier
        for a in ex.reponses.values()
        if a.config_id in configs and a.condition == CONDITION and a.phase == phase
    }
    if tier is not None:
        if tier not in paliers:
            raise EcartImpossible(f"aucune Réponse au Palier {tier}")
        return tier
    if len(paliers) > 1:
        ordre = sorted("all" if p is None else str(p) for p in paliers)
        raise EcartImpossible(f"plusieurs Paliers ({', '.join(ordre)}) : préciser --tier")
    return next(iter(paliers), None)


def calculer_ecart(
    run_dir: Path, a: str, b: str, *, phase: str = "after_update", tier: int | None = None
) -> dict[str, Any]:
    """Écart apparié a − b ; `EcartImpossible` si rien n'est comparable."""
    ex = charger(run_dir)
    connues = {c.id for c in ex.experience.configurations}
    for config in (a, b):
        if config not in connues:
            raise EcartImpossible(f"Configuration inconnue : {config}")
    sid = scenario_id(ex)
    palier = _palier(ex, (a, b), phase, tier)
    va = qualite_par_question(ex, a, palier, phase)
    vb = qualite_par_question(ex, b, palier, phase)
    communes = sorted(set(va) & set(vb))
    graine = graine_derivee(ex.experience.seed, a, b, sid)
    d = paired_bootstrap(
        [float(va[q]) for q in communes],
        [float(vb[q]) for q in communes],
        seed=graine,
        n_resamples=ex.experience.stats.resamples,
        confidence=ex.experience.stats.confidence,
    )
    if d is None:
        raise EcartImpossible(f"aucune Question commune notée entre {a} et {b} ({phase})")
    return {
        "run_id": str(ex.manifeste.get("run_id", run_dir.name)),
        "experiment_id": ex.experience.experiment_id,
        "scenario_id": sid,
        "a": a,
        "b": b,
        "condition": CONDITION,
        "phase": phase,
        "tier": "all" if palier is None else palier,
        "n_common": d.n_common,
        "quality_a": sum(va[q] for q in communes) / len(communes),
        "quality_b": sum(vb[q] for q in communes) / len(communes),
        "diff": d.diff,
        "ci_low": d.low,
        "ci_high": d.high,
        "p_value": d.p_value,
        "confidence": ex.experience.stats.confidence,
        "n_resamples": ex.experience.stats.resamples,
        "seed": graine,
        "questions": communes,
    }


def en_json(resultat: dict[str, Any]) -> str:
    return json.dumps(resultat, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument("run_dir", type=Path, help="dossier de l'Exécution")
    p.add_argument("--a", required=True, help="Configuration a (écart a − b)")
    p.add_argument("--b", required=True, help="Configuration b")
    p.add_argument("--phase", default="after_update", choices=["base", "after_update"])
    p.add_argument("--tier", type=int, default=None, help="Palier, si l'Exécution en a plusieurs")
    p.add_argument("--sortie", type=Path, default=None, help="fichier JSON (défaut : stdout)")
    args = p.parse_args(argv)
    try:
        resultat = calculer_ecart(args.run_dir, args.a, args.b, phase=args.phase, tier=args.tier)
    except (EcartImpossible, LibrarianBenchError, ValueError) as exc:
        print(f"erreur : {exc}", file=sys.stderr)
        return 2
    texte = en_json(resultat)
    if args.sortie is None:
        sys.stdout.write(texte)
    else:
        args.sortie.parent.mkdir(parents=True, exist_ok=True)
        args.sortie.write_text(texte, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
