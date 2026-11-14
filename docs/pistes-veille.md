# Pistes issues de la veille

Dépôts et articles dont s'inspirer, relevés par la veille sur les agents de code. Ce sont des idées à cadrer, pas des décisions : rien n'a été testé ici. Analyse d'origine : dépôt `veille-agents-code`, `synthese/complement-2026-11-14.md`.

## Vague du 2026-11-14

| Source | Idée à reprendre | Réserve |
|---|---|---|
| [VectifyAI/PageIndex](https://github.com/VectifyAI/PageIndex) (MIT) | Une architecture de plus à mettre au banc : « arbre + raisonnement ». Un arbre de sommaire par document, qu'un modèle parcourt pour trouver les passages, sans embeddings ni base vectorielle. Mesure à ajouter pour la comparer aux autres : le nombre d'appels au modèle et le coût par question, puisque cette approche déplace le coût de l'index vers la requête. | Les chiffres publiés (98,7 % sur FinanceBench, environ 0,001 $ par page indexée) sont ceux de l'auteur. Le dépôt traite les PDF textuels ; OCR et images sont dans l'offre hébergée. |
| [XERJ Query-1](https://xerj.org/blog/xerj-query-ai-model) (article du 2026-11-05, corrigé le 06) | Compter l'abstention à part : une réponse UNKNOWN ou CONFLICT n'est ni juste ni fausse. Rapporter trois taux (juste, faux, refus) plutôt qu'une exactitude seule ; un système qui refuse beaucoup peut afficher très peu d'erreurs. | Évaluation non rejouable (données et correcteur non publiés), questions tirées du jeu de développement, modèle non ouvert. À citer pour l'idée, pas pour les résultats. |

Regardés et laissés de côté : NVIDIA/auto-ontology (couche sémantique sur base de données, clé NVIDIA NIM), ParusDB/parusdb (plateforme de données complète).
