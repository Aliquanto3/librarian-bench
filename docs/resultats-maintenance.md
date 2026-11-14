# Coût de maintenance d'un index documentaire : navigation d'index contre LLM Wiki (v0.4.0)

Mesure publiée avec LibrarianBench `v0.4.0` (Exécutions du 14 novembre 2026). Chaque chiffre des tableaux renvoie à l'identifiant d'une Exécution (`run_id`) et se retrouve dans les copies versionnées de [docs/resultats-maintenance/](resultats-maintenance/) : `<run_id>-maintenance.csv` (section Maintenance du Rapport), `<run_id>-pairs.csv` (comparaisons appariées) et `<run_id>-ecart-pageindex-llm-wiki.json` (écart de Qualité apparié).

**En bref : hypothèse non tranchée.** Hors cache, la navigation d'index (`pageindex`) coûte de 21 à 40 % de moins à maintenir que le LLM Wiki (`llm_wiki`) par Document changé, ce qui n'est pas « bien moins » au sens de la règle fixée d'avance (au plus la moitié). Le coût réellement dépensé dans le banc lui est plus favorable (57 à 90 % de moins), mais il est abaissé par le cache du banc, qui sert une partie des appels de mise à jour de `pageindex` ; la règle retient le coût hors cache, celui de l'implémentation mesurée sans ce cache (section 2, *Mesures*). Sa Qualité après mise à jour n'est ni démontrée égale ni démontrée inférieure : avec 18 et 34 Questions, les intervalles de confiance sont trop larges.

## 1. Question et hypothèse

Quand la documentation change, un système de recherche documentaire doit mettre son index à jour. L'hypothèse testée vient d'un collègue : **« la navigation d'index (`pageindex`) coûte bien moins à maintenir qu'un LLM Wiki (`llm_wiki`), à qualité égale »**.

- `pageindex` construit un arbre de résumés des Documents ; à chaque question, un modèle choisit les nœuds à lire.
- `llm_wiki` fait compiler par un modèle un wiki de synthèse à partir des Documents, puis répond depuis ce wiki.
- Deux références sans coût de maintenance par modèle : `bm25_only` (recherche lexicale classique, noté `bm25` dans les tableaux) et `agentic` (un agent qui cherche lui-même dans un index BM25). Toutes deux se réindexent entièrement à chaque mise à jour, sans appel de modèle.

## 2. Protocole

**Corpus.** Le protocole a d'abord été vérifié sur le Mini-corpus fictif du banc. La mesure porte sur le corpus `doc-projet` : la documentation de LibrarianBench à la version `v0.2.0` (25 Documents, environ 90 000 tokens, licence Apache-2.0), tirée de l'historique git par `scripts/corpus_depuis_git.py`, qui retire chemins locaux et adresses électroniques.

**Scénarios de mise à jour**, tous deux faits de changements réels de l'historique :

- `maj-petite` : une modification réelle (3 lignes de `cadrage.md`), soit 1 Document changé ;
- `maj-lot` : passage de `v0.2.0` à `v0.3.0`, soit 33 Documents changés (12 ajouts, 21 modifications).

**Modèles et rôles.**

| Rôle | Modèle |
| --- | --- |
| Maintenance de `pageindex` (résumés, choix des nœuds) | `claude-haiku-5-5` (API) |
| Compilation du wiki de `llm_wiki` | `claude-haiku-5-5` (API) |
| Contrôle de fidélité du wiki | `granite4.2:3b` (local) |
| Production des Réponses (Generator), toutes Architectures, et agent d'`agentic` | `qwen3.5:4b` (local) |
| Juge de la Qualité | `claude-opus-5-5` (API) |

**Règle de Famille.** Un modèle ne juge pas un travail produit par un modèle de sa Famille : le Juge (Famille claude) note des Réponses produites par `qwen3.5:4b` ; le contrôle de fidélité du wiki, compilé par Haiku, est fait par `granite4.2:3b`, d'une autre Famille.

