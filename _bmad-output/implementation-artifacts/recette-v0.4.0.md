# Recette de la v0.4.0 : mesure publiée du coût de maintenance

Pour Anaël, environ 55 minutes. Chaque étape est **acceptée** ou **refusée**, avec un motif court. Une étape refusée bloque la publication jusqu'à correction. Rien n'est poussé, tagué ni publié avant l'étape 11. Version interactive : `recette-v0.4.0.html`, à ouvrir dans un navigateur ; ses réponses restent dans le navigateur, et son bouton « Exporter le compte rendu » les rend en Markdown.

Fichiers à recetter : `docs/resultats-maintenance.md` (la page), `docs/resultats-maintenance/` (copies), section « Coût de maintenance d'un index (v0.4.0) » de `README.md`, entrée `0.4.0` de `CHANGELOG.md`, `_bmad-output/implementation-artifacts/notes-release-v0.4.0.md`.

## 1. Relire la page (10 min)

Lire `docs/resultats-maintenance.md` comme un client : la question, le protocole, les tableaux, le verdict, les limites. Vérifier en particulier que l'hypothèse est attribuée à « un collègue », sans nom, et que la page ne cite que la dépense d'API des Exécutions mesurées (en USD), les coûts par Document étant en EUR.

- [ ] Acceptée · [ ] Refusée — motif :

## 2. Contrôler 10 Questions tirées au hasard (15 min)

Tirage parmi les 40 Questions `validated` de `corpora/doc-projet/questions.yaml`, graine **20261115**, commande lancée à la racine du dépôt :

```sh
PYTHONUTF8=1 uv run python -c "import random, yaml; qs = [q for q in yaml.safe_load(open('corpora/doc-projet/questions.yaml', encoding='utf-8'))['questions'] if q['status'] == 'validated']; print(sorted(q['id'] for q in random.Random(20261115).sample(qs, 10)))"
```

Ids tirés : q-003, q-010, q-017, q-018, q-019, q-041, q-045, q-052, q-059, q-068 (toutes du split test). Pour chacune, ouvrir le Document dans `corpora/doc-projet/docs/` (Questions de base) ou `corpora/doc-projet/scenario/updates/maj-lot/` (Questions liées au Scénario) et vérifier les [critères publiés](../../docs/criteres-validation-questions.md) : réponse unique et trouvée sous les titres cités, question autonome, pas de métadonnée de forme.

| id | Question | Réponse de référence | Ancrage (Document › titres) | Verdict |
| --- | --- | --- | --- | --- |
| q-003 | Quelles sont les trois causes possibles listées dans le champ causes du manifest.json pour un statut completed_with_errors ? | no_ok_answer, error_rate et unjudged | `8-3-statut-completed-with-errors-de-wl-run.md` › Story 8.3 : Statut completed_with_errors de wl run › Réalisé | |
| q-010 | Sur quelle machine l'étude de la story 8.6 sur la mesure d'énergie sous Windows a-t-elle été menée, et quelle est sa limite principale ? | Une seule machine (Ryzen 5 7600) ; un autre matériel Windows sans EMI donnerait un autre mode (cpu_load, tdp_constant), resté estimated. | `8-6-énergie-cpu-mesurée-sous-windows.md` › Story 8.6 : Énergie CPU mesurée sous Windows › Conclusion | |
| q-017 | Quelle est la valeur de weight_dense utilisée dans la pondération min-max de l'hybride ? | 0,5 | `epic-6-context.md` › Epic 6 Context: Architectures à recherche, du RAG naïf au CAG › Requirements & Constraints | |
| q-018 | Combien de Questions au minimum le Jeu d'évaluation de référence du Mini-corpus fictif doit-il contenir ? | Au moins 40 Questions. | `prd.md` › PRD : WaveLibrarian › 4. Fonctionnalités › 4.2 Corpus, ingestion et profilage › FR-8 : Mini-corpus fictif | |
| q-019 | Quelle est la taille maximale du Corpus de base du Mini-corpus fictif et pourquoi ? | Moins de 60 000 tokens, pour que la Baseline contexte long et le CAG s'exécutent sous la règle des 100 000 tokens (FR-16). | `prd.md` › PRD : WaveLibrarian › 4. Fonctionnalités › 4.2 Corpus, ingestion et profilage › FR-8 : Mini-corpus fictif | |
| q-041 | Quelle commande lance les tests unitaires de la Story 9.6 (commande librarian-bench rejuger) ? | uv run pytest -q --tb=short tests/unit/runner/test_story_9_6.py | `9-6-commande-wl-rejuger.md` (ajout de `maj-lot`) › Story 9.6 : commande librarian-bench rejuger › Commande de vérification | |
| q-045 | Quelle est la valeur de la constante JUSTIFICATION_MAX et dans quel fichier est-elle définie ? | JUSTIFICATION_MAX = 200 caractères, dans llm/roles.py (Story 9.2) ; la troncature se fait avec « … ». | `epic-9-context.md` (ajout de `maj-lot`) › Epic 9 Context: Juge calibré et scores de qualité fiables (lot v0.3.0) › Contrats partagés (décidés au départ, à respecter mot pour mot) | |
| q-052 | Combien de verdicts ont été servis par le Cache de la calibration 9.9 lors du rejugement réel du run mini-cpu, et quel en était le coût ? | 47 verdicts sur 72 ont été servis par le Cache ; le coût était de 0,43 USD. | `9-10-rejugement-réel-du-run-mini-cpu-par-opus.md` (ajout de `maj-lot`) › Story 9.10 : rejugement réel du run mini-cpu par Opus › Réalisé | |
| q-059 | Pour le rejugement réel du run mini-cpu par Opus, quelle commande a été lancée, et quelle Story prépare le fichier de calibration qu'elle utilise ? | La commande est librarian-bench rejuger 20261018-115941-a2a512 experiments/mini-cpu.yaml ; le fichier de calibration opus.json est produit par la Story 9.9. | `9-10-rejugement-réel-du-run-mini-cpu-par-opus.md` › Story 9.10 : rejugement réel du run mini-cpu par Opus › Réalisé ; `9-5-juge-unique-calibré-et-opus-juge-principal-des-expériences-l.md` › Story 9.5 : Juge unique calibré et Opus Juge principal des Expériences livrées › Bascule après 9.9 (deux ajouts de `maj-lot`) | |
| q-068 | Quel rôle joue VerdictLu dans la Story 9.3 ? | VerdictLu relit un booléen ancien en yes / no, pour que les verdicts.jsonl et panel.jsonl antérieurs restent lisibles. | `9-3-modalité-sans-objet.md` (ajout de `maj-lot`) › Story 9.3 : Modalité « sans objet » › Réalisé | |

