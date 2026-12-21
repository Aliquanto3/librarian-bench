# Story 11.1 : Lecteur OCRia-nano via LiteParse

Statut : temps 1 revu (lecteur, installation, préflight, test réel) ; temps 2 revu (garde de licence sur Parser, Rapport, paquet d'annotation), 2 passes, à intégrer après le temps 1. **À risque (licence du modèle, publication).** Epic 11 (FR-61, FR-62). Spec de référence : `epics.md`, story 11.1, et `sprint-change-proposal-2026-12-20.md` §4.5, §6 et §7. Jusqu'au temps 2, aucune Expérience livrée ne nomme `ocria_nano`.

## Temps 1

status: review

Choix tranchés :
- **Appel par l'API Python de LiteParse**, dans le processus, et non par `lit` en sous-processus. LiteParse 2.26.0 expose `LiteParse.screenshot` et `LiteParse.parse` sur des octets. On évite ainsi environ 0,8 s de lancement par appel, et le temps CPU de l'OCR reste compté dans le processus du banc (story 11.3). Le choix est consigné en tête de `components/parsers/ocria_nano.py`.
- **OCR forcé** : LiteParse n'a pas d'option pour forcer l'OCR. Il n'OCRise que les pages sans couche texte (vérifié : 0 élément OCR sur `affiche-regate.pdf`). Chaque page est donc rendue en PNG à 200 dpi par `screenshot`, puis cette image est lue par OCRia-nano. Une page rendue uniforme n'est pas soumise à l'OCR. pypdfium2 compte les pages et lève `ValueError` sur un PDF illisible.
- **Dossier du modèle** : `<LIBRARIAN_BENCH_HOME>/modeles/liteparse/`, donné à LiteParse par `LITEPARSE_MODEL_DIR`. Cette variable n'est pas documentée, mais on la trouve dans le module natif et elle a été vérifiée : `lit models list` et `pull` la suivent, et le test réel s'assure que l'ONNX Runtime chargé est celui de ce dossier. LiteParse y range le paquet dans `ocria-nano/`. `LITEPARSE_MODEL_DIR` et `CUDA_VISIBLE_DEVICES=""` sont posées le temps de chaque appel, puis restaurées.
- **Source des empreintes** : le manifeste que LiteParse 2.26.0 embarque dans son module natif. Il donne le SHA-256 de chaque fichier du modèle et d'ONNX Runtime par plateforme, et les empreintes du modèle sont identiques dans les roues win_amd64, manylinux x86_64 et aarch64, et macosx arm64. Elles sont recoupées avec les fichiers installés sur le poste : les 21 fichiers du modèle et ONNX Runtime pour Windows x86_64. `LICENSE`, absent du manifeste, est relevé sur le poste. `manifest.json`, écrit par LiteParse, est contrôlé par son contenu. Les empreintes d'ONNX Runtime hors Windows ne sont pas recoupées sur un poste. Pas de build d'ONNX Runtime 1.31.1 pour macOS x86_64 ni Windows arm64 dans `lecteurs.yaml` : plateforme refusée (code 2).
- **Préflight** : `runner/lecteurs.py`, appelé par `run` après la validation et le contrôle du Gel, avant le préflight des modèles. Il est piloté par les données de `lecteurs.yaml` : extra à la version exacte, puis fichiers.
- **Garde git** : `corpus/garde_licence.verifier_hors_suivi_git`. Elle reprend `_depot_englobant` et `_git` de `declare.py`, sans modifier ce dernier. git est lancé depuis le plus proche dossier existant, et le chemin peut ne pas exister encore.
- **Codes de `installer --lecteur`** : 0 prêt, 1 téléchargement ou empreinte, 2 lecteur, plateforme ou garde git, 4 extra absent.

Fichiers : `components/parsers/ocria_nano.py`, `config/lecteurs.py`, `defaults/lecteurs.yaml` (inclus dans la roue, vérifié par `uv build`), `corpus/garde_licence.py`, `runner/lecteurs.py`, `runner/installer.py`, `cli.py` (`registre`, `run`, `installer --lecteur`), `registry.py` (`ComponentInfo.licence_sortie`), extra `liteparse` et contrat `import-linter` « liteparse confiné au lecteur ocria_nano » dans `pyproject.toml`, `uv.lock`, `docs/lecteurs.md`, ainsi que `contracts.md` (§2, §5, §8) et `ARCHITECTURE-SPINE.md` (AD-1).

Tests :
- `tests/unit/components/test_ocria_nano.py` : faux moteur, `version` et clé d'index, `params` refusés, préflight en code 4 (extra absent ou d'une autre version, modèle absent, empreintes fausses), `registre`, `ecarts`, `installer` (écart, fichier absent, extra, lecteur inconnu, dépôt non ignoré puis ignoré, `lecteurs.yaml` intact).
- `tests/unit/corpus/test_garde_licence.py`.
- `tests/real/test_real_ocria_nano.py` (`real_local`).

