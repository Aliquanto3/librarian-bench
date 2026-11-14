# Run autonome du lot v0.4.0 (epic 10) : coût de maintenance d'un index

Fichier d'état de l'orchestrateur, à relire en premier après chaque `/clear`, puis `sprint-status.yaml` et l'epic 10 de `planning-artifacts/epics.md`. Lu par `/agent-cost-kit:avancement-run`. Run précédent (lot v0.3.0) : `archive/run-autonome-v0.3.0.md`. Origine : plan `veille-agents-code/synthese/plan-memoire-agents-2026-11-14.md`, étape 5.

Hypothèse à trancher (venue d'un collègue, **jamais nommé**) : la navigation d'index (`pageindex`) coûte bien moins à maintenir qu'un LLM Wiki (`llm_wiki`), à qualité égale ; références `bm25_only` et `agentic`.

## Périmètre

| Périmètre | Epics | Note |
| --- | --- | --- |
| Dans le run | Epics 10 à 10 | Stories 10.1 à 10.6 ; 10.6 mixte (recette d'Anaël avant push et release) |
| Hors run | Epics 9 à 9 | 9.12 (humaine) : double annotation, préparée seulement |

Au plus 2 stories en développement à la fois, chacune dans son worktree (`../_worktrees/lb-<id>`, branche `story/<id>`).
Plafond : 2 agents actifs à la fois dans ce run (un second run tourne sur le même PC, dans `pilotage-projets`).

## Règles

- Types : `dev` (dev-story → second-avis → reviewer → intégration), `mixte` (code par l'agent, puis « attente humaine »), `humaine` (jamais confiée à un agent). ★ = story pivot, dev-story sur Opus.
- Chaîne par story : `agent-cost-kit:dev-story` (Sonnet ; Opus pour 10.1 et 10.2) → `agent-cost-kit:second-avis` → `agent-cost-kit:reviewer` (Opus, rebasé sur `main` avant de juger, avec la liste du second avis). Appels bloquants, jamais en arrière-plan.
- **Specs** : 10.1 (licence, publication du corpus) et 10.6 (publication) sont à risque : l'orchestrateur écrit la spec (`10-<n>-<slug>.md`, à côté de ce fichier) et un sous-agent Opus indépendant, en lecture seule, la relit avant le code. 10.2 à 10.5 : spec courte écrite par l'orchestrateur d'après l'epic (choix de méthode notés), sans relecture séparée. Questions de protocole, de méthode ou de publication : `decisions-a-confirmer.md`, validées par Anaël avant l'intégration de la story concernée (`attente humaine`), le run avance sur le reste.
- **Pas de CI sur ce dépôt** : intégration sur `main` en local par l'orchestrateur, une story à la fois : rebase, suite complète `uv run pytest -q --tb=short`, `uv run ruff check .`, `uv run pyright`, contrôle rapide. La suite complète ne tourne jamais pendant une Exécution réelle (GPU, Ollama), et inversement.
- **Push de `main`, tag `v0.4.0` et release : seulement après la recette d'Anaël** (10.6). Avant, tout reste local. Aucune diffusion hors GitHub.
- Topic GitHub `status-bench` au démarrage du run (remplace `status-test`).
- **API** : plafond du lot 15 USD, 5 USD par Exécution (`budget.per_run`) ; dépense tenue ci-dessous après chaque appel réel. Rôles de maintenance sur `claude-haiku-5-5`, Juge `claude-opus-5-5`, Generator local `qwen3.5:4b` au profil `gpu`, variante `nemotron-3-nano:4b` (règle de Famille, voir `decisions-a-confirmer.md` ; choix d'après la campagne `full-20261018` de slm-quality-bench).
- **Ollama et GPU** : autorisés (Anaël, 2026-11-14) ; `ollama ps` vide avant chaque Exécution réelle, une seule Exécution réelle à la fois.
- Toute story qui écrit un test `real_*` l'exécute au moins une fois avant `done`, ou le marque en attente dans le sprint status.
- Fichiers d'état (ce fichier, sprint status, décisions) : commités sur `main` par l'orchestrateur, jamais dans une branche de story ; `.gitattributes` : `_bmad-output/implementation-artifacts/run-autonome.md merge=union`.
- `git worktree prune` avant chaque lancement ; worktrees supprimés en fin de run seulement (`scripts/menage_run.py` du kit en simulation, puis `--appliquer`).
- Heure du journal prise par `date`. `uv run python` sous Windows.

## Sessions autorisées à modifier le périmètre

- (aucune)

## Contrats partagés en cours

- Corpus : `corpora/doc-projet/` (`corpus_id: doc-projet`), Scénarios `maj-petite` et `maj-lot` (10.1) ; Questions `corpora/doc-projet/questions.yaml` (10.2).
- Rapport : section `## Maintenance` de `report.md` et `maintenance.csv` (une ligne par Configuration) (10.3), lus par 10.4 à 10.6.
- Expériences : `experiments/maintenance-mini.yaml`, `maintenance-mini-nemotron.yaml`, `maintenance-mini-local.yaml`, `maintenance-doc-projet-petite.yaml`, `maintenance-doc-projet-lot.yaml`, `maintenance-doc-projet-lot-nemotron.yaml`. Modèle ajouté au catalogue : `nemotron-3-nano:4b` (10.4).

## Dépense API du lot

| Étape | Dépense |
| --- | --- |
| Total | 0,00 $ / 15 $ |

## Brief

- **Tâche du run** : étape 5 du plan mémoire du 2026-11-14 : mesurer et publier le coût de maintenance par Document changé de `pageindex`, `llm_wiki`, `bm25_only` et `agentic`, et la qualité après mise à jour, sur le Mini-corpus et sur un corpus de documentation de projet (`doc-projet`, la doc de LibrarianBench tirée de son historique git).
- **Intention courante** : démarrage ; commiter la planification sur `main`, poser le topic, lancer V0.
- **Plan des vagues restantes** : V0 à V3 ci-dessous, puis recette.
- **Artefacts utiles** : `corpus/scenario.py` (2.6), phase `after_update` du runner (4.7), `report/couts.py` (`POSTES_CONFIGURATION`), `report/fraicheur.py`, `architectures/pageindex.py` et `llm_wiki.py` (`update`), `experiments/mini-cpu.yaml` (modèle d'Expérience), `corpus/declare.py` (liste blanche SPDX).
- **Pièges rencontrés** : (aucun pour l'instant)

## Sprint 1 — Epic 10 (v0.4.0)

| Vague | Stories en parallèle | Après | Fichiers ou écrans touchés |
| --- | --- | --- | --- |
| V0 | 10.1 · 10.3 | — | 10.1 `scripts/corpus_depuis_git.py`, `corpora/doc-projet/` ; 10.3 `src/librarian_bench/report/section_maintenance.py`, `report/generer.py` |
| V1 | 10.2 · 10.4 | 10.2 ← 10.1 ; 10.4 ← 10.3 | 10.2 `corpora/doc-projet/questions.yaml`, `docs/criteres-validation-questions.md` ; 10.4 `experiments/maintenance-mini*.yaml` (Exécution réelle) |
| V2 | 10.5 | 10.5 ← 10.1, 10.2, 10.3, 10.4 | `experiments/maintenance-doc-projet-*.yaml` (Exécutions réelles) |
| V3 | 10.6 (mixte) | 10.6 ← 10.5 | `docs/resultats-maintenance.md`, `README.md`, `CHANGELOG.md`, `pyproject.toml` |

Fin : notifier Anaël avec `recette-v0.4.0.md` ; push de `main`, tag annoté `v0.4.0` et release avec notes après son accord.

## Journal

Une ligne par étape : `- AAAA-MM-JJ HH:MM · story · étape · résultat · commit`. Étapes : `dev` (« lancé », puis « fini »), `second-avis`, `review`, `fusion` (intégration sur `main`), `blocked`, `attente humaine`, `décision`, `report`, `clôture`, `ménage`.

- 2026-11-14 18:47 · lot · décision · cadrage du lot v0.4.0 (epic 10) ; autorisations d'Anaël du 2026-11-14 (plafond 15 $, Haiku et Opus, GPU, validation des Questions par un agent, release après recette) · —
- 2026-11-14 18:58 · lot · décision · Generator `qwen3.5:4b`, variante `nemotron-3-nano:4b` (Anaël) ; `granite4.2:8b` écarté : dominé sur la campagne full-20261018 de slm-quality-bench, hors usage et hors catalogue · —
