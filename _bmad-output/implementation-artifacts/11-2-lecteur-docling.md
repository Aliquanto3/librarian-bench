# Story 11.2 : Lecteur Docling

Statut : prête pour la revue. **À risque (licences des modèles téléchargés par Docling).** Epic 11 (FR-63, FR-62). Spec de référence : `epics.md`, branche `planif/epic-11`, story 11.2. La spec a été relue avec l'epic le 2026-12-20. Branche `story/11-2-docling`, créée sur `story/11-1-ocria-nano-temps-2` (672b4aa).

status: review

## Choix tranchés

- **Moteur d'OCR : RapidOCR sur ONNX Runtime.** Il ne demande aucune installation système, alors qu'EasyOCR tire torch et que Tesseract exige un binaire. RapidOCR 3.10.0 ne dépend pas d'ONNX Runtime. `onnxruntime==1.32.0` est donc déclaré dans l'extra `docling`, et `uv.lock` est à jour. C'est le build CPU de PyPI : ses fournisseurs disponibles sont `AzureExecutionProvider` et `CPUExecutionProvider`, sans CUDA ni DirectML. L'appareil `cpu` (`AcceleratorDevice.CPU`) met à faux `use_cuda` et `use_dml` de RapidOCR. Les modèles retenus sont PP-OCRv6 small, détection et reconnaissance. Le modèle v6 est multilingue : la langue par défaut et `fr` donnent le même fichier.
- **Classifieur d'orientation désactivé** (`OCR_ORIENTATION = False`). Écart mesuré : avec le classifieur, la dernière ligne d'`affiche-regate.pdf` était lue à l'envers, aussi bien sur le scan que sur le PDF d'origine (ratios 0,910 et 0,926). La cause a été isolée hors de Docling : on a appelé RapidOCR seul sur l'image de page rendue par Docling. Sur cette ligne, le score de confiance tombe à 0,71 avec le classifieur et remonte à 0,99 sans lui. Avec un rendu pypdfium2 de la même page, le classifieur ne retourne pas la ligne : il est instable. Son modèle reste installé, car Docling l'exige au chargement quand `artifacts_path` est donné.
- **Texte d'une page** (`texte_page`) : `iterate_items(page_no=…)` de Docling suit son ordre de lecture. Il couvre les couches corps et « mobilier », donc les en-têtes et pieds de page, comme `pdf_text`, et il traverse les images pour garder le texte qu'elles contiennent. On garde le texte des éléments textuels et les tableaux en Markdown (`TableItem.export_to_markdown`), un élément par ligne, puis `normaliser`. Chaque page a son Ancrage `<doc_id>#p<page>`, et chaque page non vide son Block `text`. Le contrat est mis en commun avec `ocria_nano` dans `components/parsers/_pages.py`, qui contient `nombre_de_pages`, `document_par_pages` et `environnement`.
- **Threads** : `NB_THREADS = 4`, le défaut de Docling, donné à `AcceleratorOptions(num_threads=…)`, donc à torch et à ONNX Runtime. Le nombre figure dans `version`.
- **Dossier des modèles** : `<LIBRARIAN_BENCH_HOME>/modeles/docling/`, donné à Docling comme `artifacts_path`. `HF_HUB_OFFLINE=1` et `CUDA_VISIBLE_DEVICES=""` sont posés pendant le chargement et chaque conversion, puis restaurés. La garde git de la story 11.1 s'applique au dossier (installeur). Les étapes inutiles sont coupées pour réduire les modèles à installer : enrichissements de code et de formules, classification, description d'images et graphiques, images de pages, services distants, greffons externes. Seuls 8 fichiers sont installés, environ 416 Mo.
- **Autres réglages figés dans `version`** : OCR de pleine page (`OcrMode.FULL_PAGE`) à l'échelle 3, soit 216 dpi, le défaut de Docling ; mise en page `heron` (transformers, torch CPU) ; TableFormer `accurate`. On obtient : `docling 2.140.0; docling-layout-heron 8f39ad3…; tableformer-accurate fc0f2d4…; rapidocr-pp-ocrv6-small v3.10.0; ocr pleine page rapidocr pp-ocrv6 small onnxruntime 216dpi sans orientation; tableaux tableformer accurate markdown; 4 threads; cpu; texte`.
- **Licences et `licence_sortie`** : chaque licence a été relevée sur la fiche du modèle, à la révision figée.

  | Modèle | Révision | Licence | Liste blanche 8.1 |
  | --- | --- | --- | --- |
  | `docling-layout-heron` (HF `docling-project/docling-layout-heron`) | `8f39ad3c0b4c58e9c2d2c84a38465abf757272d8` (`main` au 2026-12-21) | Apache-2.0 | oui |
  | `tableformer-accurate` (HF `docling-project/docling-models`, étiquette `v2.3.0`) | `fc0f2d45e2218ea24bce5045f58a389aed16dc23` | CDLA-Permissive-2.0 | **non** |
  | `rapidocr-pp-ocrv6-small` (ModelScope `RapidAI/RapidOCR`) | `v3.10.0` | Apache-2.0 | oui |

  `licence_sortie: CDLA-Permissive-2.0`, et la garde de la story 11.1 s'applique à `docling`. La spec impose la règle mécanique : une licence hors de la liste blanche fixe `licence_sortie`. Or CDLA-Permissive-2.0 ne pose aucune condition sur les résultats d'un modèle : la garde est une prudence que seul un ajout à la liste blanche de la story 8.1 lèverait (voir Reports). Aucun modèle n'a été choisi d'après sa licence. Désactiver TableFormer aurait donné `null`, mais la spec demande les tableaux reconnus. Bibliothèques : Docling MIT, RapidOCR Apache-2.0, ONNX Runtime MIT.