Points à regarder : q-052 n'a pas été soumise au Filtre closed-book de `nemotron-3-nano:4b` (limite écrite dans `corpora/doc-projet/validation.md`) ; q-059 est l'une des 2 Questions `multi_hop` validées (critère 3 : les deux Ancrages sont-ils nécessaires ?).

- [ ] Acceptée · [ ] Refusée — motif (ids en cause) :

## 3. Rejouer le Rapport d'un `run_id` et comparer à la page (5 min)

À la racine du dépôt principal (dossier d'Exécution sous `.librarian-bench/runs/`) :

```sh
uv run librarian-bench rapport 20261114-222113-f48045
git diff --no-index --stat docs/resultats-maintenance/20261114-222113-f48045-maintenance.csv .librarian-bench/runs/20261114-222113-f48045/report/maintenance.csv
git diff --no-index --stat docs/resultats-maintenance/20261114-222113-f48045-pairs.csv .librarian-bench/runs/20261114-222113-f48045/report/pairs.csv
uv run python scripts/ecart_apparie.py .librarian-bench/runs/20261114-222113-f48045 --a pageindex --b llm-wiki --sortie ecart-rejoue.json
git diff --no-index --stat docs/resultats-maintenance/20261114-222113-f48045-ecart-pageindex-llm-wiki.json ecart-rejoue.json
```

À comparer : les trois `diff` sont vides ; dans la section 4 de la page, les colonnes `per_doc_cost_uncached` (0,002068 et 0,002614), `update_cache_hits` (171 et 0) et `after_quality` / IC (0,50 [0,32 ; 0,68], 0,62 [0,44 ; 0,76]) se lisent dans le `maintenance.csv` rejoué ; l'écart −0,12 [−0,29 ; +0,06], n = 34, dans `ecart-rejoue.json` (à supprimer ensuite). Le test `tests/unit/test_publication_v040.py` vérifie déjà chaque cellule contre les copies ; cette étape vérifie que les copies sont fidèles aux Exécutions.

- [ ] Acceptée · [ ] Refusée — motif :

## 4. Recalculer le verdict à la main (5 min)

Depuis les seuls chiffres de la page et la règle de sa section 5 (commit `1fa9c51`) :

- ratio coût hors cache `pageindex` / `llm_wiki` : 0,004668 / 0,007777 et 0,002068 / 0,002614. Au plus 0,5 sur les deux Scénarios ? Au moins 1 sur les deux ?
- bornes de l'écart : basse −0,22 et −0,29 (au moins −0,10 ?), haute +0,33 et +0,06 (sous −0,10 ?).

Attendu : ni confirmée, ni infirmée, donc **non tranchée**.

Vérifier aussi la chronologie de la règle (paragraphe *Une révision de la règle* de la section 5) : `git show -s --format=%cI 1f75a4f 1fa9c51` (attendu 22:15:44 et 22:17:25, +01:00, soit 21:15:44 et 21:17:25 UTC) et `started_at` de `.librarian-bench/runs/20261114-212415-a203f7/manifest.json` (attendu 21:24:17 UTC). Juger si la révision, faite après les résultats du Mini-corpus et qui fait passer le verdict de « confirmée » (première version) à « non tranchée », est acceptable telle que la page l'expose.

- [ ] Acceptée · [ ] Refusée — motif :

## 5. Hits du Cache sur le Poste `update` (3 min)

Colonne `update_cache_hits` des copies : `pageindex` 14 (`maj-petite`) et 171 (`maj-lot`), `llm-wiki` 3 et 0. Le verdict repose sur `per_doc_cost_uncached` (coût sans le Cache), donc ces hits ne faussent pas la comparaison ; ils expliquent seulement l'écart entre coût réel et coût hors cache de `pageindex` (résumés refaits avec des prompts déjà vus). Vérifier que la page le dit (sections 3 et 6).

- [ ] Acceptée · [ ] Refusée — motif :

## 6. Trancher les décisions `proposée` qui touchent la page (5 min)

Dans `_bmad-output/implementation-artifacts/decisions-a-confirmer.md`, passer chaque ligne à `validée` ou `refusée` :

| Story | Décision proposée | Conséquence d'un refus |
| --- | --- | --- |
| 10.5, 10.6 | Réutiliser la calibration du Juge Opus (Mini-corpus) sur le `doc-projet`, limite écrite dans la page. | Pas de publication tant qu'une calibration sur le `doc-projet` (annotation humaine) n'est pas faite ; tous les scores de Qualité seraient à rejuger. |
| 10.1 | Le `doc-projet` est publiable (dépôt déjà public ; chemins et adresses retirés par script). | Retirer `corpora/doc-projet/` et les copies du dépôt public : la page ne serait plus vérifiable par un lecteur. |
| 10.4, 10.5 | `agent_model` d'`agentic` sur `qwen3.5:4b` (règle de Famille). | Relancer les Exécutions avec un autre agent : la ligne `agentic` des tableaux change (verdict inchangé, `agentic` n'y entre pas). |
| 10.4, 10.5 | Fidélité de `llm_wiki` contrôlée par `granite4.2:3b`. | Relancer avec un autre modèle de fidélité : coût et Qualité de `llm_wiki`, donc le verdict, à recalculer. |
| 10.2, 10.5 | `questions.yaml` = Jeu de `maj-lot`, `questions-maj-petite.yaml` dérivé par script. | Refaire le Jeu de `maj-petite` et relancer son Exécution : section 3 et verdict à recalculer. |
| 10.2 | 5 Questions de `maj-petite` écrites par un agent, filtrées et validées comme les autres. | Les retirer : `maj-petite` n'aurait plus de Question liée au Scénario (Fraîcheur non mesurée), section 3 et verdict à recalculer. |
| 10.4 | Split dev du Mini-corpus sans Question de Scénario, Fraîcheur lue sur le `doc-projet`. | Relancer la vérification du Mini-corpus sur un autre split ; la page ne change que dans ses Limites. |
| 10.4, 10.5 | Clé du cache d'index inchangée (inclut le Generator), écart écrit dans les Limites. | Changer la clé et relancer les variantes : sans effet sur les chiffres publiés du `doc-projet`, qui n'a pas de variante. |
| 10.2 | 20 Questions passées de `short` à `free` (notées par le Juge), closed-book relancé. | Les remettre en `short` (correspondance exacte) et rejuger : Qualité des deux Scénarios et verdict à recalculer. |

