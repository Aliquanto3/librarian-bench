# Vérifications réelles du lot v0.4.0 (2026-11-14)

Exécutions réelles des stories 10.4 et 10.5, sur le PC du lot (RTX 3050, Ollama), `LIBRARIAN_BENCH_HOME` = `.librarian-bench` du dépôt pour toutes. Modèles : maintenance sur `claude-haiku-5-5`, Generator `qwen3.5:4b` (variante `nemotron-3-nano:4b`), Juge unique `claude-opus-5-5` (calibration `corpora/minicorpus/calibration/opus.json`), fidélité de `llm_wiki` sur `granite4.2:3b`. Dépense lue dans les traces (`wl.cost` en USD hors hits du Cache) ; bilan produit pour chaque Exécution par le même script de contrôle (dépense, erreurs, sortie maximale par étape, hits du Cache).

## 10.4 — Mini-corpus, split dev (18 Questions, aucune à `scenario_target`)

Le split dev du Mini-corpus n'a aucune Question liée au Scénario : la Fraîcheur n'est pas mesurée ici (décision proposée, `decisions-a-confirmer.md`) ; elle l'est sur le `doc-projet`.

### Exécution 1 : `20261114-201549-5ade82` (`completed_with_errors`, écartée)

- 9 min ; 0,78 USD (Opus 0,75, Haiku 0,03).
- `pageindex` et `bm25` : Réponses `ok`. `llm-wiki` : 100 % `error`, compilation Haiku tronquée à `compile_max_tokens` 1024 (sortie non conforme à `WikiCompileOutput`). `agentic` : 100 % `error`, borne `max_cost_per_question` en USD alors que les modèles locaux rendent un coût en EUR.
- Second avis du correctif : les résumés de `pageindex` étaient en outre coupés à `summary_max_tokens` 128 sans erreur (48 sur 94 à 128 tokens tout juste).
- Correctifs (commits `2e9a95d`, `e480976`) : `compile_max_tokens` 8192 (4096 en local), `summary_max_tokens` 512, borne d'`agentic` en EUR (inopérante : le coût d'un modèle local est nul, seul `max_steps` borne l'agent). Reprise impossible (paramètres changés) : nouvelle Exécution.

### Exécution 2 : `20261114-204050-a9f2f0` (`completed`)

- 12 min (21:40 → 21:52) ; **1,01 USD** (Opus 0,97, Haiku 0,04) ; 144 Réponses, toutes `ok` ; aucun span en échec.
- Sorties maximales : résumés 480 / 512, compilation 3 381 / 8 192, sélection 154 / 256, Generator 249, Juge 579 : aucun plafond atteint.
- Cache de réponses : 75 jugements Opus et 127 appels du Generator servis par l'Exécution 1.

Section Maintenance (3 Documents changés : 1 ajout, 1 modification, 1 suppression) :

| Configuration | Mise à jour | Appels `update` | Coût `update` (USD) | par Document | `update` / `indexing` (coût) | Durée `update` (s) | Qualité base [IC 95 %] | Qualité après [IC 95 %] | juste / faux / abstention après | McNemar p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `pageindex` | incrémentale | 6 | 0,000606 | 0,000202 | 0,073 | 9,2 | 0,72 [0,50 ; 0,89] | 0,72 [0,50 ; 0,89] | 12 / 2 / 4 | 1,00 |
| `llm-wiki` | incrémentale | 7 | 0,000788 | 0,000263 | 0,074 | 10,1 | 0,50 [0,28 ; 0,72] | 0,50 [0,28 ; 0,72] | 8 / 7 / 3 | 1,00 |
| `bm25` | réindexation complète | 0 | 0 | 0 | — (coût nul) | 0,001 | 0,56 [0,33 ; 0,78] | 0,56 [0,33 ; 0,78] | 9 / 5 / 4 | 1,00 |
| `agentic` | réindexation complète | 0 | 0 | 0 | — (coût nul) | 0,001 | 0,33 [0,11 ; 0,56] | 0,28 [0,11 ; 0,50] | 5 / 12 / 1 | 1,00 |

