# Story 10.5 : Mesure réelle sur le `doc-projet`

Statut : ready-for-dev après intégration de 10.2 et des Exécutions de 10.4. Non à risque (Exécutions réelles). Epic 10 (FR-59). Spec courte de l'orchestrateur. Story mécanique côté code (trois Expériences calquées sur 10.4) : revue Sonnet admise.

## Déroulé

1. **dev-story (Sonnet)** : trois Expériences et leur validation statique (ajout au test de 10.4). Aucun appel réel.
2. **Exécutions réelles (orchestrateur)**, une à la fois, `ollama stop` puis `ollama ps` vide avant chacune, jamais pendant la suite complète, même `LIBRARIAN_BENCH_HOME` que 10.4 : `maintenance-doc-projet-petite`, puis `maintenance-doc-projet-lot` (sa phase `base` doit venir des caches de la première), puis, s'il reste au moins 4 USD au plafond du lot, `maintenance-doc-projet-lot-nemotron`. Reprise (story 4.8) si une Exécution s'arrête au plafond ou en erreur.
3. **Compte rendu** : suite de `verifications-reelles-2026-11-14-v0.4.0.md`, par l'orchestrateur.

## Expériences

Mêmes Configurations, paramètres et modèles que `experiments/maintenance-mini.yaml` (10.4 intégrée, choix 1 à 4 de sa spec ; ids `pageindex`, `llm-wiki`, `bm25`, `agentic`), avec :
- `corpus: ../corpora/doc-projet/corpus.yaml`, `split: test`, `conditions: [standard]`, Juge unique `claude-opus-5-5` avec `excluded_from: ../corpora/minicorpus/calibration/opus.json` (décision 10.5 de `decisions-a-confirmer.md` : calibration du Mini-corpus réutilisée, limite publiée), `budget.per_run` 5 USD, même `seed` que 10.4 ;
- `maintenance-doc-projet-petite.yaml` : `questions: ../corpora/doc-projet/questions-maj-petite.yaml`, `scenario: ../corpora/doc-projet/scenario/maj-petite.yaml` ;
- `maintenance-doc-projet-lot.yaml` : `questions: ../corpora/doc-projet/questions.yaml`, `scenario: ../corpora/doc-projet/scenario/maj-lot.yaml` ;
- `maintenance-doc-projet-lot-nemotron.yaml` : comme `lot`, Generator et `agent_model` sur `nemotron-3-nano:4b`.
- En-tête de commentaires : but, renvoi aux choix de 10.4, ordre de lancement, écart connu (la variante nemotron reconstruit ses index, la clé d'index incluant le Generator ; ses appels de maintenance sont servis par le Cache de réponses).

Vérifier, sans appel réel, que la phase `base` de `lot` peut être servie par les caches de `petite` : même Corpus de base, mêmes paramètres d'index (clé d'index identique entre les deux fichiers), mêmes prompts pour les Questions communes. Le dire au rapport ; si un paramètre fait diverger la clé, l'aligner.

Plafonds de sortie (leçon de 10.4, run `20261114-201549-5ade82`) : reprendre `compile_max_tokens` et `summary_max_tokens` de `maintenance-mini.yaml`, et dimensionner `compile_max_tokens` sur le plus long Document du `doc-projet` (la sortie de compilation suit la taille de l'entrée, environ 0,35 token de sortie par token d'entrée sur le Mini-corpus) dans la limite du Catalogue de Haiku. Toute Exécution réelle est suivie d'un contrôle des `output_tokens` égaux à leur `max_tokens` dans `traces.jsonl`.

Fenêtre : `qwen3.5:4b` et `nemotron-3-nano:4b` à 32768 tokens au Catalogue ; vérifier que les paramètres par défaut (`k`, `max_nodes_read`, taille des pages de `llm_wiki`, contexte d'`agentic`) tiennent dans la fenêtre avec les Documents du `doc-projet` (le plus long, `contracts.md`, environ 15 000 tokens), ou dire ce qui serait coupé.

## Fichiers

Les trois Expériences ; extension de `tests/unit/config/test_experiences_maintenance.py` (validation statique des trois, Jeux gelés chargés, Scénario cohérent avec le Jeu) ; `contracts.md` (Expériences livrées).

## Critères de fin (après les Exécutions)

Chaque Exécution `completed` ou `completed_with_errors` (moins de 10 % d'erreurs), sous 5 USD ; lot sous 15 USD au total ; `wl.index_cache_hit=true` en phase `base` de `lot` ; le compte rendu donne, pour `pageindex` et `llm_wiki`, le coût par Document changé de chaque Scénario, l'écart de Qualité après mise à jour avec son IC, la comparaison avec `bm25` et `agentic`, et, pour la variante, si le verdict change avec le Generator.
