# Décisions à confirmer (lot v0.4.0)

Questions de protocole, de méthode ou de publication. Anaël valide chaque ligne avant l'intégration de la story concernée. Statuts : `proposée`, `validée`, `refusée`.

| Story | Question | Réponse proposée | Statut |
| --- | --- | --- | --- |
| 10.4, 10.5 | La règle de Famille (FR-37) interdit un Generator de la Famille du Juge Opus : le Generator ne peut pas être Haiku. | Generator local `qwen3.5:4b` au profil `gpu`, le même pour toutes les Configurations, et `nemotron-3-nano:4b` en variante ; rôles de maintenance (index, sélection, wiki) sur Haiku 5.5, qui portent le coût mesuré. | validée (Anaël, 2026-11-14) |
| 10.5, 10.6 | Le Juge Opus est calibré sur le Mini-corpus seulement. | Le réutiliser sur le `doc-projet` sans nouvelle calibration, et l'écrire dans les limites de la page publiée. | proposée |
| 10.1 | Le `doc-projet` reprend la documentation du dépôt, qui cite son auteur. | Publiable : le dépôt est déjà public ; chemins locaux et adresses électroniques retirés par le script. | proposée |
| 10.4, 10.5 | `agent_model` d'`agentic` produit les Réponses (`answer_producer`) : la règle de Famille l'interdit sur Haiku. | `agent_model: qwen3.5:4b` (comme le Generator) ; la maintenance d'`agentic` est une réindexation BM25 sans appel de modèle. | proposée |
| 10.4, 10.5 | AD-14 : le Juge de fidélité de `llm_wiki` doit être d'une autre Famille que `compile_model` (Haiku). | `fidelity_model: granite4.2:3b` (local, ni claude, ni qwen, ni nemotron). | proposée |
| 10.2, 10.5 | Un seul Jeu pour deux Scénarios : l'Exécution `maj-petite` compterait en Fraîcheur des Questions sur des Documents qu'elle n'ajoute pas. | `questions.yaml` = Jeu de `maj-lot` ; `questions-maj-petite.yaml` dérivé par script (mêmes ids, split et Gel), ids d'opération stables par Document (`modify-cadrage`). | proposée |
| 10.2 | La génération aléatoire ne tombe pas sur les 3 lignes changées par `d800ca1`. | 5 Questions de `maj-petite` écrites par l'agent de dev (`origin: claude-code-dev-agent`, précédent du Mini-corpus), soumises au closed-book et à la validation comme les autres. | proposée |
