# Story 10.3 : Section Maintenance du Rapport

Statut : ready-for-dev. Non à risque. Epic 10, `planning-artifacts/epics.md` (FR-58). Spec courte de l'orchestrateur, sans relecture séparée.

## But

Section `## Maintenance` de `report.md` et `report/maintenance.csv` : par Configuration, ce que coûte le Poste `update` et ce que la mise à jour fait à la qualité.

## Choix de méthode (notés)

1. **Nombre de Documents changés** : `added + modified + removed` du `CorpusChange` net. Le runner l'écrit dans le dossier d'Exécution, `corpus_change.json`, une entrée par (parser, Palier) : `{"parser": …, "tier": null|n, "added": [...], "modified": [...], "removed": [...]}` (listes triées de `source_path`), écrit au moment où `apres_mise_a_jour` calcule le changement (`runner/execute.py`). Rapport d'une Exécution antérieure sans ce fichier : compte des opérations du Scénario déclaré par type, avec la mention « (compté sur le Scénario) ». Aucun fichier sans Scénario.
2. **Grandeurs du Poste `update`** par Configuration (groupe standard, Palier `all` ; un tableau par Palier si l'Exécution en a) : appels de modèle, tokens d'entrée et de sortie (`gen_ai.usage.*` des spans du Poste), coût réel (même règle que la section Coûts : `real`, possession comprise, fictif à part et jamais additionné), énergie (kWh, méthode affichée comme dans la section Coûts), durée (somme des durées des spans racines du Poste `update`, ou mesure de phase si le runner en a une ; la règle choisie est écrite sous le tableau). Réutiliser `report/couts.py` (`calculer_couts`, `LigneCout`) plutôt que réagréger ; ajouter les tokens à l'agrégat s'ils n'y sont pas, sans changer les colonnes existantes de `costs.csv`.
3. **Par Document changé** : chaque grandeur divisée par le nombre de Documents changés ; **ratio `update` / `indexing`** sur le coût réel et sur les tokens (« — » si `indexing` vaut 0).
4. **`incremental_update: false`** (`ArchCapabilities`, par ex. `agentic`) : ligne marquée « réindexation complète » ; son coût `update` est ce que le runner a mesuré pour le Poste `update` (la réindexation).
5. **Qualité par phase** (`base`, `after_update`), Condition standard, toutes Questions non contaminées notées : Qualité (règle de `scores.qualite`) avec IC bootstrap (graine dérivée comme ailleurs) ; **taux juste, faux, abstention** (piste de la veille) : abstention = Réponse `ok` avec `abstained: true` ; juste = non abstenue et Qualité oui ; faux = non abstenue et Qualité non ; somme 100 % sur les Réponses `ok` notées (une Question `unanswerable` abstenue compte en abstention, sa Qualité reste donnée à part) ; Fraîcheur reprise de `calculer_fraicheur` (pas de recalcul).
6. **Comparaison appariée entre phases** : McNemar (`stats/mcnemar.compare`) sur la Qualité des Questions communes aux deux phases (`stats/appariement.questions_communes`), par Configuration : n commun, b, c, p.

## Sorties

- `report.md` : section `## Maintenance` placée juste après `## Fraîcheur`, avec deux tableaux (coût du Poste `update`, qualité par phase et appariement) et une ligne d'explication par tableau.
- `report/maintenance.csv` : une ligne par Configuration (et par Palier s'il y en a), colonnes stables : `config_id, tier, incremental, docs_changed, docs_changed_source, update_calls, update_input_tokens, update_output_tokens, update_cost_real, update_cost_fake, update_kwh, update_seconds, per_doc_cost_real, per_doc_input_tokens, per_doc_output_tokens, per_doc_kwh, per_doc_seconds, ratio_cost_update_indexing, ratio_tokens_update_indexing, base_quality, base_ci_low, base_ci_high, base_correct, base_wrong, base_abstained, after_quality, after_ci_low, after_ci_high, after_correct, after_wrong, after_abstained, freshness, mcnemar_n, mcnemar_b, mcnemar_c, mcnemar_p`. Décimaux au format de `costs.csv`.
- Sans Scénario : ni section ni fichier, et `report.md` identique octet pour octet à avant la story sur l'Exécution de référence (test).

## Fichiers

`src/librarian_bench/report/section_maintenance.py` (calcul + rendu), `report/generer.py` (appel et CSV), `runner/execute.py` (écriture de `corpus_change.json`), `tests/unit/report/test_report_maintenance.py`. Tests à réaligner : ceux qui figent l'ordre ou la liste des sections et des fichiers du Rapport (`tests/unit/report/test_story_4_11.py`, `4_12`, `4_13`, `tests/e2e/test_sm3.py`, `tests/unit/runner/test_story_9_6.py` s'il liste les fichiers de `report/`).

## Tests (Faux LLM, Mini-corpus et son Scénario `minicorpus-maj-1`)

1. Exécution avec Scénario : section présente, valeurs du Poste `update` égales à celles de la section Coûts, divisions par 3 Documents changés (1 add, 1 modify, 1 delete), ratio `update`/`indexing` ; `maintenance.csv` porte les mêmes valeurs.
2. Taux juste + faux + abstention = 100 % par phase ; McNemar sur les Questions communes ; Fraîcheur égale à la section Fraîcheur.
3. Configuration `incremental_update: false` marquée « réindexation complète ».
4. `corpus_change.json` écrit par le runner ; repli « compté sur le Scénario » sans ce fichier.
5. Sans Scénario : section et CSV absents, `report.md` inchangé octet pour octet.

## Contrats

`contracts.md` §7 (Rapport : section Maintenance, `maintenance.csv`, `corpus_change.json` dans le dossier d'Exécution).
