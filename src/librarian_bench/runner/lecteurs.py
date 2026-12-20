"""Préflight des lecteurs à modèle (story 11.1) : extra et modèle de chaque Parser déclaré dans
`defaults/lecteurs.yaml`, vérifiés après la validation et avant tout parsing (code 4).

Vit dans `runner` : la couche `llm`, où est le préflight des modèles, ne voit pas les Parsers.
"""

from pathlib import Path

from librarian_bench.config.experiment import ResolvedExperiment
from librarian_bench.config.lecteurs import charger_lecteurs, manques


def parsers_nommes(experience: ResolvedExperiment) -> list[str]:
    """Parsers nommés par les Configurations (composants d'un nom composite compris), triés ;
    `auto` n'en nomme aucun."""
    noms = {
        n
        for c in experience.configurations
        if c.parser.name != "auto"
        for n in c.parser.name.split("+")
    }
    return sorted(noms)


def verifier_lecteurs(experience: ResolvedExperiment, bench_home: Path) -> list[str]:
    """Dépendances manquantes des lecteurs de l'Expérience, avec la commande à lancer."""
    lecteurs = charger_lecteurs()
    return [
        m for nom in parsers_nommes(experience) if nom in lecteurs for m in manques(nom, bench_home)
    ]
