# LibrarianBench

Banc de comparaison des architectures de recherche documentaire IA (RAG naïf, hybride, GraphRAG, LLM Wiki, recherche agentique…) sur la qualité, le coût, la latence, l'énergie et la conformité.

Le cadrage du projet est dans [docs/cadrage.md](docs/cadrage.md).

## Démarrage

```sh
uv sync
uv run pytest -q
```

## Coût de maintenance d'un index (v0.4.0)

Hypothèse testée : la navigation d'index (`pageindex`) coûte bien moins à maintenir qu'un LLM Wiki (`llm_wiki`), à qualité égale. Verdict, selon une règle fixée avant les mesures : **non tranchée**.
Sur la documentation du projet (25 Documents, deux Scénarios de mise à jour réels), `pageindex` coûte de 21 à 40 % de moins par Document changé hors cache du banc (57 à 90 % de moins en coût réellement dépensé, abaissé par ce cache), pas « bien moins » ; l'égalité de qualité n'est ni démontrée ni réfutée (intervalles de confiance trop larges, 18 et 34 Questions). Une recherche lexicale BM25, sans coût de maintenance, a le meilleur score estimé, sans écart significatif.
Protocole, chiffres et limites : [docs/resultats-maintenance.md](docs/resultats-maintenance.md).

## Licence

Apache-2.0, voir [LICENSE](LICENSE).
