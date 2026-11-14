"""Jeu d'évaluation d'un Scénario, dérivé du Jeu complet (story 10.2).

`corpora/doc-projet/questions.yaml` est le Jeu du Scénario `maj-lot`. Celui de `maj-petite` en
est dérivé : on garde les Questions sans `scenario_target` et celles dont l'`operation` existe
dans le Scénario. Ids, rang, `split` et statut sont conservés (pas de nouveau tirage) ; si le Jeu
source est gelé, l'empreinte est recalculée par la fonction du Gel sur le Jeu dérivé. Sans cette
dérivation, une Exécution `maj-petite` compterait en Fraîcheur des Questions sur des Documents
qu'elle n'ajoute pas. Les Questions `state: after` gardées sont ré-ancrées sur le Corpus après
le Scénario quand leur Ancrage ne résout pas tel quel et que seul le titre de niveau 1 du Document
diffère (renommage) : un seul passage candidat, sinon échec ; chaque réécriture est journalisée sur
stdout. Déterministe : mêmes entrées, même fichier.

    uv run python scripts/jeu_du_scenario.py corpora/doc-projet/questions.yaml \
        corpora/doc-projet/scenario/maj-petite.yaml corpora/doc-projet/questions-maj-petite.yaml
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from librarian_bench.core.errors import ConfigError, LibrarianBenchError
from librarian_bench.core.types import AnchorRef, ParsedCorpus, Question
from librarian_bench.corpus.declare import declare
from librarian_bench.corpus.ingest import ingest
from librarian_bench.corpus.scenario import corpus_apres
from librarian_bench.evalset import io
from librarian_bench.evalset.freeze import Freeze, empreinte


def operations_du_scenario(scenario: Path) -> frozenset[str]:
    """Identifiants des opérations du Scénario."""
    brut = yaml.safe_load(scenario.read_text(encoding="utf-8"))
    return frozenset(op["id"] for op in brut["operations"])


def _reancrer(q: Question, apres: ParsedCorpus, journal: list[str]) -> Question:
    """Ré-ancre `q` sur le Corpus après le Scénario si un Ancrage ne résout pas tel quel.

    Seul le niveau 1 du chemin de titres peut différer (Document renommé) : un seul passage
    du même Document qui s'accorde sur les autres niveaux est accepté, sinon `ConfigError`.
    """
    ancrages: list[AnchorRef] = []
    for a in q.reference_anchors:
        if a.page is not None or not a.headings or apres.resolve(a.doc, a.page, a.headings):
            ancrages.append(a)
            continue
        voulu = tuple(" ".join(h.split()) for h in a.headings)
        candidats = [
            ancre.heading_path
            for doc in apres.documents
            if doc.source_path == a.doc
            for ancre in doc.anchors.values()
            if ancre.page is None
            and len(ancre.heading_path) == len(voulu)
            and ancre.heading_path[1:] == voulu[1:]
        ]
        if len(candidats) != 1:
            etat = "introuvable" if not candidats else f"ambigu ({len(candidats)} passages)"
            raise ConfigError(
                q.id, f"Ancrage {etat} après le Scénario, même au niveau 1 près : {a.doc} {voulu}"
            )
        journal.append(f"{q.id} : {list(a.headings)} -> {list(candidats[0])}")
        ancrages.append(a.model_copy(update={"headings": tuple(candidats[0])}))
    return q.model_copy(update={"reference_anchors": tuple(ancrages)})


def deriver(
    source: io.QuestionsFile,
    operations: frozenset[str],
    apres: ParsedCorpus | None = None,
    journal: list[str] | None = None,
) -> io.QuestionsFile:
    """Jeu de `source` restreint aux Questions sans cible de Scénario ou dont l'opération existe.

    Avec `apres` (Corpus après le Scénario), les Questions `state: after` gardées sont ré-ancrées
    si besoin ; chaque réécriture est ajoutée à `journal`.
    """
    trace = journal if journal is not None else []
    gardees = tuple(
        q
        for q in source.questions
        if q.scenario_target is None or q.scenario_target.get("operation") in operations
    )
    if apres is not None:
        gardees = tuple(
            _reancrer(q, apres, trace)
            if q.scenario_target is not None and q.scenario_target.get("state") == "after"
            else q
            for q in gardees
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
    parser.add_argument("--corpus", type=Path, help="corpus.yaml (défaut : à côté des Questions)")
    args = parser.parse_args(argv)
    try:
        source = io.load(args.questions)
        declare_corpus = declare(args.corpus or args.questions.parent / "corpus.yaml")
        apres = corpus_apres(ingest(declare_corpus), args.scenario, lang=declare_corpus.spec.lang)
        journal: list[str] = []
        derive = deriver(source, operations_du_scenario(args.scenario), apres, journal)
        for ligne in journal:
            print(f"Ré-ancrée {ligne}")
    except (LibrarianBenchError, OSError, KeyError, yaml.YAMLError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 2
    io.save(args.sortie, derive)
    print(f"{len(derive.questions)} Questions sur {len(source.questions)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