- [ ] Acceptée · [ ] Refusée — motif (lignes refusées) :

## 7. Chercher soi-même le nom du collègue (2 min)

L'agent ne connaît pas ce nom et ne l'a jamais écrit. Sur tout ce qui sera poussé, après intégration de la branche dans `main` :

```sh
git fetch origin
git log -p origin/main..main | grep -i -n "<nom>"
git log --format="%an %ae %s %b" origin/main..main | grep -i -n "<nom>"
git grep -i -n "<nom>" main
```

Attendu : aucune ligne (essayer aussi le prénom seul et le nom sans accents).

- [ ] Acceptée · [ ] Refusée — motif :

## 8. Régénérer le corpus `doc-projet` depuis git (5 min)

Le corpus `doc-projet` (documentation du banc à `v0.2.0`, Apache-2.0) et ses deux Scénarios sont produits par `scripts/corpus_depuis_git.py`. Le script lit l'historique git sans toucher à l'arbre de travail. Il remplace les chemins locaux par `<chemin-local>` et les adresses électroniques par `<adresse>`. Cette étape vérifie deux choses : le corpus publié se régénère à l'identique, et il ne contient rien de privé. La sortie va dans un dossier voisin du dépôt, à supprimer ensuite.

```sh
PYTHONUTF8=1 uv run python scripts/corpus_depuis_git.py --base v0.2.0 --cible v0.3.0 --scenario maj-lot --sortie ../doc-projet-rejoue
PYTHONUTF8=1 uv run python scripts/corpus_depuis_git.py --base v0.2.0 --cible d800ca1 --scenario maj-petite --sortie ../doc-projet-rejoue
git diff --no-index --stat corpora/doc-projet ../doc-projet-rejoue
grep -r -n -i -E "c:.users|/home/|/Users/|[a-z0-9._-]+@[a-z0-9-]+[.][a-z]{2,}" corpora/doc-projet
```