Réalignements : `tests/unit/runner/test_installer.py`, dont la fausse Configuration reçoit `parser`, et `tests/unit/test_garde_fous.py`, qui compte désormais 6 contrats `import-linter`.

Vérifications : suite complète 1 632 tests passés, 1 échec, le compte de contrats, réaligné puis repassé ; `ruff`, `pyright`, `lint-imports` et contrôle rapide au vert ; test réel passé (ratio 1,000, seuil 0,95), modèle installé hors ligne dans `.librarian-bench/` (ignoré) par `lit models pull --from` puis vérifié par `librarian-bench installer --lecteur ocria_nano` (« déjà installé », 23 fichiers vérifiés).

Reports (hors temps 1) :
- Préflight des lecteurs dans `calibrer`, `corpus profiler --parser` et `rapport` : seul `run` le fait au temps 1. Ailleurs, un modèle absent donne au parsing une erreur qui contient la commande `installer`.
- `--depuis <dossier>` pour `installer` (installation hors ligne par `lit models pull --from`) : non fait. Il servirait en air-gap.

## Temps 2

status: review

Choix tranchés :
- **Garde par Parser** (`corpus/garde_licence.py`) : `licences_parser` (classe, nom simple ou composite, `auto` = Parsers par défaut de tous les formats), `garder_parser(parser, bench_home)` sur `LIBRARIAN_BENCH_HOME`, `garder_sortie(parser, chemin)` pour un `--sortie`, `licences_configurations` et `garder_experience` pour les Configurations d'une ou plusieurs Expériences. Toutes passent par `verifier_hors_suivi_git` (logique fail-closed du temps 1). Un Parser sans `licence_sortie` ne lance pas git (testé : PATH vidé dans un dépôt non ignoré, `pdf_text` accepté).
- **Dossier qui n'existe pas encore** : `git check-ignore` ne fait correspondre un motif réservé aux dossiers (`etat/`, comme `.librarian-bench/` du `.gitignore`) qu'à un chemin existant ou terminé par `/`. `verifier_hors_suivi_git` reçoit donc un mot-clé `dossier` (défaut `False`, signature compatible avec `installer --lecteur`) : `LIBRARIAN_BENCH_HOME` et `corpus profiler --sortie` sont passés à git avec une barre finale. Sans cela, un premier `run` dans un clone neuf, sans `.librarian-bench/` encore créé, serait refusé.
- **`instancier_parser(parser, *, bench_home=None)`** dans `corpus/ingest.py` : garde puis `cls(cls.Params(), None)`. Elle remplace les deux instanciations directes (`ingest`, `corpus/scenario._parser`) ; `git grep "Params(), None" src/` ne trouve plus que la sienne. `appliquer`, `appliquer_fichier` et `corpus_apres` reçoivent `bench_home` (défaut `dossier_home()`), passé par le runner, la reprise, `calibrer` et le Rapport.
- **`ingest`** passe la garde sur chaque Parser résolu (`parsers_par_format`) avant de lire le cache : testé avec un cache vide et un cache déjà rempli, rien n'est créé.
- **Point d'appel dans `run`** : dans le bloc de la validation (code 2), avant `load_questions`, le préflight des lecteurs et celui des modèles. **Reprise** : même appel, sur l'Expérience demandée et sur l'Expérience figée de l'Exécution reprise (`experiment.resolved.yaml`, Parsers déjà résolus par `resolve_parsers` au départ). `rejuger` : Expérience et source. `calibrer` : Expérience, Exécution annotée et `--sortie`, avant le préflight. `rapport` : dans `generer_rapport` (donc aussi pour le Rapport enchaîné par `run` et `rejuger`), avant la lecture du Corpus et `mkdir report/`. `corpus profiler` : `--sortie` (dossier) puis `LIBRARIAN_BENCH_HOME` par `ingest`, avant tout parsing. `corpus paliers` : garde avant le test de la clé `tiers`, pour refuser même un Corpus sans Paliers.
- **Résolution des Parsers d'une Exécution existante** : `experiment.resolved.yaml` porte déjà les noms résolus (`create_run_dir` refuse `auto`). Pour une Expérience non résolue (`run`, `calibrer`), `parser: auto` est résolu par `parsers_par_format` sur les formats du Corpus seulement si un Parser par défaut est restreint (aucun aujourd'hui) : sinon le Corpus n'est pas lu, et l'ordre des erreurs des Expériences existantes ne change pas.
- **Ce que le Rapport masque** : le Rapport n'imprime aujourd'hui ni Réponse, ni Passage, ni justification, ni prompt (vérifié section par section). Les seuls textes qui peuvent venir d'une Configuration sont la raison d'inapplicabilité (`applicability.json`, écrite par l'Architecture) et le message d'erreur d'une lecture du Corpus par le résolveur d'Ancrages. Pour une Configuration restreinte, la première devient « masqué (sortie sous licence restreinte) » (clés `ocr`, `ocr@<palier>`, `ocr@after_update`) et la seconde se réduit au nom de l'exception (catégorie). L'en-tête porte une ligne par licence distincte, puis « Configurations concernées : … », qui dit ce qui est masqué. Les CSV ne portent que des identifiants et des nombres.
- **Portée du refus d'`annotations exporter`** : l'export entier est refusé (code 2, `ConfigError` de `exporter_paquet`) dès qu'une Configuration de l'Exécution a un Parser restreint, en nommant chaque Configuration avec son Parser et sa licence, avant toute écriture. La commande n'a pas d'option pour choisir des Configurations : exporter les autres demanderait d'en créer une, hors périmètre. `--depuis` n'est pas touché, puisqu'un paquet source ne peut plus contenir ces sorties.

Fichiers : `corpus/garde_licence.py`, `corpus/ingest.py`, `corpus/scenario.py`, `report/generer.py`, `report/ancrages.py`, `report/paquet.py`, `runner/execute.py`, `runner/resume.py`, `runner/calibrer.py`, `cli.py` ; `contracts.md` (§2, §5, §7, §8), `ARCHITECTURE-SPINE.md` (AD-19), `docs/lecteurs.md`.

Tests :
- `tests/unit/corpus/test_garde_licence.py` (étendu) : `licences_parser`, `garder_parser` (non ignoré : message exact avec chemin et licence ; ignoré avec fichier suivi ; ignoré sans fichier suivi, même inexistant ; hors dépôt), aucun appel à git sans licence, `garder_sortie`, `instancier_parser`, `ingest` refusé avec un cache vide ou plein sans rien créer, `pdf_text` inchangé dans un dépôt, `garder_experience` sans lecture du Corpus pour `auto`.
- `tests/unit/report/test_story_11_1.py` : Exécution au Faux LLM (`ocr` sur `ocria_nano` au faux moteur qui rend une sentinelle, `num` sur `auto`) sur les 4 PDF du Mini-corpus. En-tête exact, sentinelle absente de tous les fichiers de `report/` (lecture binaire) mais présente dans le cache de parsing, raison d'inapplicabilité masquée pour `ocr` seulement, `annotations exporter` en code 2 qui nomme `ocr` et pas `num`. Puis `LIBRARIAN_BENCH_HOME` passé dans un dépôt non ignoré : `run`, `run --reprendre`, `rejuger`, `rapport`, `calibrer`, `corpus profiler --parser`, `corpus paliers --parser` et `annotations exporter` en code 2, sans « Préflight », sans aucun fichier créé ; `LIBRARIAN_BENCH_HOME` ignoré accepté ; `corpus profiler --sortie` et `calibrer --sortie` dans un dépôt refusés sans fichier écrit.

Vérifications : suite complète, 1 649 passés, 1 échec, 10 désélectionnés. L'échec venait de `test_cli_experience_valide` : son registre isolé n'enregistre pas le Parser par défaut `html`, et `licences_parser("auto")` le cherchait. Corrigé (`auto` ne retient que les défauts enregistrés), puis `tests/unit/config`, `test_registry`, `test_garde_fous`, `test_ocria_nano`, `test_garde_licence` et `test_story_11_1` repassés au vert. `ruff check`, `ruff format --check`, `pyright`, `lint-imports` (6 contrats) et contrôle rapide au vert. Vérifications sous Windows seulement, sans WSL ni CI de branche. Test `real_local` non relancé : `ocria_nano.py` n'est pas modifié.

Écarts :
- `verifier_hors_suivi_git` reçoit un mot-clé facultatif `dossier` : les appels positionnels existants restent valides (`installer --lecteur`).
- La résolution de `parser: auto` pour la garde ne lit le Corpus que si un Parser par défaut est restreint (voir plus haut) : même résultat que `parsers_par_format`, sans changer l'ordre des erreurs existantes.
- Les commandes `questions controler` et `questions generer` ingèrent toujours en `auto` : elles passent par la garde d'`ingest`, sans garde propre. `rapport --exporter-front --vers` écrit une liste de Configurations, sans texte dérivé : pas de garde.
- Le masquage des erreurs du résolveur d'Ancrages n'a pas de test dédié (le cas demande une erreur de lecture du Corpus pendant le Rapport) ; il est couvert par relecture.

Reports (hors temps 2) :
- Garde de publication des fichiers suivis par git (avant chaque commit de l'epic) : story 11.3, temps 2.
- Choix des Configurations à exporter dans `annotations exporter` : non demandé.

## Revue

### Passe 1 (2026-12-21, SHA revu 53b17ee, CI absente)

Base `main` 04c28cf à jour, sans rebase. Pas de CI de branche : vérifications locales, sous Windows seulement. Faits établis par essai, sans réseau. (a) Avec `HTTPS_PROXY`/`HTTP_PROXY` pointés sur `http://127.0.0.1:9`, `liteparse.models.pull` échoue (`RuntimeError … error sending request`) : le client natif (reqwest) suit le proxy. (b) Un paquet privé de `rec_latin.onnx` ne déclenche aucun téléchargement au parsing : LiteParse lève une `ParseError` (« ocria-nano model files: missing … »), que `lire_pages` traduisait en `ValueError`. (c) Le modèle complet passe derrière le proxy fermé.

| # | Étiquette | Sév. | Source | Constat | Suite |
|---|---|---|---|---|---|
| 1 | Important | medium | second avis 1 | `disable_socket` ne couvre pas le client HTTP natif de LiteParse : le test réel ne prouvait pas NFR-1 | Corrigé. Le test réel pose un proxy fermé (`HTTPS_PROXY`, `HTTP_PROXY`, `ALL_PROXY`, minuscules comprises, `NO_PROXY` retiré) pendant le parsing ; l'efficacité de ce blocage a été vérifiée par l'essai (a) |
| 2 | Important | medium | second avis 2 et 3, précisé | Au parsing, seul `is_dir()` était contrôlé. LiteParse ne télécharge rien (essai b), mais un modèle partiel donnait une `ValueError` par page. `ingest` ignore alors chaque Document comme « illisible » : hors de `run`, le Corpus se vidait en silence | Corrigé. `MoteurLiteParse` contrôle `ecarts` (présence et SHA-256) avant tout import de LiteParse et lève `LibrarianBenchError` avec la commande `installer`. Test `test_moteur_reel_refuse_un_modele_partiel_avant_liteparse` |
| 3 | — | — | second avis 3 | `ingest` n'attrape pas une exception native autre que `ParseError` | Rejeté. Une panne du moteur n'est pas un PDF illisible (AD-5) : arrêter le run est le bon comportement. Le cas réel (modèle partiel) est traité par le n° 2 |
| 4 | Nit | low | second avis 4 | `manifest.json` en écart jamais supprimé, alors que le message dit « fichier supprimé » | Corrigé (`installer_lecteur` le supprime aussi) |
| 5 | Nit | low | second avis 5 | `screenshot` par page rouvre le PDF | Rejeté. PDFium charge l'xref sans les pages, donc chaque ouverture coûte peu ; le rendu page par page borne la mémoire à une image. Complexité : 1 constat, sans impact réel |
| 6 | Nit | low | second avis 6 | Une page sans image rendue donnait du texte vide, sans erreur | Corrigé (`ValueError` « page non rendue ») ; la page uniforme reste vide, comme documenté |
| 7 | Nit | low | second avis 7, écart dev-story | Pillow non déclaré | Rejeté pour le temps 1. `epics.md` (Dépendances) place sa déclaration au groupe `dev` dans 11.3 temps 1. Le test réel fait `importorskip("PIL")`, et Pillow est transitif par fpdf2 |
| 8 | Nit | low | second avis 8 | `lecteurs.yaml` lu à l'import du module | Rejeté. Le fichier est livré et figé, et un paquet corrompu doit échouer bruyamment |
| 9 | Nit | low | second avis 9 | `lit models pull` sans délai maximal | Reporté (non bloquant : commande interactive, interruptible) |
| 10 | Nit | low | second avis 10, écart dev-story | Le préflight des lecteurs n'est fait que dans `run` | Accepté : la spec ne l'exige que pour `run`. Ailleurs, le n° 2 garantit désormais une erreur explicite, jamais un Corpus vidé |
| 11 | Nit | — | écarts dev-story | macOS x86_64 et Windows arm64 refusés (code 2) ; empreintes d'ONNX Runtime hors Windows non recoupées ; `LITEPARSE_MODEL_DIR` non documentée ; OCR forcé par rendu PNG | Acceptés. Le refus suit le manifeste de LiteParse (« has no ONNX Runtime build »), et le test réel vérifie que l'ONNX Runtime chargé est celui du dossier. Recoupement Linux/macOS : à faire sur un poste ou en CI (11.3) |

Vérifications : test réel relancé deux fois (ratio 1,000, aucun texte affiché), la seconde derrière le proxy fermé. `git ls-files` : rien sous `.librarian-bench/`, aucun fichier de modèle, `.librarian-bench/` ignoré (`.gitignore:20`). Tests ciblés (43) au vert ; `ruff check`, `ruff format --check`, `pyright` et `lint-imports` (6 contrats) au vert. Suite complète : 1 634 passés, 10 désélectionnés. Une passe 2 est due pour relire les correctifs n° 1, 2, 4 et 6.

### Passe 2 (2026-12-21, SHA revu df8c62b, CI absente)

Périmètre : correctifs de la passe 1 (`git diff 53b17ee..df8c62b`). Base `main` 04c28cf à jour, sans rebase. Pas de CI de branche : vérifications locales sous Windows.

| # | Étiquette | Sév. | Source | Constat | Suite |
|---|---|---|---|---|---|
| 1 | — | — | revue | Proxy fermé du test réel : posé par `monkeypatch` (restauré au démontage, même en échec), avant la construction de `MoteurLiteParse` et l'import de LiteParse (tous deux dans `parse`), actif pendant tout l'appel ; `_environnement` du Parser ne touche pas aux variables de proxy. Le texte extrait n'apparaît dans aucune assertion ni message (`doc` supprimé avant l'assertion du ratio ; `--showlocals` absent de `addopts`) | Vérifié, sans constat |
| 2 | — | — | revue | Contrôle `ecarts` dans `MoteurLiteParse` : une fois par instance, et `ingest` crée une instance par Parser et par appel. Mesure : 0,11 s de CPU pour 95 Mo, à côté du chargement du modèle (à compter en 11.3). Le faux moteur n'est pas touché (`creer_moteur` remplacé). `LibrarianBenchError` n'hérite pas de `ValueError` : `ingest` ne l'avale pas. Même source d'empreintes que le préflight (`ecarts`, `lecteurs.yaml`), même commande proposée | Vérifié, sans constat |
| 3 | Nit | low | revue | Une `OSError` levée au hachage (fichier du modèle illisible) dans `MoteurLiteParse.__init__` serait attrapée par `ingest` comme « Document illisible » à chaque Document. Cas improbable (permissions) | Non corrigé (non bloquant) |
| 4 | Nit | low | revue | `test_moteur_reel_refuse_un_modele_partiel_avant_liteparse` échouerait sur une plateforme absente de `lecteurs.yaml` (macOS x86_64) : `ecarts` y lève une `ConfigError` sans « installer --lecteur » | Non corrigé (pas de CI, plateformes refusées par décision de la passe 1, n° 11) |
| 5 | Nit | low | revue | Suppression de `manifest.json` en écart non couverte par un test unitaire ; un `manifest.json` illisible (JSON invalide, `obtenu` à `None`) n'est pas supprimé, mais sera réécrit par le prochain `installer` | Non corrigé (non bloquant) |
| 6 | — | — | revue | Page non rendue en `ValueError` : une page réellement blanche garde son Ancrage sans Block. Essai réel (PDF de 2 pages blanches, modèle installé) : 2 Ancrages, 0 Block, aucune erreur | Vérifié, sans constat |

Vérifications : tests ciblés (43) au vert ; test réel `-m real_local` au vert ; `ruff check`, `ruff format --check`, `pyright`, `lint-imports` (6 contrats) au vert. Aucun code modifié. Aucun constat Important : pas de passe 3.

### Temps 2, passe 1 (2026-12-21, SHA revu 9274f58, CI absente)

Périmètre : `git diff a6348df..9274f58`. Base `main` 04c28cf à jour, sans rebase. Pas de CI de branche : vérifications locales sous Windows. Spec : `epics.md` (branche `planif/epic-11`), règle « Licence d'OCRia-nano », FR-62, deux derniers critères de la story 11.1.

| # | Étiquette | Sév. | Source | Constat | Suite |
|---|---|---|---|---|---|
| 1 | Important | medium | second avis 1 | `calibrer --sortie` ne gardait que `calibration.json`, alors que `runner/calibrer.py` écrit à côté `<nom>_verdicts.jsonl` (justifications des Juges, sortie dérivée au sens de la règle). Reproduit par la CLI : `.gitignore` limité à `out/calibration.json`, la garde passait et la calibration continuait | Corrigé. `cli.calibrer` garde aussi `fichier_verdicts(sortie)`. Test `test_calibrer_sortie_garde_aussi_le_fichier_de_verdicts` (échouait avant le correctif) ; `contracts.md` (§8, `run` et `calibrer`) et `docs/lecteurs.md` précisés |
| 2 | — | medium | second avis 2 | `annotations exporter --depuis` ne passe pas par `refuser_restreintes` | Rejeté. Le paquet ne porte ni `run_id` ni `config_id` : sa provenance n'est pas vérifiable. Un paquet contenant ces sorties ne peut venir que d'`exporter_paquet`, qui les refuse depuis ce temps 2 ; `ocria_nano` n'a existé avant la garde que sur la branche non fusionnée du temps 1 |
| 3 | — | low | second avis 3 | `rapport --exporter-front --vers` sans garde | Rejeté. `report/export.py` n'écrit que des identifiants de Configuration, des noms de composants et des `params`, aucun texte issu d'un lecteur. `generer_rapport`, appelé avant, est gardé |
| 4 | Nit | low | second avis 4 | `garder_sortie(..., dossier=True)` sur un `--sortie` existant qui est un fichier : possible faux refus | Non corrigé. Il refuse à tort, il n'accepte jamais à tort, et `mkdir` échouerait de toute façon sur un fichier |
| 5 | — | — | second avis 5 | Plus d'instanciation directe ; garde d'`ingest` avant le cache ; commandes gardées avant toute écriture ou tout appel ; sentinelle absente de `report/` | Confirmé. `git grep` : `instancier_parser` est le seul `Params(), None` de `src/`. Toutes les entrées d'`ingest`, `corpus_apres` et `appliquer_fichier` sont relues |
| 6 | — | — | revue | Mot-clé `dossier` de `verifier_hors_suivi_git` : peut-il faire accepter à tort ? | Vérifié, sans constat. Il ne sert que pour `LIBRARIAN_BENCH_HOME` et `corpus profiler --sortie`, deux dossiers. Un motif `x/` les ignore une fois créés, donc la barre finale ne change pas la réponse de git. `ls-files` reste fait sur le chemin sans barre |
| 7 | — | — | revue | `parser: auto` n'est résolu que si un Parser par défaut est restreint | Vérifié, sans constat. Si un défaut devient restreint, `licences_parser("auto")` n'est plus vide et `auto` est résolu sur les formats du Corpus. Les Exécutions existantes portent des noms déjà résolus, et `ingest` garde de son côté chaque Parser résolu |
| 8 | — | — | revue | `questions controler` et `questions generer` ne sont couverts que par la garde d'`ingest` | Accepté. Elles ingèrent en `auto` et aucun défaut n'est restreint. Si un défaut le devient, la garde d'`ingest` refuse quand même tout `LIBRARIAN_BENCH_HOME` suivable |
| 9 | Nit | low | revue | Le masquage des erreurs du résolveur d'Ancrages n'avait pas de test | Corrigé. Test `test_erreur_du_resolveur_reduite_a_sa_categorie` : cache vidé, faux moteur en panne `RuntimeError` qui cite la sentinelle, Rapport avec « … : RuntimeError » et sans sentinelle. Sans le masquage, le test échoue (mutation vérifiée) |
| 10 | Nit | low | revue | `rapport` sur une Exécution dont le Parser figé n'est plus enregistré sort maintenant en code 2 (`licences_parser` : Parser inconnu). Avant, le Rapport aboutissait avec une alerte d'Ancrages | Non corrigé. Ce refus est voulu (fail-closed) : la licence d'un Parser inconnu n'est pas connaissable. Le message nomme le Parser |
| 11 | Nit | low | revue | L'oracle « sentinelle absente de `report/` » est faible : le Faux LLM ne recopie pas le contexte, donc ni `answers.jsonl` ni les verdicts ne contiennent la sentinelle (vérifié). Seul le cache de parsing et `passages.jsonl` la portent | Non corrigé. La relecture section par section de `generer.py` confirme qu'aucune Réponse, aucun Passage et aucune justification ne sont imprimés. Les n° 9 et le test d'inapplicabilité couvrent les deux seuls textes possibles |
| 12 | — | — | revue | Sans licence restreinte : ni appel à git, ni changement de l'ordre des erreurs | Vérifié. Test existant avec PATH vidé. `validate_file` refuse un Parser inconnu avant la garde. Suite complète au vert |

Complexité : 0 constat (garde appelée une fois par commande et par Parser, aucune structure qui grossit).

Vérifications : `tests/unit/report/test_story_11_1.py` (7) au vert ; suite complète : 1 652 passés, 10 désélectionnés ; `ruff check`, `ruff format --check`, `pyright`, `lint-imports` (6 contrats) et contrôle rapide au vert. Correctif Important n° 1 : une passe 2 est due pour le relire.

### Temps 2, passe 2 (2026-12-21, SHA revu 6919b17, CI absente)

Périmètre : correctifs de la passe 1 (`git diff 9274f58..6919b17`). Base `main` 04c28cf à jour, sans rebase. Pas de CI de branche : vérifications locales sous Windows.

| # | Étiquette | Sév. | Source | Constat | Suite |
|---|---|---|---|---|---|
| 1 | — | — | revue | `cli.calibrer` garde `--sortie` et `fichier_verdicts(sortie)` avant le préflight et avant `runner/calibrer.py` (qui fait le `mkdir`). `fichier_verdicts` est importée de `runner/calibrer.py`, la même fonction que celle qui donne `chemin_verdicts` : aucune divergence de nom possible. Sans `--sortie`, les deux fichiers vont sous `runs/<run_id>/`, couvert par la garde de `LIBRARIAN_BENCH_HOME` | Vérifié, sans constat |
| 2 | — | — | revue | Sans Parser restreint, `garder_experience` ne lance pas git (`garder_sortie` n'est appelée que si `par_config` n'est pas vide) ; `fichier_verdicts` ne fait que calculer un chemin | Vérifié, sans constat |
| 3 | — | — | revue | Mutation : garde du fichier de verdicts retirée, `test_calibrer_sortie_garde_aussi_le_fichier_de_verdicts` échoue (la calibration repart et sort en code 2 sur « aucune annotation » : c'est l'assertion sur le message, pas le code, qui discrimine). Code remis | Vérifié, sans constat |
| 4 | — | — | revue | `test_erreur_du_resolveur_reduite_a_sa_categorie` : moteur en panne, ligne « … : RuntimeError » au Rapport, sentinelle absente de `report/`. Tout est écrit sous `tmp_path` (fixture). Sonde temporaire : ni la sentinelle ni « panne » dans la sortie de la commande | Vérifié, sans constat |
| 5 | — | — | revue | `contracts.md` §8 (`run`, `calibrer`) et `docs/lecteurs.md` concordent avec le code | Vérifié, sans constat |

Complexité : 0 constat.

Vérifications : tests ciblés (`test_story_11_1.py`, `test_garde_licence.py`, 23) au vert ; `ruff check`, `ruff format --check`, `pyright` au vert. Aucun code modifié. Aucun constat Important : pas de passe 3.
