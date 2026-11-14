LibrarianBench v0.4.0 : coût de maintenance d'un index documentaire.

## Mesure publiée

Hypothèse testée : « la navigation d'index (`pageindex`) coûte bien moins à maintenir qu'un LLM Wiki (`llm_wiki`), à qualité égale ». Verdict, selon la règle fixée avant les Exécutions : **non tranchée**.

- Coût hors cache par Document changé : `pageindex` à 0,60 fois celui de `llm_wiki` (Scénario `maj-petite`) et à 0,79 fois (Scénario `maj-lot`), soit de 21 à 40 % de moins, pas « bien moins » (la règle demandait au plus la moitié).
- Écart de Qualité apparié après mise à jour : +0,06 [−0,22 ; +0,33] (n = 18) et −0,12 [−0,29 ; +0,06] (n = 34) : ni non-infériorité à 10 points, ni infériorité.
- Constat annexe : la recherche lexicale `bm25`, sans coût de maintenance, a le meilleur point estimé de Qualité après mise à jour sur les deux Scénarios (écarts non significatifs).

Protocole, tableaux, limites et commandes pour rejouer : `docs/resultats-maintenance.md` ; copies versionnées des chiffres : `docs/resultats-maintenance/`.

## Contenu

- Corpus `doc-projet` : documentation de LibrarianBench à `v0.2.0` (25 Documents, Apache-2.0), tirée de l'historique git, avec deux Scénarios de mise à jour réels (`maj-petite`, `maj-lot`).
- Jeu d'évaluation du `doc-projet` : Questions générées, filtrées closed-book, validées selon des critères publiés (`docs/criteres-validation-questions.md`), gelées.
- Section Maintenance du Rapport et `maintenance.csv`, avec le coût hors Cache de réponses du Poste `update`.
- `scripts/ecart_apparie.py` : écart de Qualité apparié entre deux Configurations (bootstrap à 95 %).
- Expériences de maintenance du Mini-corpus et du `doc-projet`.

## Correctifs

- Plafonds de sortie de `pageindex` et `llm_wiki` relevés : ils tronquaient résumés et compilations sans erreur.
- Borne de coût par question d'`agentic` exprimée en EUR, la devise des modèles locaux.

## Limites principales

Juge calibré sur le Mini-corpus seulement ; Questions validées par un agent ; un seul PC ; petit corpus et peu de Questions (IC larges) ; un seul Generator sur le `doc-projet`. Liste complète dans la page.

Détail des changements : `CHANGELOG.md`.
