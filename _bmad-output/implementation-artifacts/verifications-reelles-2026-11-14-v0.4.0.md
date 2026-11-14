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

## 10.5 — `doc-projet`, split test

Coûts de `maintenance.csv` en EUR (devise du Rapport, conversion de `costs.yaml`) ; dépense d'API des Exécutions en USD (traces). Copies versionnées : `docs/resultats-maintenance/<run_id>-maintenance.csv`, `-pairs.csv`, `-ecart-pageindex-llm-wiki.json` (Rapports régénérés après 10.6 temps 1, colonnes hors cache).

### Exécution 5 : `20261114-212415-a203f7`, `maj-petite` (`completed_with_errors`, écartée)

- 1,96 USD (Opus 1,81, Haiku 0,15). `llm-wiki` à 100 % d'erreurs : 4 compilations à 19 923 tokens d'entrée tronquées à `compile_max_tokens` 8192 ; 26 résumés `pageindex` sur 309 au plafond de 512. Correctif `68dae9b` / `9578b1b` : 32 768 et 1 024.

### Exécution 6 : `20261114-215408-0aa50d`, `maj-petite` (`completed`)

- 18 Questions (5 liées au Scénario), 1 Document changé (`cadrage.md`, 3 lignes). 144 Réponses `ok`. **1,92 USD** (Opus 1,72, Haiku 0,20). Sorties maximales : compilation 15 290 / 32 768, résumés 880 / 1 024 : aucun plafond atteint.

### Exécution 7 : `20261114-222113-f48045`, `maj-lot` (`completed`)

- 34 Questions (21 liées au Scénario), 33 Documents changés (12 ajouts, 21 modifications). 272 Réponses `ok`. 39 min. **4,63 USD** (Opus 4,43, Haiku 0,20), sous le plafond de 5 USD. Sorties maximales (relevées dans `traces.jsonl` à la revue de 10.6 temps 2) : compilation 16 419 / 32 768, résumés 822 / 1 024 : aucun plafond atteint. Phase `base` servie par le cache d'index de l'Exécution 6 (`wl.index_cache_hit=true` pour les 4 Configurations) ; le coût d'indexation de référence est donc celui de l'Exécution 6.

### Coût de maintenance par Document changé (Poste `update`)

| Scénario (`run_id`) | Configuration | Coût hors cache / Document (EUR) | Coût réel / Document (EUR) | hits du Cache en `update` | Tokens / Document (entrée + sortie) | Énergie / Document (kWh) | Durée `update` (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `maj-petite` (`20261114-215408-0aa50d`) | `pageindex` | 0,004668 | 0,000784 | 14 | 19 907 + 6 465 | 0,000057 | 4,8 |
| `maj-petite` | `llm-wiki` | 0,007777 | 0,007988 | 3 | 30 289 + 12 368 | 0,000564 | 45,5 |
| `maj-lot` (`20261114-222113-f48045`) | `pageindex` | 0,002068 | 0,001133 | 171 | 5 858 + 3 455 | 0,000130 | 367,3 |
| `maj-lot` | `llm-wiki` | 0,002614 | 0,002652 | 0 | 7 944 + 4 323 | 0,000165 | 462,0 |

`bm25` et `agentic` : réindexation complète sans appel de modèle, coût nul (énergie locale de l'ordre de 10⁻⁷ kWh par Document).

Coût hors cache `pageindex` / `llm_wiki` : **0,60** (`maj-petite`), **0,79** (`maj-lot`). Coût d'indexation complète hors cache (Exécution 6) : `pageindex` 0,0589 EUR, `llm-wiki` 0,0748 EUR. `pageindex` resynthétise à chaque mise à jour les résumés des nœuds du Document changé (hits du Cache : mêmes prompts), d'où l'écart entre coût réel et coût hors cache.

### Qualité après mise à jour

| Scénario | Configuration | Qualité base | Qualité après [IC 95 %] | juste / faux / abstention après | Fraîcheur | McNemar p (base → après) |
| --- | --- | --- | --- | --- | --- | --- |
| `maj-petite` | `pageindex` | 0,28 | 0,56 [0,33 ; 0,78] | 8 / 3 / 7 | 0,60 | 0,06 |
| `maj-petite` | `llm-wiki` | 0,44 | 0,50 [0,28 ; 0,72] | 8 / 8 / 2 | 0,40 | 1,00 |
| `maj-petite` | `bm25` | 0,50 | 0,72 [0,50 ; 0,89] | 13 / 3 / 2 | 0,80 | 0,13 |
| `maj-petite` | `agentic` | 0,33 | 0,39 [0,17 ; 0,61] | 7 / 11 / 0 | 0,40 | 1,00 |
| `maj-lot` | `pageindex` | 0,15 | 0,50 [0,32 ; 0,68] | 16 / 7 / 11 | 0,52 | < 0,001 |
| `maj-lot` | `llm-wiki` | 0,26 | 0,62 [0,44 ; 0,76] | 20 / 11 / 3 | 0,52 | < 0,001 |
| `maj-lot` | `bm25` | 0,29 | 0,71 [0,56 ; 0,85] | 23 / 10 / 1 | 0,67 | < 0,001 |
| `maj-lot` | `agentic` | 0,21 | 0,53 [0,38 ; 0,68] | 17 / 16 / 1 | 0,38 | < 0,001 |

La Qualité de base est basse par construction : les Questions liées au Scénario portent sur des Documents ajoutés ou modifiés, absents de la base.

Écart apparié `pageindex` − `llm-wiki`, phase `after_update` (bootstrap apparié, 95 %, `scripts/ecart_apparie.py`) : `maj-petite` **+0,06 [−0,22 ; +0,33]** (n = 18) ; `maj-lot` **−0,12 [−0,29 ; +0,06]** (n = 34).

### Verdict selon la règle fixée avant les Exécutions (spec 10.6, commit `1fa9c51`)

- Confirmée ? Non : le coût hors cache de `pageindex` n'est pas au plus la moitié de celui de `llm_wiki` (0,60 et 0,79), et la non-infériorité à 10 points n'est établie sur aucun Scénario (bornes basses −0,22 et −0,29).
- Infirmée ? Non : `pageindex` coûte moins que `llm_wiki` sur les deux Scénarios, et aucun IC n'est entièrement sous −0,10.
- **Non tranchée.** `pageindex` est moins cher à maintenir (de 21 à 40 % de moins par Document, hors cache), pas « bien moins » ; sa Qualité après mise à jour n'est ni démontrée égale ni démontrée inférieure, les IC (18 et 34 Questions) étant trop larges. Constat annexe : `bm25`, sans aucun coût de maintenance, a la meilleure Qualité après mise à jour sur les deux Scénarios.

### Variante nemotron du lot : reportée

`maintenance-doc-projet-lot-nemotron` n'est pas lancée : après l'Exécution 7, il reste 2,79 USD au plafond du lot (15 USD), sous les 4 USD exigés par le critère de 10.5 (estimation de la variante : environ 4,5 USD de Juge). L'effet du Generator n'est mesuré que sur le Mini-corpus (10.4, Exécution 3), où l'ordre `pageindex` > `llm_wiki` ne change pas.

### Dépense du lot

| Exécution | USD |
| --- | --- |
| 10.2 génération des Questions | 0,01 |
| 10.4 Exécutions 1 à 4 | 3,69 |
| 10.5 Exécutions 5 à 7 | 8,51 |
| **Total** | **12,21 / 15** |
