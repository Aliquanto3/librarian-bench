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
