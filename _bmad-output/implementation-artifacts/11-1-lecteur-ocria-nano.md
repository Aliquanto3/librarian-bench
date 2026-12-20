# Story 11.1 : Lecteur OCRia-nano via LiteParse

Statut : temps 1 en review (lecteur, installation, préflight, test réel) ; temps 2 (garde de licence sur Parser, Rapport, paquet d'annotation) à faire. **À risque (licence du modèle, publication).** Epic 11 (FR-61, FR-62). Spec de référence : `epics.md`, story 11.1, et `sprint-change-proposal-2026-12-20.md` §4.5, §6 et §7. Jusqu'au temps 2, aucune Expérience livrée ne nomme `ocria_nano`.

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
- Garde de licence sur Parser, `instancier_parser`, garde dans `ingest` et `rejuger`, et chemins `--sortie` : temps 2.
- En-tête du Rapport et refus du paquet d'annotation : temps 2.
- Préflight des lecteurs dans `calibrer`, `corpus profiler --parser` et `rapport` : seul `run` le fait au temps 1. Ailleurs, un modèle absent donne au parsing une erreur qui contient la commande `installer`.
- `--depuis <dossier>` pour `installer` (installation hors ligne par `lit models pull --from`) : non fait. Il servirait en air-gap.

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