Lecture : sur le Mini-corpus, une mise à jour de 3 Documents coûte environ 7 % de l'indexation pour `pageindex` comme pour `llm_wiki`, et 0,0002 à 0,0003 USD par Document. Les IC, sur 18 Questions, sont larges. Le ratio `update` / `indexing` de `bm25` et `agentic` est calculé par le Rapport sur un coût de possession local quasi nul ; il est sans signification et noté « — » ici.

### Exécution 3 : `20261114-205316-5e2e1f`, variante nemotron (`completed`)

- 9 min (21:53 → 22:02) ; **1,41 USD** (Juge Opus seul ; les Réponses de nemotron sont nouvelles, 54 jugements servis par le Cache).
- Index reconstruits (`wl.index_cache_hit` jamais vrai : la clé d'index inclut le Generator, écart connu), mais les 172 appels Haiku de maintenance sont servis par le Cache de réponses : 0 USD de maintenance, durée `update` de quelques centièmes de seconde. Le coût de maintenance se lit donc sur l'Exécution 2, pas ici.
- `agentic` : 4 Réponses en `error` sur 36 (2,8 % de l'Exécution, sous le seuil de 10 %) : nemotron atteint `agent_max_tokens` (512) aux étapes 4 et 7 et rend une sortie non conforme.

Comparaison des Generators (Qualité, phase base / après mise à jour, mêmes 18 Questions) :

| Configuration | `qwen3.5:4b` (Exéc. 2) | `nemotron-3-nano:4b` (Exéc. 3) |
| --- | --- | --- |
| `pageindex` | 0,72 / 0,72 | 0,56 / 0,61 |
| `llm-wiki` | 0,50 / 0,50 | 0,44 / 0,44 |
| `bm25` | 0,56 / 0,56 | 0,44 / 0,44 |
| `agentic` | 0,33 / 0,28 | 0,38 / 0,31 (sur 16 Réponses ok) |

Lecture : avec les deux Generators, `pageindex` est en tête et `llm_wiki` derrière ; l'ordre `pageindex` > `llm_wiki` ne change pas avec le Generator sur le Mini-corpus, mais les IC (18 Questions) se recouvrent largement.

### Exécution 4 : `20261114-210302-a1090f`, variante entièrement locale (`completed`)

- 12 min (22:02 → 22:14) ; **0,49 USD**, Juge Opus seul : aucun appel d'API hors du Juge (résumés et compilation sur `qwen3.5:4b`, sélection et fidélité sur `granite4.2:3b`) ; 144 Réponses `ok`, aucun plafond atteint (compilation 2 977 / 4 096).
- Poste `update` par Configuration (énergie et durée locales, méthode du Rapport) :

| Configuration | Durée `update` (s) | Énergie `update` (kWh) | par Document (kWh) | Qualité base / après |
| --- | --- | --- | --- | --- |
| `pageindex` | 5,5 | 0,000083 | 0,000028 | 0,39 / 0,44 |
| `llm-wiki` | 13,6 | 0,000207 | 0,000069 | 0,50 / 0,50 |
| `bm25` | 0,01 | 0,000000002 | ~0 | 0,56 / 0,56 |
| `agentic` | 0,02 | 0,000000002 | ~0 | 0,33 / 0,28 |

Lecture : en local, la mise à jour de `llm_wiki` dure 2,5 fois celle de `pageindex` et consomme 2,5 fois plus d'énergie ; `pageindex` perd en revanche de la Qualité avec des résumés et une sélection locaux (0,39 contre 0,72 avec Haiku). L'égalité des agrégats de `llm-wiki` avec l'Exécution 2 est une coïncidence (22 Réponses nouvelles sur 36).

### Bilan 10.4

Dépense des Exécutions de 10.4 : 0,78 + 1,01 + 1,41 + 0,49 = **3,69 USD**. Protocole vérifié : section Maintenance produite, plafonds de sortie relevés, Cache de réponses partagé entre variantes. Sur le Mini-corpus, `pageindex` et `llm_wiki` ont le même coût relatif de mise à jour (environ 7 % de l'indexation, 0,0002 à 0,0003 USD par Document), et `pageindex` a la meilleure Qualité avec les deux Generators ; IC larges (18 Questions), pas de Fraîcheur sur ce split.
