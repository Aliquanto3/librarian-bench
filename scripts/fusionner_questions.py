"""Fusionne des Questions candidates dans un `questions.yaml` (story 10.2).

`librarian-bench questions generer` ne sait pas ajouter à un fichier depuis un autre Corpus :
les candidates de mise à jour sont générées sur un Corpus temporaire (hors dépôt), puis versées ici.
Les Questions ajoutées gardent leur ordre, reçoivent les identifiants qui suivent le plus haut de
la base (continus ; un id n'est jamais réutilisé tant qu'aucune Question n'est retirée du fichier,
d'où les écartées gardées en `rejected`) et, si elles n'en ont pas, un `scenario_target`
(`state: after`) déduit du premier Ancrage qui désigne la cible d'une opération du Scénario.

    uv run python scripts/fusionner_questions.py corpora/doc-projet/questions.yaml \
        <ajout.yaml> --scenario corpora/doc-projet/scenario/maj-lot.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from librarian_bench.core.errors import LibrarianBenchError
from librarian_bench.core.types import Question
from librarian_bench.evalset import io


def operations_par_cible(scenario: Path) -> dict[str, str]:
    """`target` -> `id` de l'opération du Scénario qui le touche (dernière opération gagnante)."""
    brut = yaml.safe_load(scenario.read_text(encoding="utf-8"))
    return {op["target"]: op["id"] for op in brut["operations"] if op["op"] != "delete"}


def cible_scenario(q: Question, operations: dict[str, str]) -> dict[str, str] | None:
    """`scenario_target` de `q` : celui qu'elle porte, sinon celui du premier Ancrage couvert."""
    if q.scenario_target is not None:
        return q.scenario_target
    for ancrage in q.reference_anchors:
        if ancrage.doc in operations:
            return {"operation": operations[ancrage.doc], "state": "after"}
    return None


def fusionner(
    base: io.QuestionsFile, ajout: io.QuestionsFile, operations: dict[str, str]
) -> io.QuestionsFile:
    """`base` suivie de `ajout` renumérotée ; `target_count` devient le total."""
    suivant = 1 + max((int(q.id.removeprefix("q-")) for q in base.questions), default=0)
    ajoutees: list[Question] = []
    for i, q in enumerate(ajout.questions):
        ajoutees.append(
            q.model_copy(
                update={
                    "id": f"q-{suivant + i:03d}",
                    "scenario_target": cible_scenario(q, operations),
                }
            )
        )
    total = (*base.questions, *ajoutees)
    return base.model_copy(update={"questions": total, "target_count": len(total)})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("base", type=Path, help="questions.yaml à compléter (réécrit)")
    parser.add_argument("ajout", type=Path, help="questions.yaml des candidates à verser")
    parser.add_argument("--scenario", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        fusion = fusionner(
            io.load(args.base), io.load(args.ajout), operations_par_cible(args.scenario)
        )
    except (LibrarianBenchError, OSError, KeyError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 2
    io.save(args.base, fusion)
    print(f"{len(fusion.questions)} Questions dans {args.base}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