**Juge et calibration.** Un Juge unique, `claude-opus-5-5`, note chaque Réponse sur trois Critères (justesse, complétude, fidélité aux sources). Il a été calibré sur le Mini-corpus contre des annotations humaines : kappas de 1,00 (justesse, 12 items), 0,72 (complétude, 38 items) et 0,76 (fidélité, 28 items), pour un seuil d'acceptation de 0,6, avec un seul annotateur humain ; le kappa de justesse, le Critère dont dépend la Qualité, ne repose que sur 12 items. Cette calibration est réutilisée telle quelle sur le `doc-projet` (voir Limites).

**Questions.** 85 Questions candidates : 80 générées par `claude-haiku-5-5` à partir du corpus, et 5 (q-081 à q-085) écrites par l'agent de développement du banc, un modèle Claude, pour couvrir la modification de `maj-petite` (marquées `origin: claude-code-dev-agent` dans `corpora/doc-projet/questions.yaml`). Toutes ont été passées au Filtre closed-book (une Question à laquelle un modèle local répond sans le corpus est écartée), puis validées par un agent Opus distinct du générateur, selon des [critères publiés](criteres-validation-questions.md). Résultat : 40 Questions validées, 45 écartées, puis Jeu gelé. La mesure utilise le split test : 34 Questions pour `maj-lot` (dont 21 liées au Scénario) et 18 pour `maj-petite` (dont 5 liées au Scénario). Les 5 Questions écrites par l'agent portent sur la modification de `maj-petite`, que la génération aléatoire ne couvrait pas ; elles ont passé le même filtre et la même validation que les autres.

**Plafonds de sortie.** La première Exécution de chaque corpus a révélé des plafonds de sortie trop bas, qui tronquaient résumés et compilations sans toujours signaler d'erreur. Ces Exécutions ont été écartées, les plafonds relevés (résumés de `pageindex` à 1 024 tokens, compilation de `llm_wiki` à 32 768 tokens), puis les Exécutions relancées ; aucun plafond n'est atteint dans les Exécutions retenues. Sorties maximales relevées dans leurs traces : compilation 15 290 (`maj-petite`) et 16 419 (`maj-lot`) tokens sur 32 768 ; résumés 880 et 822 tokens sur 1 024.

**Mesures.**