- **Généralisation de `lecteurs.yaml`** (un lecteur = une entrée), plutôt qu'une copie. Une entrée a l'une de deux formes. La forme « paquet » (`modele`, `paquet`, `manifeste`, `fichiers`, `runtime`) sert à LiteParse et reste inchangée. La forme « modèles » (`modeles` : nom, révision, source, licence SPDX, `depot_hf` ou `urls`, `fichiers`) sert à Docling, avec des fichiers relatifs au dossier des modèles. Des validateurs Pydantic interdisent de mélanger les deux. `fichiers_attendus`, `ecarts`, `dossier_paquet` et le message du préflight (`designation`) servent les deux formes. Le préflight (`runner/lecteurs.py`) n'a pas changé.
- **Installeur** : `telecharger_lecteur` répartit selon la forme. Pour Docling, il passe par deux accès au réseau, remplaçables en test. `snapshot_hf` appelle `snapshot_download` à la révision figée, avec `allow_patterns` limité aux fichiers déclarés, dans `<dossier>/<org--nom>/` : c'est la convention de Docling. `telecharger_url` passe par urllib (fichier `.part`, puis renommage). Un fichier déjà conforme n'est pas retéléchargé. Le contrôle des empreintes, la suppression en cas d'écart (code 1), la garde git et le refus de réécrire `lecteurs.yaml` sont ceux de la story 11.1.
- **Contrat `import-linter` « docling confiné au lecteur docling »** : il couvre `docling` et `docling_core`. AD-1 (`ARCHITECTURE-SPINE.md`) est mis à jour.

## Empreintes : sources et recoupement

- Fichiers LFS de Hugging Face (`model.safetensors`, `tableformer_accurate.safetensors`) : SHA-256 tirés des métadonnées `api/models/<dépôt>/tree/<révision>`.
- Petits JSON de Hugging Face (`config.json`, `preprocessor_config.json`, `tm_config.json`) : SHA-256 calculés sur le fichier tiré à la révision. Leur identifiant git (SHA-1 du blob) a été recoupé avec celui des métadonnées : les trois sont identiques.
- RapidOCR : SHA-256 du registre que rapidocr 3.10.0 embarque (`default_models.yaml`, section `onnxruntime`), identiques à l'en-tête `X-Linked-Etag` de ModelScope.
- **Premier téléchargement** (2026-12-21, Windows x86_64), lancé par `uv run librarian-bench installer --lecteur docling` dans `.librarian-bench/`, dossier ignoré par git : « Lecteur docling prêt (téléchargé) : 8 fichier(s) vérifié(s) », en 39 s. Les 8 empreintes livrées correspondent aux fichiers téléchargés, et `lecteurs.yaml` n'a pas été retouché. Domaines contactés : `huggingface.co` et ses CDN (`hf_xet` est installé, donc Xet sur `*.hf.co`), puis `www.modelscope.cn`. huggingface_hub écrit ses métadonnées dans `<dossier>/<org--nom>/.cache/huggingface/`, sous le même dossier ignoré.

## Fichiers

`components/parsers/docling.py` (nouveau), `components/parsers/_pages.py` (nouveau, socle commun), `components/parsers/ocria_nano.py` (passe par `_pages`, sans changement de comportement), `config/lecteurs.py`, `defaults/lecteurs.yaml` (entrée `docling`), `runner/installer.py`, `cli.py` (aide de `--lecteur`), `pyproject.toml` (extra `docling` épinglé : `docling==2.140.0` et `onnxruntime==1.32.0` ; contrat `import-linter`), `uv.lock`, `docs/lecteurs.md` (section Docling), `contracts.md` (§2, §5, §8), `ARCHITECTURE-SPINE.md` (AD-1).