Attendu :
- Le `diff` ne montre que trois fichiers : `questions.yaml`, `questions-maj-petite.yaml` et `validation.md`. Ils viennent de la story 10.2 et sont donc absents du dossier régénéré. Les Documents, `corpus.yaml` et les Scénarios sont identiques.
- Le `grep` ne rend rien.
- En parcourant deux ou trois Documents, rien d'autre n'est à retirer. Le prénom `anael` n'y paraît que comme nom d'annotateur, déjà public dans `corpora/minicorpus/annotations/`.

Rejoué par Claude le 2026-12-21 sur `main` (04c28cf) : diff et `grep` conformes.

- [ ] Acceptée · [ ] Refusée — motif :

## 9. Rejouer la dérivation du Jeu de `maj-petite` (2 min)

`corpora/doc-projet/questions-maj-petite.yaml` est dérivé du Jeu complet par `scripts/jeu_du_scenario.py` (story 10.2).

```sh
PYTHONUTF8=1 uv run python scripts/jeu_du_scenario.py corpora/doc-projet/questions.yaml corpora/doc-projet/scenario/maj-petite.yaml ../questions-maj-petite-rejoue.yaml
git diff --no-index --stat corpora/doc-projet/questions-maj-petite.yaml ../questions-maj-petite-rejoue.yaml
```

Attendu :
- Le script annonce « 45 Questions sur 85 » et journalise ses ré-ancrages (le titre de niveau 1 du cadrage diffère entre les deux révisions).
- Le `diff` est vide.
- Le fichier rejoué est supprimé ensuite.

Rejoué par Claude le 2026-12-21 : diff vide.

- [ ] Acceptée · [ ] Refusée — motif :

## 10. Correctifs de la 0.4.0 dans les Expériences (2 min)

Les étapes précédentes ne vérifient pas deux correctifs du CHANGELOG : les plafonds de sortie relevés après des troncatures silencieuses, et la borne de coût d'`agentic` exprimée en EUR.

```sh
grep -n -o -E "(summary|compile)_max_tokens: [0-9]+|max_cost_per_question: [{][^}]*[}]" experiments/maintenance-*.yaml
```

Attendu :
- Doc-projet (trois fichiers `maintenance-doc-projet-*.yaml`) : `summary_max_tokens: 1024` et `compile_max_tokens: 32768`.
- Mini-corpus : `summary_max_tokens: 512`, et `compile_max_tokens: 8192`, sauf `maintenance-mini-local.yaml` à 4096.
- Partout : `max_cost_per_question: {amount: "0.05", currency: EUR}`.
- Les commentaires en face des plafonds du doc-projet citent l'Exécution `20261114-212415-a203f7`.

- [ ] Acceptée · [ ] Refusée — motif :

## 11. Accord, puis publication (2 min)

Avant de lancer : remplacer la ligne « Date provisoire » de l'entrée `0.4.0` de `CHANGELOG.md` par la date de recette, commiter, relancer `uv run pytest -q --tb=short tests/unit/test_publication_v040.py`.

Commandes préparées, **à ne lancer qu'après accord** (étapes 1 à 10 acceptées) :

```sh
git push origin main
git tag -a v0.4.0 -m "v0.4.0 : coût de maintenance d'un index documentaire (hypothèse non tranchée)"
git push origin v0.4.0
gh release create v0.4.0 --title "v0.4.0" --verify-tag --notes-file _bmad-output/implementation-artifacts/notes-release-v0.4.0.md
```

Le topic GitHub `status-bench` reste en place (pas de changement de phase).

- [ ] Accord donné le : · [ ] Refus — motif :
