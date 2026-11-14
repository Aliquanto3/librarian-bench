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
| 10.2 génération (Haiku, 4 appels) | 0,01 $ |
| 10.4 maintenance-mini 20261114-201549-5ade82 (Opus 0,75, Haiku 0,03) | 0,78 $ |
| 10.4 maintenance-mini 20261114-204050-a9f2f0 (Opus 0,97, Haiku 0,04) | 1,01 $ |
| 10.4 maintenance-mini-nemotron 20261114-205316-5e2e1f (Opus) | 1,41 $ |
| 10.4 maintenance-mini-local 20261114-210302-a1090f (Opus) | 0,49 $ |
| 10.5 maintenance-doc-projet-petite 20261114-212415-a203f7, écartée (Opus 1,81, Haiku 0,15) | 1,96 $ |
| 10.5 maintenance-doc-projet-petite 20261114-215408-0aa50d (Opus 1,72, Haiku 0,20) | 1,92 $ |
| 10.5 maintenance-doc-projet-lot 20261114-222113-f48045 (Opus 4,43, Haiku 0,20) | 4,63 $ |
| Total | 12,21 $ / 15 $ |

## Brief

- **Tâche du run** : étape 5 du plan mémoire du 2026-11-14 : mesurer et publier le coût de maintenance par Document changé de `pageindex`, `llm_wiki`, `bm25_only` et `agentic`, et la qualité après mise à jour, sur le Mini-corpus et sur un corpus de documentation de projet (`doc-projet`, la doc de LibrarianBench tirée de son historique git).
- **Intention courante** : run terminé (10.1 à 10.5 done, 10.6 en attente de la recette d'Anaël). Rien n'est poussé ni tagué. Dépense API 12,21 USD sur 15.
- **Plan des vagues restantes** : aucune ; après la recette : commandes de publication de `recette-v0.4.0.md` (étape 8).
- **Artefacts utiles** : `corpus/scenario.py` (2.6), phase `after_update` du runner (4.7), `report/couts.py` (`POSTES_CONFIGURATION`), `report/fraicheur.py`, `architectures/pageindex.py` et `llm_wiki.py` (`update`), `experiments/mini-cpu.yaml` (modèle d'Expérience), `corpus/declare.py` (liste blanche SPDX).
- **Pièges rencontrés** : `git ls-tree` sans `-z` cite les noms accentués (specs 9.x perdues) ; un motif `[A-Za-z]:/` mord dans `https://`. ; Ollama garde un modèle chargé quelques minutes après une commande (`ollama stop` avant une Exécution) ; extras `local` et `energy` à installer dans le dépôt principal (`uv sync --extra local --extra energy`) ; console Windows : `PYTHONUTF8=1`. ; les `*_max_tokens` par défaut tronquent sur des Documents réels (compilation 1024, résumés 128 coupés sans erreur) : vérifier les `output_tokens` égaux au plafond dans `traces.jsonl` après chaque Exécution.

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
- 2026-11-14 19:02 · lot · décision · planification commitée sur `main`, `.gitattributes` complété (`merge=union`), topic `status-bench` posé (remplace `status-test`) · de7dee4
- 2026-11-14 19:04 · 10.1 · décision · spec écrite (`10-1-corpus-doc-projet.md`) ; `maj-petite` = `v0.2.0` → `d800ca1` (seule modification de `docs/cadrage.md`) ; relecture Opus lancée · d377dbd
- 2026-11-14 19:05 · 10.3 · dev · lancé (Sonnet, `../_worktrees/lb-10.3`) · d377dbd
- 2026-11-14 19:05 · lot · décision · décisions 10.1 (publication) et 10.5 (Juge sur le `doc-projet`) encore proposées : Anaël notifié ; intégration locale sur `main` sans attendre (rien n'est poussé avant la recette), à confirmer à la recette, avant tout push · —
- 2026-11-14 19:07 · 10.1 · décision · relecture Opus de la spec : 3 high (URL abîmées par le motif lecteur, noms accentués perdus sans `ls-tree -z`, `docs/` vidable par `--sortie`), 3 medium ; tous corrigés dans la spec · 0dc3cd4
- 2026-11-14 19:07 · 10.1 · dev · lancé (Opus, `../_worktrees/lb-10.1`) · 0dc3cd4
- 2026-11-14 19:18 · 10.1 · dev · fini : 25 Documents, 91 482 tokens ; maj-lot 12 add + 21 modify, maj-petite 1 modify ; 3 chemins locaux remplacés ; ruff exclut désormais corpora/ · dede742
- 2026-11-14 19:18 · 10.1 · second-avis · lancé · dede742
- 2026-11-14 19:20 · 10.3 · dev · fini : section Maintenance, maintenance.csv, corpus_change.json ; durée = somme de wl.latency_s du Poste update · 784bdf2
- 2026-11-14 19:20 · 10.3 · second-avis · lancé · 784bdf2
- 2026-11-14 19:22 · 10.3 · second-avis · 2 medium (test octet pour octet tautologique, tokens des hits du Cache comptés), 3 low ; review Opus lancée · 784bdf2
- 2026-11-14 19:22 · 10.1 · second-avis · 0 high, 4 medium (chemins à espaces, URL, test \r vacueux, profiler non testé), 4 low ; review Opus lancée · dede742
- 2026-11-14 19:39 · 10.1 · review · passe 1 : 4 Important corrigés (chemins à espaces, URL protégées, test des octets, test du profiler), 3 écartés ; corpus inchangé ; prête · ae951b9
- 2026-11-14 19:39 · 10.3 · review · passe 1 : test octet pour octet sur fixture produite par main, règle tokens et durée écrite (hits comptés en appels et tokens, exclus de la durée), corpus_change.json illisible → ConfigError ; prête · c63f891
- 2026-11-14 19:51 · 10.1 · fusion · suite complète 1459 passés, ruff, pyright, contrôle rapide verts ; main en avance rapide · ae951b9
- 2026-11-14 19:51 · 10.3 · fusion · rebasée ; suite complète 1470 passés, ruff, pyright, contrôle rapide verts ; main en avance rapide · cba6d9d
- 2026-11-14 19:51 · lot · décision · contrat partagé : `nemotron-3-nano:4b` ajouté au Catalogue par l'orchestrateur (fenêtre 32768, sortie 2048, comme `qwen3.5:4b`), avant 10.2 et 10.4 qui l'utilisent · ad7b967
- 2026-11-14 19:52 · 10.2 · dev · lancé, temps 1 (Sonnet, appels réels Haiku plafonnés à 1 USD, closed-book local) · 5357635
- 2026-11-14 19:52 · 10.4 · dev · lancé, temps 1 (Sonnet, sans appel réel) · 5357635
- 2026-11-14 19:55 · 10.4 · dev · fini : 3 Expériences, validation statique sans réseau (pas de commande `valider`), clé d'index dépendante du Generator (écart proposé) · 5aa1c3e
- 2026-11-14 19:55 · 10.4 · second-avis · lancé · 5aa1c3e
- 2026-11-14 19:57 · 10.4 · second-avis · 0 high ; 1 medium (cache d'index de la variante nemotron, décision : clé inchangée), 2 low ; review Opus lancée · 5aa1c3e
- 2026-11-14 20:00 · 10.4 · review · passe 1 : Cache de réponses sert la maintenance de la variante nemotron (même LIBRARIAN_BENCH_HOME) ; estimation ~1 USD par Exécution ; prête · 6394692
- 2026-11-14 20:41 · 10.2 · dev · temps 1 fini : 85 candidates (40 base, 40 maj-lot, 5 maj-petite écrites), closed-book qwen 2 contaminées, nemotron 0 (2 non posées, HTTP 500) ; dépense 0,0127 USD · d4d409e
- 2026-11-14 20:41 · 10.2 · décision · titre de niveau 1 de cadrage.md différent selon le Scénario : ré-ancrage mécanique par jeu_du_scenario.py (chemin identique sauf niveau 1, unique, journalisé) ; Questions de base dont la réponse change avec maj-lot écartées (critère 5 bis) · —
- 2026-11-14 20:41 · 10.2 · validation · lancée (agent Opus, temps 2) · d4d409e
- 2026-11-14 20:41 · 10.4 · fusion · suite complète lancée · 6394692
- 2026-11-14 20:53 · 10.2 · validation · agent Opus : 42 validées (21 base, 16 maj-lot, 5 modify-cadrage), 43 écartées avec motif ; cibles atteintes, marge faible sur maj-lot · (non commité, worktree)
- 2026-11-14 20:53 · 10.2 · décision · 20 Questions validées étiquetées answer_form short avec une réponse longue : correctness y serait notée par exact_match (Qualité quasi nulle) et le closed-book les a filtrées par exact_match ; passées en free selon la règle du contrôle, closed-book relancé sur les validées · —
- 2026-11-14 20:53 · 10.4 · fusion · rebasée ; suite complète 1478 passés, ruff, pyright, contrôle rapide verts ; main en avance rapide · 6394692
- 2026-11-14 21:14 · 10.2 · décision · closed-book relancé (qwen : q-002, q-014 contaminées, écartées ; nemotron : 0, q-052 et q-071 non posées, Ollama token repeat limit) ; 40 validées ; Gel graine 42 (test 34 dont 21 liées au Scénario, dev 6) ; Jeu de maj-petite dérivé (24 validées, 6 ré-ancrages), déterministe ; closed-book 0 USD (Juge local) · 26e5cc7
- 2026-11-14 21:14 · 10.2 · second-avis · lancé · 26e5cc7
- 2026-11-14 21:14 · 10.4 · Exécution · maintenance-mini lancée (ollama ps vide) · 6394692
- 2026-11-14 21:15 · 10.4 · blocked · maintenance-mini arrêtée avant tout appel : extra energy absent (ecologits) ; uv sync --extra local --extra energy ; ollama ps n'était pas vide (qwen3.5:4b gardé par le closed-book) : contrôle strict et ollama stop avant chaque lancement · —
- 2026-11-14 21:15 · 10.4 · Exécution · maintenance-mini relancée · 6394692
- 2026-11-14 21:17 · 10.2 · second-avis · 0 high, 0 medium, 6 low (q-081 réponse non unique, ids de fusion, limites de validation.md) ; review Opus lancée · 26e5cc7
- 2026-11-14 21:23 · 10.2 · review · passe 1 : 5 low corrigés (q-081 reformulée, regel sans changement de partition, empreinte 55282cfe…, Jeu de maj-petite redérivé, critères complétés), 1 écarté ; prête ; intégration après l'Exécution en cours · 7c2fbe0
- 2026-11-14 21:26 · 10.4 · Exécution · maintenance-mini 20261114-201549-5ade82 : completed_with_errors en 9 min ; pageindex et bm25 ok, llm-wiki 100 % erreurs (compilation Haiku tronquée à compile_max_tokens 1024), agentic 100 % erreurs (borne max_cost_per_question en USD, coût local en EUR) ; dépense 0,78 USD (Opus 0,75, Haiku 0,03) · 6394692
- 2026-11-14 21:26 · 10.4 · décision · correctif de configuration (compile_max_tokens 4096, 2048 en local ; borne d'agentic en EUR) ; reprise impossible (paramètres changés) : nouvelle Exécution, appels déjà faits servis par le Cache de réponses ; second avis lancé, revue Opus omise (deux paramètres) · 2e9a95d
- 2026-11-14 21:26 · 10.2 · fusion · suite complète lancée · 8a75ee0
- 2026-11-14 21:29 · 10.4 · second-avis · correctif : résumés pageindex coupés à 128 tokens sans erreur (48 sur 94), marge de compilation faible, borne d'agentic inopérante (coût local nul) ; corrigé (summary_max_tokens 512, compile_max_tokens 8192 et 4096 en local) · e480976
- 2026-11-14 21:40 · 10.2 · fusion · rebasée ; suite complète 1487 passés, ruff, pyright, contrôle rapide verts ; main en avance rapide · e7c192a
- 2026-11-14 21:40 · 10.5 · dev · lancé (Sonnet, sans appel réel) · e7c192a
- 2026-11-14 21:46 · 10.5 · dev · fini : 3 Expériences, clés d'index petite = lot, compile ~5000 tokens pour contracts.md (sous 8192), au plus 688 Réponses à juger · 7224885
- 2026-11-14 21:46 · 10.5 · second-avis · lancé · 7224885
- 2026-11-14 21:48 · 10.5 · second-avis · 0 high ; 1 medium (context_texts tronqués à 8000 tokens pour pageindex, effet sur les Juges à vérifier), 3 low ; review Sonnet lancée · 7224885
- 2026-11-14 21:50 · 10.5 · review · passe 1 (Sonnet) : context_texts tronqués ne touchent que faithfulness, pas la Qualité (limite en en-tête) ; profil affirmé au test ; prête · cbe76d3
- 2026-11-14 21:53 · 10.4 · Exécution · maintenance-mini 20261114-204050-a9f2f0 : completed en 12 min, 144 Réponses ok, aucun plafond de sortie atteint ; dépense 1,01 USD (Opus 0,97, Haiku 0,04) · e480976
- 2026-11-14 21:53 · 10.4 · Exécution · maintenance-mini-nemotron lancée · e859005
- 2026-11-14 22:02 · 10.4 · Exécution · maintenance-mini-nemotron 20261114-205316-5e2e1f : completed en 9 min ; maintenance Haiku entièrement servie par le Cache (172 hits, 0 USD) ; agentic 4 Réponses en erreur sur 36 (nemotron tronqué à agent_max_tokens 512) ; dépense 1,41 USD (Opus) · e859005
- 2026-11-14 22:02 · 10.4 · Exécution · maintenance-mini-local lancée · e859005
- 2026-11-14 22:14 · 10.4 · Exécution · maintenance-mini-local 20261114-210302-a1090f : completed en 12 min, aucun appel d'API hors du Juge ; dépense 0,49 USD (Opus) · e859005
- 2026-11-14 22:14 · 10.4 · clôture · Exécutions réelles faites, compte rendu verifications-reelles-2026-11-14-v0.4.0.md ; 3,69 USD au total pour 10.4 · e859005
- 2026-11-14 22:14 · 10.5 · fusion · suite complète lancée · cbe76d3
- 2026-11-14 22:17 · 10.6 · décision · spec écrite puis relue (Opus) : 4 high corrigés (écart apparié par bootstrap, non-infériorité à 10 points, coût hors cache du Poste update, fuites vérifiées sur tout ce qui sera poussé) ; règle de verdict commitée avant les Exécutions du doc-projet · 1fa9c51
- 2026-11-14 22:24 · 10.5 · fusion · rebasée ; suite complète 1497 passés, ruff, pyright, contrôle rapide verts ; main en avance rapide · 3b11f87
- 2026-11-14 22:24 · 10.5 · Exécution · maintenance-doc-projet-petite lancée · 3b11f87
- 2026-11-14 22:32 · 10.6 · dev · temps 1 fini (Opus) : scripts/ecart_apparie.py, colonnes hors cache de maintenance.csv (update_cost_uncached, per_doc_cost_uncached, update_cache_hits, indexing_cost_uncached, en EUR), test de publication, version 0.4.0 ; page au temps 2 · fb2f83f
- 2026-11-14 22:35 · 10.6 · second-avis · temps 1 : calcul de l'écart et colonnes hors cache vérifiés ; 1 high (contrôles de publication sautés si les copies manquent), 2 medium, 4 low ; review Opus lancée · fb2f83f
- 2026-11-14 22:42 · 10.6 · review · temps 1, passe 1 : 7 constats corrigés (contrôles de publication en échec si copies absentes, comparaison par run_id de section, motifs de dépense élargis, confiance de l'Expérience) ; temps 1 acceptable · e3aa388
- 2026-11-14 22:52 · 10.5 · Exécution · maintenance-doc-projet-petite 20261114-212415-a203f7 : completed_with_errors ; llm-wiki 100 % erreurs (compilation Haiku tronquée à 8192 sur des entrées de 19 923 tokens), 26 résumés pageindex sur 309 au plafond 512 ; dépense 1,96 USD (Opus 1,81, Haiku 0,15) ; à rejouer · 3b11f87
- 2026-11-14 22:52 · 10.5 · décision · compile_max_tokens 32768, summary_max_tokens 1024 sur le doc-projet ; nouvelle Exécution petite (clés d'index changées) ; estimation petite 1,4 USD, lot 4,3 USD, variante nemotron probablement reportée faute de 4 USD restants · 9578b1b
- 2026-11-14 22:54 · 10.5 · second-avis · correctif : réservation par appel 0,019 USD, délai de 120 s suffisant pour ~15 000 tokens (48 s) ; aucun autre plafond atteint · 9578b1b
- 2026-11-14 22:54 · 10.5 · Exécution · maintenance-doc-projet-petite relancée · 9578b1b
- 2026-11-14 23:21 · 10.5 · Exécution · maintenance-doc-projet-petite 20261114-215408-0aa50d : completed, 144 Réponses ok, aucun plafond atteint (compilation max 15 290, résumés max 880) ; dépense 1,92 USD (Opus 1,72, Haiku 0,20) · 9578b1b
- 2026-11-14 23:21 · 10.5 · Exécution · maintenance-doc-projet-lot lancée · 9578b1b
- 2026-11-15 00:00 · 10.5 · Exécution · maintenance-doc-projet-lot 20261114-222113-f48045 : completed en 39 min, 272 Réponses ok, phase base servie par le cache d'index (4 hits), aucun plafond atteint ; dépense 4,63 USD (Opus 4,43, Haiku 0,20) · 9578b1b
- 2026-11-15 00:00 · 10.5 · report · maintenance-doc-projet-lot-nemotron reportée : 2,79 USD restants au plafond du lot, sous les 4 USD exigés par le critère · 9578b1b
- 2026-11-15 00:00 · 10.6 · fusion · temps 1 : suite complète lancée · e3aa388
- 2026-11-15 00:13 · 10.6 · fusion · temps 1 intégré ; suite complète 1593 passés ; ruff (une ligne trop longue de 9578b1b, corrigée), pyright, contrôle rapide verts · 99cbbb2
- 2026-11-15 00:13 · 10.5 · clôture · compte rendu, Rapports régénérés, copies versionnées dans docs/resultats-maintenance/ ; verdict selon la règle : non tranchée · b90b350
- 2026-11-15 00:13 · 10.6 · dev · temps 2 lancé (Opus : page, README, CHANGELOG, recette) · b90b350
- 2026-11-15 00:21 · 10.6 · dev · temps 2 fini (Opus) : page, README, CHANGELOG, recette (10 Questions, graine 20261115), notes de release ; verdict « non tranchée » · b1b2665
- 2026-11-15 00:21 · 10.6 · second-avis · lancé · b1b2665
- 2026-11-15 00:25 · 10.6 · second-avis · page : 1 high écarté (heure locale comparée à des run_id en UTC : règle 1fa9c51 à 21:17:25 UTC, première Exécution du doc-projet à 21:24:17 UTC), 6 medium (hors cache non qualifié, 80 + 5 Questions, BM25 surinterprété, limite 4B absente…), 3 low ; review Opus lancée · b1b2665
- 2026-11-15 00:32 · 10.6 · review · passe 1 (Opus) : révision de la règle rendue vérifiable (horodatages UTC, conclusion de la première version et ses défauts), 9 constats corrigés, 5 défauts de plus corrigés (définition de la Qualité, possession dans le coût réel…) ; prête pour la recette · ecc0ba6
- 2026-11-15 00:32 · 10.6 · fusion · suite complète finale lancée · ecc0ba6
- 2026-11-15 00:42 · 10.6 · fusion · suite complète finale 1606 passés, ruff (lint et format), pyright, contrôle rapide verts ; main en avance rapide ; rien poussé, ni tagué · ecc0ba6
- 2026-11-15 00:42 · run · ménage · simulation de menage_run.py (elle aurait retiré des éléments d'anciens runs : --appliquer non lancé) ; worktrees lb-10.1 à lb-10.6 et branches story/10.x retirés à la main après contrôle d'ascendance ; restent _worktrees/wavelibrarian et wavelibrarian-refs (run antérieur, à décider par Anaël) · ecc0ba6
- 2026-11-15 00:42 · 10.6 · attente humaine · recette-v0.4.0.md à faire par Anaël ; push de main, tag v0.4.0 et release après son accord · ecc0ba6