## Tests

- `tests/unit/components/test_docling.py` (26 tests) :
  - faux convertisseur à 3 pages dont une vide (Ancrages, Blocks, `normaliser`, dossier `modeles/docling`), `ValueError` sans appel au moteur, nombre de pages incohérent ;
  - modèles partiels refusés avant Docling, sans `ValueError` ;
  - `texte_page` sur un vrai `DoclingDocument` (sauté sans `docling_core`) : ordre, en-tête, tableau en Markdown, page vide ;
  - `version` exacte, clé d'index qui change, enregistrement et `Params` vide ;
  - `licence_sortie` calculée sur le fichier livré avec `licence_restrictive` de la story 8.1, chaque licence reprise dans `docs/lecteurs.md`, `registre` ;
  - schéma (origine ambiguë, formes mélangées) ;
  - `params` refusés (code 2), préflight en code 4 (extra absent ou d'une autre version, modèles absents) ;
  - `installer` : arguments exacts des doubles réseau (révisions figées, motifs), écart supprimé en code 1 avec les deux empreintes, `lecteurs.yaml` intact, fichier absent, extra absent (code 4), dépôt non ignoré (code 2), fichier conforme non retéléchargé.
- `tests/real/test_real_docling.py` (`real_local`).

Réalignements : `tests/unit/test_garde_fous.py` (7 contrats `import-linter`), `tests/unit/components/test_ocria_nano.py` (liste des lecteurs connus dans le message ; champs devenus facultatifs dans le schéma). Grep dans `tests/` des textes modifiés (`poids du modèle`, `ex. ocria_nano`, `_nombre_de_pages`, `lecteurs : ocria_nano`, `Contracts: 6`) : aucune autre occurrence. Le dépôt n'a pas de dossier `tools/`.

## Vérifications

- Tests ciblés : `tests/unit/components/`, `test_garde_fous`, `test_registry`, `corpus/test_garde_licence`, `report/test_story_11_1`, `runner/test_installer` et `tests/unit/config` passent (297). Le seul avertissement (« socket.getaddrinfo ») existait déjà sur la branche de base. `ruff check`, `ruff format`, `pyright` (0 erreur) et `lint-imports` (7 contrats) passent, ainsi que le contrôle rapide.
- **Test réel** `uv run pytest -q -m real_local tests/real/test_real_docling.py` : passé.
  - Image à 200 dpi : ratio 0,989, en 29,1 s (chargement des modèles compris).
  - PDF d'origine : ratio 1,000, en 2,6 s.
  - Les 2 écarts de mots de l'image viennent d'une fusion ou d'une coupure de mots, sans mot omis ni ajouté.
  - Docling tourne sur `cpu`, `torch.cuda` n'est pas initialisé, et le dossier des modèles est inchangé (aucun téléchargement).
  - Sockets fermés, `HF_HUB_OFFLINE=1`, proxy fermé. Le seul accès au module socket est la sonde IPv6 d'urllib3 à son import (`socket.socket(AF_INET6)`, sans connexion), bloquée par pytest-socket. urllib3 la rattrape et conclut à l'absence d'IPv6.
- Suite complète non lancée : l'orchestrateur la lance après la revue. Vérifications faites sous Windows seulement, sans WSL ni CI de branche.

## Écarts

- `onnxruntime==1.32.0` est ajouté à l'extra `docling` : RapidOCR ne le tire pas, et le moteur d'OCR retenu en dépend. ONNX Runtime 1.32.0 n'a pas de roue pour macOS x86_64.
- Le classifieur d'orientation est désactivé (voir plus haut). Un scan retourné à 180° serait mal lu, ce qui n'arrive pas dans le corpus de la story 11.3 : pages droites, dégradations sans retournement.
- `_pages.py` est un refactor de `ocria_nano.py`, sans changement de sortie : les tests de la story 11.1 passent.
- Les modèles RapidOCR viennent de ModelScope, l'URL du registre de RapidOCR que Docling utilise lui-même, et non de Hugging Face.

## Reports

- Ajouter CDLA-Permissive-2.0 à la liste blanche SPDX de la story 8.1 lèverait la garde de `docling`. Cette licence ne pose aucune condition sur les résultats. C'est une décision d'Anaël, hors du périmètre de la story 11.2.
- Recouper les empreintes hors de Windows : elles sont indépendantes de la plateforme, puisque les poids sont les mêmes partout, mais n'ont été vérifiées qu'ici.
- `heron` est figé sur le `main` du 2026-12-21, car Docling 2.140.0 lit `main` sans révision. Une mise à jour de Docling demandera de relever à nouveau les révisions.

## Revue
