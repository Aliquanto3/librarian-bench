# Story 10.6 : Mesure publiée et recette, `v0.4.0` (mixte)

Statut : review pour le temps 1 (outils et garde-fous, ci-dessous) ; temps 2 (page, copies, recette) en review (section « Temps 2 » ci-dessous). **À risque (publication)** : spec relue par un agent Opus indépendant avant la rédaction. Epic 10 (FR-60). La page est rédigée et commitée en local ; **push, tag `v0.4.0`, release et toute diffusion attendent la recette d'Anaël** (`attente humaine`).

## Rédacteur

dev-story sur **Opus** (rédaction pour un lecteur client, chiffres à reprendre sans erreur), puis second avis et revue Opus comme une story de code. L'agent ne pousse rien, ne tague rien, n'appelle aucune API.

## Sources autorisées (et seules)

- `_bmad-output/implementation-artifacts/verifications-reelles-2026-11-14-v0.4.0.md` (comptes rendus de 10.4 et 10.5) ;
- les dossiers d'Exécution cités par ce compte rendu, `.librarian-bench/runs/<run_id>/report/` (`report.md`, `maintenance.csv`) : **chaque chiffre de la page se retrouve dans le `maintenance.csv` (ou le `report.md`) du `run_id` cité** ;
- `docs/criteres-validation-questions.md`, `corpora/doc-projet/validation.md`, `corpora/doc-projet/corpus.yaml` et en-têtes des Scénarios ;
- `decisions-a-confirmer.md` pour les choix de méthode à écrire dans le protocole et les limites.

## `docs/resultats-maintenance.md`

Destinée à un lecteur client, en français, sans jargon interne non défini. Sections :
1. **Question et hypothèse** : « la navigation d'index (`pageindex`) coûte bien moins à maintenir qu'un LLM Wiki (`llm_wiki`), à qualité égale » ; références `bm25_only` et `agentic`. L'hypothèse est attribuée à « un collègue » : **aucun nom**.
2. **Protocole** : corpus (Mini-corpus fictif ; `doc-projet` = documentation de LibrarianBench à `v0.2.0`, 25 Documents, licence Apache-2.0, tirée de git par `scripts/corpus_depuis_git.py`) ; Scénarios (`maj-petite` : une modification réelle ; `maj-lot` : `v0.2.0` → `v0.3.0`, 12 ajouts, 21 modifications) ; modèles et leurs rôles ; règle de Famille ; Juge unique Opus et sa calibration (Mini-corpus, kappas de la story 9.9) ; Questions générées, filtrées closed-book, validées par un agent selon des critères publiés (lien), comptes ; plafonds de sortie relevés après la première Exécution (dit honnêtement).
3. **Résultats** : tableau coût par Document changé × Qualité après mise à jour (avec IC) par Architecture et par Scénario, plus Fraîcheur, taux juste / faux / abstention, ratio `update` / `indexing` ; une ligne de lecture sous chaque tableau. Chaque tableau cite son `run_id`.
4. **Verdict** : confirmée, infirmée ou non tranchée, selon la règle ci-dessous, **fixée avant les Exécutions du `doc-projet`** (commit de cette spec) et reprise telle quelle dans la page.
   - *Exécutions principales* : `maintenance-doc-projet-petite` et `maintenance-doc-projet-lot` (Generator `qwen3.5:4b`) ; la variante nemotron est une analyse de sensibilité, qui ne décide pas.
   - *Coût de maintenance par Document changé* : coût **hors cache** du Poste `update` (`api_uncached` du Poste `update` dans `costs.csv`, soit ce que la mise à jour coûterait sans le Cache de réponses), divisé par le nombre de Documents changés ; publié aussi en tokens (entrée + sortie) et en énergie (`per_doc_kwh`). Le bilan de chaque Exécution vérifie et consigne le nombre de hits du Cache sur le Poste `update` ; le coût d'indexation de référence est celui de l'Exécution qui a construit l'index (`petite`), l'Exécution `lot` servant sa phase `base` par le cache d'index.
   - *Écart de Qualité* : `pageindex` − `llm_wiki`, phase `after_update`, Condition standard, sur les Questions communes notées, par bootstrap apparié (`stats/bootstrap.paired_bootstrap`, 95 %, graine `graine_derivee(seed, "pageindex", "llm-wiki", <scenario>)`), calculé par un script versionné (`scripts/ecart_apparie.py`, testé) et écrit dans un fichier versionné ; cité avec `n` commun.
   - *Confirmée* si, sur les deux Scénarios, le coût hors cache par Document de `pageindex` est au plus la moitié de celui de `llm_wiki` **et** la borne basse de l'IC de l'écart de Qualité est au moins −0,10 (non-infériorité à 10 points).
   - *Infirmée* si, sur les deux Scénarios, le coût hors cache par Document de `pageindex` est au moins celui de `llm_wiki`, **ou** si la borne haute de l'IC de l'écart est sous −0,10 (`pageindex` nettement moins bon).
   - *Non tranchée* sinon, en particulier quand l'IC, trop large, ne permet ni la non-infériorité ni l'infériorité : la page le dit avec le `n` et la largeur de l'IC.
   - Effet du Generator : la même règle appliquée à la variante nemotron, rapportée sans changer le verdict.
