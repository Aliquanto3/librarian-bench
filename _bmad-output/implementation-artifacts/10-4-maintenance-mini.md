# Story 10.4 : Expérience de maintenance réelle sur le Mini-corpus

Statut : ready-for-dev après intégration de 10.3. Non à risque (Exécutions réelles). Epic 10 (FR-59). Spec courte de l'orchestrateur.

## Déroulé

1. **dev-story (Sonnet)** : Catalogue, trois Expériences, test de validation statique. Aucun appel réel.
2. **Exécutions réelles (orchestrateur)**, après intégration sur `main`, une à la fois, `ollama ps` vide avant chacune, jamais pendant la suite complète : `maintenance-mini`, puis `maintenance-mini-nemotron`, puis `maintenance-mini-local`. Compte rendu `verifications-reelles-2026-11-14-v0.4.0.md` écrit par l'orchestrateur.

## Choix de méthode (notés ; à reporter dans `decisions-a-confirmer.md`)

1. **Règle de Famille (FR-37) et `agentic`** : `agent_model` est un `answer_producer` (`architectures/agentic.py`) ; il ne peut donc pas être Haiku (Famille claude du Juge Opus). `agent_model: qwen3.5:4b`, comme le Generator. L'index d'`agentic` (BM25) n'appelle aucun modèle : sa maintenance coûte la réindexation complète (`incremental_update: false`), sans appel d'API.
2. **AD-14 et `llm_wiki`** : `compile_model: claude-haiku-5-5` ; `fidelity_model` doit être d'une autre Famille : `granite4.2:3b` (local, au Catalogue, installé ; ni claude, ni qwen, ni nemotron).
3. **`pageindex`** : `summary_model` et `select_model` sur `claude-haiku-5-5` (`select_model` n'est pas un `answer_producer`, AD-14).
4. **Generator** : `qwen3.5:4b` pour toutes les Configurations (profil `gpu`) ; variante `nemotron-3-nano:4b`.
5. **Variante locale** : `summary_model`, `compile_model` : `qwen3.5:4b` ; `select_model` et `fidelity_model` : `granite4.2:3b` (précédent 8.7) ; aucun appel d'API hors du Juge.

## Fichiers

- `src/librarian_bench/defaults/models.yaml` : `nemotron-3-nano:4b` (provider `ollama`, Famille `nemotron`, local, `context_window` et `max_output_tokens` lus par `ollama show nemotron-3-nano:4b`, valeur prudente si la fiche donne plus que 32768 ; `think` selon la règle de la story 8.4, à vérifier dans la fiche). Si 10.2 l'a déjà ajoutée, la reprendre.
- `experiments/maintenance-mini.yaml` : `profile: gpu`, `corpus` et `questions` du Mini-corpus, `split: dev`, `scenario: ../corpora/minicorpus/scenario/scenario.yaml`, `conditions: [standard]`, Juge unique `claude-opus-5-5` (`panel_size: 1`, `excluded_from: ../corpora/minicorpus/calibration/opus.json`, comme `mini-cpu.yaml`), `budget.per_run: {anthropic: {amount: "5.00", currency: USD}}`, Configurations `pageindex`, `llm-wiki`, `bm25`, `agentic` (ids courts), chaque modèle nommé (le profil `gpu` met Haiku en tête de `generator_models`). En-tête de commentaires : but, choix 1 à 4, prérequis (`uv sync --extra local`, `librarian-bench installer --profil gpu`, `ollama pull nemotron-3-nano:4b`).
- `experiments/maintenance-mini-nemotron.yaml` : identique sauf Generator (et `agent_model` d'`agentic`, qui produit les Réponses) sur `nemotron-3-nano:4b`, `experiment_id` propre. Les clés de cache d'index ne doivent pas dépendre du Generator : le vérifier dans `runner/index_cache.py` et le dire au rapport (sinon le signaler, sans changer le cache).
- `experiments/maintenance-mini-local.yaml` : choix 5.
- `tests/unit/config/test_experiences_maintenance.py` (ou dossier de tests des Expériences livrées existant) : les trois Expériences passent la validation statique (`librarian-bench valider` ou sa fonction), règle de Famille comprise ; un test montre qu'`agent_model: claude-haiku-5-5` serait refusé. Réaligner la suite de conformité si elle énumère les Expériences livrées (`tests/conformance/`).
- `contracts.md` : Expériences livrées, Catalogue.

## Exécutions réelles (orchestrateur)

`uv run librarian-bench run experiments/maintenance-mini.yaml` (voir `--help`), puis Rapport. Critère : `completed` ou `completed_with_errors` avec moins de 10 % de Réponses en erreur, sous 5 USD, section Maintenance présente. Pour la variante nemotron : `wl.index_cache_hit=true` sur la phase d'indexation, seuls Generator et Juge rejoués. Compte rendu : dépense, durée, erreurs, tableau de la section Maintenance, comparaison des deux Generators par Configuration, énergie et durée du Poste `update` de la variante locale.