- *Coût de maintenance par Document changé* : coût des appels d'API de la mise à jour (Poste `update`) **hors Cache de réponses**, c'est-à-dire ce que la mise à jour coûterait si aucun appel n'était servi par le cache du banc, divisé par le nombre de Documents changés. Les coûts par Document sont en **euros (EUR)**, la devise du Rapport, convertis depuis les prix en USD au taux de la configuration des coûts du banc : 1 USD = 0,8938 EUR (BCE, 13 octobre 2026). Ils sont aussi donnés en tokens (entrée + sortie) et en énergie locale (kWh).
- *Coût réel* (donné pour information, il ne décide pas) : dépense d'API réellement facturée, où un appel servi par le cache du banc compte zéro, plus le coût de possession du PC local (électricité et amortissement du matériel). C'est pourquoi le coût réel de `llm_wiki` dépasse un peu son coût hors cache, qui ne compte que l'API. La règle retient le coût hors cache parce que le cache du banc est un outil de l'expérience : une implémentation de `pageindex` qui garderait elle-même les résumés des nœuds inchangés approcherait le coût réel, mais celle qui est mesurée les redemande au modèle.
- *Qualité* : part des Questions dont la Réponse est jugée juste (pour une Question sans réponse dans le corpus : dont l'abstention est jugée correcte), avant (phase base) et après mise à jour, avec intervalle de confiance à 95 % (IC).
- *Fraîcheur* : Qualité sur les seules Questions liées aux Documents changés.
- *Écart de Qualité* : `pageindex` − `llm_wiki` après mise à jour, sur les mêmes Questions, par bootstrap apparié (95 %, 2 000 rééchantillonnages, graine dérivée de l'Expérience), calculé par `scripts/ecart_apparie.py`.

## 3. Résultats, Scénario `maj-petite` (Exécution 20261114-215408-0aa50d)

1 Document changé ; 18 Questions, 144 Réponses, toutes notées.

**Coût de maintenance par Document changé (EUR, énergie en kWh)**

| Architecture | Coût hors cache / Document (EUR) | Coût réel / Document (EUR) | Appels `update` servis par le Cache | Tokens / Document (entrée + sortie) | Énergie / Document (kWh) | Durée `update` (s) | Indexation complète hors cache (EUR) | Ratio `update` / `indexing` (coût réel) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `pageindex` | 0,004668 | 0,000784 | 14 | 19 907 + 6 465 | 0,000057 | 4,8 | 0,0589 | 0,013 |
| `llm-wiki` | 0,007777 | 0,007988 | 3 | 30 289 + 12 368 | 0,000564 | 45,5 | 0,0748 | 0,105 |
| `bm25` | 0 | 0 | 0 | 0 + 0 | 0,000000002 | 0,007 | 0 | — |
| `agentic` | 0 | 0 | 0 | 0 + 0 | 0,000000002 | 0,007 | 0 | — |

Lecture : hors cache, mettre à jour un Document coûte à `pageindex` 0,60 fois ce qu'il coûte à `llm_wiki`. Le coût réel de `pageindex` est plus bas que son coût hors cache parce qu'il refait les résumés des nœuds du Document changé avec des prompts déjà vus, servis par le cache ; c'est pour cette raison que la règle de décision retient le coût hors cache. Le ratio `update` / `indexing` de `bm25` et `agentic` est noté « — » : leurs coûts sont nuls.

**Qualité avant et après mise à jour**

| Architecture | Qualité base | Qualité après [IC 95 %] | Juste / faux / abstention après | Fraîcheur | McNemar p (base → après) |
| --- | --- | --- | --- | --- | --- |
| `pageindex` | 0,28 | 0,56 [0,33 ; 0,78] | 8 / 3 / 7 | 0,60 | 0,06 |
| `llm-wiki` | 0,44 | 0,50 [0,28 ; 0,72] | 8 / 8 / 2 | 0,40 | 1,00 |
| `bm25` | 0,50 | 0,72 [0,50 ; 0,89] | 13 / 3 / 2 | 0,80 | 0,125 |
| `agentic` | 0,33 | 0,39 [0,17 ; 0,61] | 7 / 11 / 0 | 0,40 | 1,00 |

Lecture : les quatre Architectures gagnent en Qualité après la mise à jour, sans que le gain soit significatif sur 18 Questions (McNemar p ≥ 0,06). La Qualité de base est basse par construction : les Questions liées au Scénario portent sur un passage absent de la base.

**Écart de Qualité apparié `pageindex` − `llm_wiki` (après mise à jour)**

| Comparaison | Questions communes (n) | Qualité `pageindex` | Qualité `llm-wiki` | Écart [IC 95 %] | p |
| --- | --- | --- | --- | --- | --- |
| `pageindex` − `llm-wiki` | 18 | 0,56 | 0,50 | +0,06 [−0,22 ; +0,33] | 0,85 |

Lecture : l'IC de l'écart, large de 0,56, contient aussi bien un net avantage qu'un net désavantage de `pageindex`.

## 4. Résultats, Scénario `maj-lot` (Exécution 20261114-222113-f48045)

33 Documents changés (12 ajouts, 21 modifications) ; 34 Questions, 272 Réponses, toutes notées. La phase base de cette Exécution réutilise les index construits par l'Exécution `maj-petite` (même corpus de base, mêmes paramètres) : le coût d'indexation de référence est celui de la section précédente.

**Coût de maintenance par Document changé (EUR, énergie en kWh)**

| Architecture | Coût hors cache / Document (EUR) | Coût réel / Document (EUR) | Appels `update` servis par le Cache | Tokens / Document (entrée + sortie) | Énergie / Document (kWh) | Durée `update` (s) | Ratio `update` / `indexing` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `pageindex` | 0,002068 | 0,001133 | 171 | 5 858 + 3 455 | 0,000130 | 367,3 | — |
| `llm-wiki` | 0,002614 | 0,002652 | 0 | 7 944 + 4 323 | 0,000165 | 462,0 | — |
| `bm25` | 0 | 0 | 0 | 0 + 0 | 0,0000001 | 0,18 | — |
| `agentic` | 0 | 0 | 0 | 0 + 0 | 0,0000001 | 0,18 | — |

Lecture : hors cache, mettre à jour un Document coûte à `pageindex` 0,79 fois ce qu'il coûte à `llm_wiki`. Le ratio `update` / `indexing` est noté « — » pour toutes les Architectures : l'indexation de cette Exécution, servie par le cache d'index, a un coût quasi nul.

**Qualité avant et après mise à jour**

| Architecture | Qualité base | Qualité après [IC 95 %] | Juste / faux / abstention après | Fraîcheur | McNemar p (base → après) |
| --- | --- | --- | --- | --- | --- |
| `pageindex` | 0,15 | 0,50 [0,32 ; 0,68] | 16 / 7 / 11 | 0,52 | 0,0005 |
| `llm-wiki` | 0,26 | 0,62 [0,44 ; 0,76] | 20 / 11 / 3 | 0,52 | 0,0005 |
| `bm25` | 0,29 | 0,71 [0,56 ; 0,85] | 23 / 10 / 1 | 0,67 | 0,0001 |
| `agentic` | 0,21 | 0,53 [0,38 ; 0,68] | 17 / 16 / 1 | 0,38 | 0,0010 |

Lecture : après la mise à jour, toutes les Architectures progressent nettement (McNemar p ≤ 0,001) ; `pageindex` et `llm_wiki` ont la même Fraîcheur (0,52), et `pageindex` s'abstient plus souvent (11 abstentions sur 34).

**Écart de Qualité apparié `pageindex` − `llm_wiki` (après mise à jour)**

| Comparaison | Questions communes (n) | Qualité `pageindex` | Qualité `llm-wiki` | Écart [IC 95 %] | p |
| --- | --- | --- | --- | --- | --- |
| `pageindex` − `llm-wiki` | 34 | 0,50 | 0,62 | −0,12 [−0,29 ; +0,06] | 0,28 |

Lecture : l'écart estimé est un désavantage de `pageindex` (−0,12), non établi : l'IC, large de 0,35, va de −0,29 à +0,06 et contient 0.

## 5. Verdict : non tranchée

**Règle de décision**, fixée avant les Exécutions du `doc-projet` (commit `1fa9c51`, voir *Une révision de la règle* ci-dessous) et reprise telle quelle :

- *Exécutions principales* : `maj-petite` et `maj-lot`, Generator `qwen3.5:4b` ; une variante avec un autre Generator n'est qu'une analyse de sensibilité, qui ne décide pas.
- *Confirmée* si, sur les deux Scénarios, le coût hors cache par Document de `pageindex` est au plus la moitié de celui de `llm_wiki` **et** la borne basse de l'IC de l'écart de Qualité est au moins −0,10 (non-infériorité à 10 points).
- *Infirmée* si, sur les deux Scénarios, le coût hors cache par Document de `pageindex` est au moins celui de `llm_wiki`, **ou** si la borne haute de l'IC de l'écart est sous −0,10 (`pageindex` nettement moins bon).
- *Non tranchée* sinon, en particulier quand l'IC, trop large, ne permet ni la non-infériorité ni l'infériorité.

**Une révision de la règle.** Une première version (commit `1f75a4f`, 14 novembre 2026 à 21:15:44 UTC) a été révisée une fois, après une relecture de méthode, par le commit `1fa9c51` (21:17:25 UTC). Les deux versions précèdent la première Exécution du `doc-projet` (partie le 14 novembre 2026 à 21:24:17 UTC, écartée pour plafonds de sortie ; son dossier n'est pas versionné, la recette en donne l'identifiant), mais elles suivent les résultats de la vérification sur le Mini-corpus (dernière Exécution terminée à 21:14:25 UTC). Pour le vérifier : `git show -s --format=%cI 1f75a4f 1fa9c51` donne l'heure des commits avec son décalage (+01:00, heure de Paris) ; l'heure de départ d'une Exécution est le `started_at` de son `manifest.json`, en UTC, et se lit aussi dans son `run_id` (`AAAAMMJJ-HHMMSS`, en UTC).

La première version disait : *confirmée* si le coût de mise à jour par Document de `pageindex` est au plus la moitié de celui de `llm_wiki` sur les deux Scénarios **et** si l'IC à 95 % de l'écart de Qualité contient 0 ou est positif ; *infirmée* si `pageindex` coûte au moins autant sur les deux Scénarios, ou si l'IC est entièrement négatif ; *non tranchée* sinon. Appliquée aux mêmes chiffres, elle aurait conclu **confirmée** : coût réel de `pageindex` à 0,10 (`maj-petite`) et 0,43 (`maj-lot`) fois celui de `llm_wiki`, IC de l'écart qui contiennent 0 sur les deux Scénarios. La révision corrige ses deux défauts : le coût lu était le coût réel, abaissé par le cache du banc (section 2, *Mesures*) ; et un IC qui contient 0 ne démontre pas l'égalité de Qualité, il dit seulement qu'avec si peu de Questions aucune différence n'est visible, sans exiger de puissance statistique. Le verdict publié suit la version révisée ; le lecteur a ici de quoi juger ce choix.

**Application.**

- Confirmée ? Non. Le coût hors cache de `pageindex` vaut 0,60 (`maj-petite`) et 0,79 (`maj-lot`) fois celui de `llm_wiki`, au-dessus de la moitié ; et la non-infériorité n'est établie sur aucun Scénario (bornes basses −0,22 et −0,29, sous −0,10).
- Infirmée ? Non. `pageindex` coûte moins que `llm_wiki` sur les deux Scénarios, et aucun IC n'est entièrement sous −0,10 (bornes hautes +0,33 et +0,06).
- **Hypothèse non tranchée.** `pageindex` est moins cher à maintenir, de 21 à 40 % par Document changé hors cache, mais pas « bien moins ». Sa Qualité après mise à jour n'est ni démontrée égale ni démontrée inférieure à celle de `llm_wiki` : n = 18 Questions communes et un IC large de 0,56 sur `maj-petite`, n = 34 et un IC large de 0,35 sur `maj-lot`.

**Effet du Generator.** La variante du `doc-projet` avec le Generator `nemotron-3-nano:4b` n'a pas été lancée : le plafond de dépense du lot ne laissait plus assez de marge. L'effet du Generator n'a été mesuré que sur le Mini-corpus (18 Questions), où l'ordre de Qualité `pageindex` devant `llm_wiki` ne change pas avec l'un ou l'autre Generator, avec des IC qui se recouvrent largement. Selon la règle, la variante n'aurait été qu'une analyse de sensibilité, sans effet sur le verdict ; on ne sait donc pas si ce verdict tiendrait avec un autre Generator sur le `doc-projet`, où l'ordre de `pageindex` et `llm_wiki` s'inverse déjà d'un Scénario à l'autre.

**Constat annexe.** `bm25`, sans aucun coût de maintenance par modèle, a le meilleur point estimé de Qualité après mise à jour sur les deux Scénarios (0,72 et 0,71) et de Fraîcheur (0,80 et 0,67). Ses écarts de Qualité ne sont pas significatifs : contre `llm_wiki`, p = 0,125 (`maj-petite`) et 0,51 (`maj-lot`) ; contre `pageindex`, p = 0,51 et 0,12 (McNemar apparié, `pairs.csv`). Sur ce corpus, rien ne montre donc qu'une recherche lexicale simple, réindexée à chaque changement pour un coût de maintenance nul, fasse moins bien que les deux Architectures comparées.

**Dépense d'API.** Les deux Exécutions principales ont dépensé 1,92 USD (`maj-petite`) et 4,63 USD (`maj-lot`) d'API, surtout pour le Juge Opus. L'ensemble du lot de mesure (génération des Questions, vérification du protocole sur le Mini-corpus, Exécutions écartées et retenues) a dépensé 12,21 USD d'API, sous un plafond de 15 USD. Ces montants, relevés dans les traces des Exécutions, sont en USD, la devise de facturation de l'API ; les coûts par Document ci-dessus sont en EUR.

## 6. Limites

- **Juge calibré sur le Mini-corpus seulement.** Le Juge Opus est réutilisé sur le `doc-projet` sans nouvelle calibration ; son accord avec un humain n'y est pas mesuré.
- **Questions validées par un agent.** La validation des Questions selon les critères publiés est faite par un agent Opus, non par un humain ; un échantillon de 10 Questions tirées au hasard est contrôlé à la main par l'auteur avant publication. Peu de Questions multi-étapes ont été retenues (2 sur 40). Une Question validée n'a pas pu être soumise au Filtre closed-book de `nemotron-3-nano:4b` (erreur du serveur local) ; ce Generator n'a pas été utilisé sur le `doc-projet`.
- **Un seul PC.** Toutes les Exécutions ont tourné sur une seule machine (carte graphique RTX 3050) ; l'énergie et les durées locales en dépendent.
- **Taille du corpus et nombre de Questions.** 25 Documents (environ 90 000 tokens) et 18 ou 34 Questions : les IC sont larges et ne permettent pas de trancher un écart de Qualité de 10 points.
- **Generator local de 4B.** Toutes les Réponses du `doc-projet` sont produites par `qwen3.5:4b`, un petit modèle local (4 milliards de paramètres) : avec un Generator plus grand, les Qualités et les écarts entre Architectures peuvent être autres.
- **Un seul Generator sur le `doc-projet`.** La variante `nemotron-3-nano:4b` n'a pas été lancée (dépense) ; l'effet du Generator n'est vu que sur le Mini-corpus.
- **Clé du cache d'index dépendante du Generator.** Une variante avec un autre Generator reconstruit ses index au lieu de les réutiliser ; ses appels de maintenance sont alors servis par le Cache de réponses, et son coût de maintenance se lit sur l'Exécution principale.
- **Coût réel et coût hors cache.** Le Cache de réponses sert une partie des appels de mise à jour de `pageindex` (14 sur `maj-petite`, 171 sur `maj-lot`) : le coût réel sous-estime ce que coûterait la même mise à jour hors du banc. La règle utilise donc le coût hors cache.
- **Contexte tronqué pour la fidélité.** Pour le Critère de fidélité, le contexte présenté au Juge est borné à 8 000 tokens : au-delà, seuls les passages cités par la Réponse sont gardés.
- **Plafonds de sortie relevés en cours de lot.** Les plafonds par défaut tronquaient résumés et compilations ; ils ont été relevés après la première Exécution de chaque corpus, et ces Exécutions écartées.
- **Mini-corpus sans Question de Scénario.** Le split dev du Mini-corpus, utilisé pour vérifier le protocole, n'a aucune Question liée au Scénario : la Fraîcheur n'y est pas mesurée ; elle ne l'est que sur le `doc-projet`.
- **Qualité de base basse par construction.** Les Questions liées au Scénario portent sur des Documents ajoutés ou modifiés, absents de la base : la Qualité de base ne mesure pas la qualité générale des Architectures.
- **Références locales.** Le coût de maintenance de `bm25` et `agentic` est nul (réindexation sans appel de modèle) ; la borne de coût par question d'`agentic` est sans effet avec un modèle local, seul le nombre d'étapes borne l'agent.

## 7. Rejouer

Les dossiers complets des Exécutions ne sont pas versionnés ; les copies de [docs/resultats-maintenance/](resultats-maintenance/) suffisent à vérifier chaque chiffre des tableaux.

- Régénérer le Rapport d'une Exécution (avec son dossier d'Exécution sous le répertoire du banc) : `librarian-bench rapport 20261114-222113-f48045`, puis comparer `report/maintenance.csv` à la copie `20261114-222113-f48045-maintenance.csv`.
- Recalculer l'écart apparié : `uv run python scripts/ecart_apparie.py <dossier de l'Exécution> --a pageindex --b llm-wiki --sortie ecart.json`.
- Relancer une Exécution : `librarian-bench run experiments/maintenance-doc-projet-petite.yaml`, puis `experiments/maintenance-doc-projet-lot.yaml` (modèles locaux servis par Ollama, clé d'API Anthropic pour la maintenance et le Juge).
- Régénérer le corpus et ses Scénarios depuis l'historique git : `uv run python scripts/corpus_depuis_git.py --base v0.2.0 --cible v0.3.0 --scenario maj-lot`, et `--cible d800ca1 --scenario maj-petite` pour la petite mise à jour.