5. **Limites** : Juge calibré sur le Mini-corpus seulement ; Questions validées par un agent (échantillon contrôlé par l'utilisateur à la recette) ; un seul PC ; taille du corpus (25 Documents, environ 90 000 tokens) et nombre de Questions (IC larges) ; clé de cache d'index dépendante du Generator ; contexte tronqué à 8 000 tokens pour le Critère `faithfulness` ; plafonds de sortie par défaut relevés ; split dev du Mini-corpus sans Question de Scénario ; toute autre limite du compte rendu.
6. **Rejouer** : commandes pour rejouer le Rapport d'un `run_id` et pour régénérer le corpus.

Unités : une seule devise par tableau (USD pour l'API ; le local en énergie, kWh), ratio `update` / `indexing` noté « — » quand l'un des coûts est nul ou quasi nul.

Interdits (contrôlés par un test ou une commande consignée) : nom de personne hors des auteurs du dépôt (le nom du collègue n'apparaît nulle part), chemin local, adresse électronique, **coût de développement** (dépense des agents de développement, prix des sessions : seule la dépense d'API des Exécutions mesurées figure).

## Autres fichiers

- `README.md` : section courte « Coût de maintenance d'un index (v0.4.0) » : trois à cinq lignes, verdict, lien vers la page.
- `CHANGELOG.md` : entrée `0.4.0` (date 2026-11-14 ou date de recette) : corpus `doc-projet`, Jeu, section Maintenance, Expériences, mesure publiée, correctifs.
- `pyproject.toml` : `version = "0.4.0"` (et la version exposée par le paquet si elle est lue ailleurs ; `uv lock` si le verrou porte la version).
- `_bmad-output/implementation-artifacts/recette-v0.4.0.md` : étapes courtes, chacune acceptée ou refusée avec motif, environ 45 minutes, pour Anaël : (1) relire la page ; (2) contrôler 10 Questions tirées au hasard (graine écrite, liste des ids fournie, avec pour chacune question, réponse de référence, Ancrage) du `doc-projet` ; (3) rejouer le Rapport d'un `run_id` (commande exacte) et comparer à la page ; (4) recalculer le verdict à la main depuis les chiffres de la page et la règle ; (5) vérifier dans le bilan qu'aucun hit du Cache ne fausse le coût `update` ; (6) trancher les décisions `proposée` de `decisions-a-confirmer.md` qui touchent la page (liste, avec la conséquence d'un refus pour chacune) ; (7) chercher soi-même, sur tout ce qui sera poussé (`git log -p origin/main..main` et `git grep`), le nom du collègue, que l'agent ne connaît pas et n'a jamais écrit ; (8) accord, puis commandes de publication préparées (push de `main`, `git tag -a v0.4.0`, `gh release create` avec notes, topic GitHub) **à ne lancer qu'après accord**.
- Copies versionnées des chiffres : `docs/resultats-maintenance/<run_id>-maintenance.csv` et `-pairs.csv` (et le fichier de l'écart apparié) pour chaque Exécution citée, afin qu'un lecteur sans `.librarian-bench/` puisse vérifier ; la page renvoie à ces fichiers.
- Test : `tests/unit/test_publication_v040.py` (ou dossier existant) : la page, le README, le CHANGELOG, les notes de release préparées et `corpora/doc-projet/` ne contiennent ni chemin local (motif de 10.1), ni adresse électronique, ni montant de dépense de développement (mots « session », « agent de développement », « Claude Code » suivis d'un montant) ; chaque cellule chiffrée des tableaux de la page se retrouve, après arrondi, dans les copies versionnées des CSV (test qui lit les fichiers de `docs/resultats-maintenance/`) ; la version de `pyproject.toml` vaut `0.4.0`.

## Temps 1 (outils et garde-fous)

status: review

- `scripts/ecart_apparie.py <run_dir> --a pageindex --b llm-wiki [--phase after_update] [--tier N] [--sortie f.json]` : écart a − b de Qualité (vecteurs de la section Maintenance : Condition standard, Questions non contaminées, Réponses `ok` notées) sur les Questions communes, `paired_bootstrap` à 95 %, `stats.resamples` de l'Expérience, graine `graine_derivee(seed, a, b, scenario_id)`. JSON à clés triées : `run_id`, `experiment_id`, `scenario_id`, `a`, `b`, `condition`, `phase`, `tier`, `n_common`, `quality_a`, `quality_b`, `diff`, `ci_low`, `ci_high`, `p_value`, `confidence`, `n_resamples`, `seed`, `questions`. Code 2 : Configuration inconnue, Palier absent ou ambigu, Expérience sans Scénario, aucune Question commune, Exécution illisible.
- Coût hors cache : dans `maintenance.csv` (pas de script à part, le Rapport rejoué le redonne), quatre colonnes ajoutées en fin : `update_cost_uncached`, `per_doc_cost_uncached`, `update_cache_hits`, `indexing_cost_uncached`. Coût = `api_uncached` de `costs.py` (sans possession, Faux LLM exclu, converti en EUR comme `costs.csv`) ; hits = spans `update` à `wl.llm_cache_hit` vrai, hors reprises. `report.md` inchangé.
- Tests : `tests/unit/report/test_story_10_6.py` (Faux LLM, Mini-corpus, `minicorpus-maj-1`), `tests/unit/test_publication_v040.py` (version, fuites, chiffres de la page dans `docs/resultats-maintenance/` ; saute tant que la page et les copies manquent).
- Version `0.4.0` (`pyproject.toml`, `uv.lock`), entrée `0.4.0` provisoire du `CHANGELOG.md`.
- Report au temps 2 : la page affiche en USD ; `maintenance.csv` donne l'EUR converti (taux de l'Expérience) : la page cite l'EUR ou documente la conversion, et le test des chiffres compare aux valeurs versionnées.

## Temps 2 (page, README, CHANGELOG, recette, notes de release)

status: review

- `docs/resultats-maintenance.md` : sections 1 à 7 (question, protocole, résultats `maj-petite` puis `maj-lot`, verdict, limites, rejouer). Chaque section à tableau chiffré cite un seul `run_id` (`20261114-215408-0aa50d`, `20261114-222113-f48045`) ; aucun `run_id` du Mini-corpus (pas de copies versionnées). Coûts par Document en EUR (devise de `maintenance.csv`) ; dépense d'API en USD (1,92 et 4,63 ; lot 12,21) en prose, sourcée par les traces du compte rendu, hors tableau. Ratios `pageindex` / `llm_wiki` (0,60, 0,79) et largeurs d'IC (0,56, 0,35) calculés, en prose seulement. Séparateur de milliers des tableaux : espace fine insécable (U+202F), retirée par le test.
- Verdict : **non tranchée**, règle reprise du commit `1fa9c51` ; constat annexe `bm25` ; variante nemotron du `doc-projet` non lancée (budget), effet du Generator vu sur le Mini-corpus seulement.
- `README.md` (section « Coût de maintenance d'un index (v0.4.0) »), `CHANGELOG.md` (résultats de l'entrée `0.4.0` ; la date provisoire reste, à remplacer à la recette, étape 8).
- `recette-v0.4.0.md` : 8 étapes, environ 45 min ; 10 Questions tirées par `random.Random(20261115).sample` sur les 40 `validated` (q-003, q-010, q-017, q-018, q-019, q-041, q-045, q-052, q-059, q-068) ; 9 décisions `proposée` avec conséquence d'un refus ; commandes de publication préparées, non lancées.
- `notes-release-v0.4.0.md` : notes de la release, contrôlées par `tests/unit/test_publication_v040.py` (fuites, et verdict identique à celui du titre `## 5. Verdict : …` de la page, nouveau test `test_notes_de_release_et_recette_existent_avec_la_page`).
- Rien n'est poussé, tagué ni publié (`attente humaine`).

## Revue

### Passe 1 (2026-11-14, SHA revu fb2f83f, CI absente)

Branche à jour de `main` (5f3e119), pas de CI de branche (`.github/workflows` absent) : tests ciblés `tests/unit/report`, `tests/unit/test_publication_v040.py`, `tests/unit/corpus` (384 passés, 3 sautés), ruff, pyright, contrôle rapide.

- Important · high · second avis 1 · corrigé : les contrôles des chiffres et des `run_id` sautaient aussi quand la page existait sans copies. Ils ne sautent plus que si la page manque ; une copie absente fait échouer le test.
- Important · medium · second avis 4 · corrigé : chaque cellule était cherchée dans toutes les valeurs de tous les CSV, donc une coïncidence suffisait. Les cellules de chaque section `## ` ne sont plus cherchées que dans les copies `<run_id>-*` des `run_id` cités par cette section ; une section qui a un tableau chiffré sans `run_id` échoue ; un `run_id` écrit dans une cellule n'est plus lu comme un nombre. Contrainte de rédaction pour le temps 2.
- Important · medium · second avis 2 · corrigé : `MOTIF_DEPENSE_DEV` reconnaît aussi la forme « montant puis mot-clé », ainsi que `US$`, `$US`, `CA$` et `CAD` (sondes ajoutées).
- Nit · low · second avis 3 · corrigé : ajout de `MOTIF_CHEMIN_LOCAL_EN_PLUS` (`/mnt/<x>/Users|home/`, UNC `\serveur\partage`), propre au test de publication. Le motif partagé de `corpus_depuis_git.py` n'a pas changé, donc le corpus livré reste identique.
- Nit · low · second avis 5 · corrigé : la confiance de l'écart apparié vient maintenant de `stats.confidence` de l'Expérience.
- Nit · low · second avis 6 · corrigé : `ValueError` sort aussi avec le code 2.
- Nit · low · second avis 7 · corrigé : l'oracle de `test_ecart_egal_au_bootstrap_apparie…` est rebâti depuis `scores.qualite` et `verdicts_oui_non`, sans passer par `qualite_par_question`.
- Complexité : 0 constat. `_traces` ne fait qu'un passage sur `traces.jsonl` ; les copies sont lues une fois par section.

### Temps 2, passe 1 (2026-11-15, SHA revu b1b2665, CI absente : branche non poussée, consigne de la story)

Branche déjà sur `main` (9ea5b51), pas de rebase nécessaire. Chiffres recoupés sur les copies, `traces.jsonl`, les manifestes et `experiment.resolved.yaml` des Exécutions.

- Important · high · second avis 1 · rejeté sur le fond (horodatages UTC : `1fa9c51` à 21:17:25, première Exécution du `doc-projet` à 21:24:17), corrigé sur la forme : paragraphe « Une révision de la règle » (horodatages, commandes de vérification, révision faite après les résultats du Mini-corpus, dernière Exécution finie à 21:14:25 UTC ; la première version aurait conclu « confirmée », avec ses deux défauts) ; contrôle ajouté à l'étape 4 de la recette.
- Important · medium · second avis 2 · corrigé : « hors cache » dans l'en-bref et le README, coût réel cité (−57 % et −90 %), motif du choix du hors cache.
- Important · medium · second avis 3 et 10 · corrigé : 80 Questions de Haiku et 5 (q-081 à q-085) de l'agent de développement, `origin: claude-code-dev-agent` expliqué ; `questions.yaml` inchangé.
- Important · medium · second avis 4 · corrigé : maxima vérifiés dans les traces (16 419 / 32 768 et 822 / 1 024 pour `maj-lot`, 15 290 et 880 pour `maj-petite`), ajoutés à la page et au compte rendu.
- Important · medium · second avis 5 · corrigé : « meilleur point estimé », p de McNemar donnés (0,125 et 0,51 contre `llm_wiki`, 0,51 et 0,12 contre `pageindex`), aussi dans README, CHANGELOG et notes.
- Important · medium · second avis 6 · corrigé : « désavantage estimé, non établi ».
- Important · medium · second avis 7 · corrigé : limite « Generator local de 4B » ajoutée, puce « Choix de méthode à confirmer » retirée (les décisions sont à l'étape 6 de la recette).
- Nit · low · second avis 8 · corrigé : 1 USD = 0,8938 EUR (BCE, 13 octobre 2026), lu dans `experiment.resolved.yaml`.
- Nit · low · second avis 9 · corrigé : chemin `corpora/doc-projet/validation.md` ; tirage relancé, mêmes 10 ids.
- Important · medium · reviewer · corrigé : la Qualité était définie comme « justes et complètes » ; elle ne compte que la justesse (ou l'abstention correcte d'une Question sans réponse), `scores.qualite`.
- Important · medium · reviewer · corrigé : le coût réel comprend la possession du PC local (électricité, amortissement), ce qui explique pourquoi le coût réel de `llm_wiki` dépasse son coût hors cache ; la page ne le disait pas.
- Important · medium · reviewer · corrigé : « [l'effet du Generator] ne modifie pas le verdict » n'était pas mesuré sur le `doc-projet` ; remplacé par ce que dit la règle et ce qu'on ignore.
- Nit · low · reviewer · corrigé : calibration avec un seul annotateur humain, kappa de justesse sur 12 items seulement.
- Nit · low · reviewer · corrigé : le `run_id` de l'Exécution écartée n'est pas cité dans la page (le test exige des copies pour tout `run_id` cité) ; il figure dans la recette.
- Complexité : 0 constat (documentation seule, aucun code modifié).
