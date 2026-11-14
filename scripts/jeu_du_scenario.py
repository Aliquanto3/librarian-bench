"""Jeu d'évaluation d'un Scénario, dérivé du Jeu complet (story 10.2).

`corpora/doc-projet/questions.yaml` est le Jeu du Scénario `maj-lot`. Celui de `maj-petite` en
est dérivé : on garde les Questions sans `scenario_target` et celles dont l'`operation` existe
dans le Scénario. Ids, rang, `split` et statut sont conservés (pas de nouveau tirage) ; si le Jeu
source est gelé, l'empreinte est recalculée par la fonction du Gel sur le Jeu dérivé. Sans cette
dérivation, une Exécution `maj-petite` compterait en Fraîcheur des Questions sur des Documents
qu'elle n'ajoute pas. Déterministe : mêmes entrées, même fichier.

    uv run python scripts/jeu_du_scenario.py corpora/doc-projet/questions.yaml \
        corpora/doc-projet/scenario/maj-petite.yaml corpora/doc-projet/questions-maj-petite.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from librarian_bench.core.errors import LibrarianBenchError
from librarian_bench.evalset import io
from librarian_bench.evalset.freeze import Freeze, empreinte


def operations_du_scenario(scenario: Path) -> frozenset[str]:
    """Identifiants des opérations du Scénario."""
    brut = yaml.safe_load(scenario.read_text(encoding="utf-8"))
    return frozenset(op["id"] for op in brut["operations"])


def deriver(source: io.QuestionsFile, operations: frozenset[str]) -> io.QuestionsFile:
    """Jeu de `source` restreint aux Questions sans cible de Scénario ou dont l'opération existe."""
    gardees = tuple(
        q
        for q in source.questions
        if q.scenario_target is None or q.scenario_target.get("operation") in operations
    )
    derive = source.model_copy(update={"questions": gardees, "target_count": len(gardees)})
    if source.freeze is None:
        return derive
    sans_gel = derive.model_copy(update={"freeze": None})
    gel: Freeze = source.freeze.model_copy(update={"sha256": empreinte(sans_gel)})
    return derive.model_copy(update={"freeze": gel})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("questions", type=Path, help="questions.yaml complet (Jeu de maj-lot)")
    parser.add_argument("scenario", type=Path, help="Scénario dont on veut le Jeu")
    parser.add_argument("sortie", type=Path, help="questions.yaml dérivé (écrasé)")
    args = parser.parse_args(argv)
    try:
        derive = deriver(io.load(args.questions), operations_du_scenario(args.scenario))
    except (LibrarianBenchError, OSError, KeyError, yaml.YAMLError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 2
    io.save(args.sortie, derive)
    print(f"{len(derive.questions)} Questions sur {len(io.load(args.questions).questions)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
