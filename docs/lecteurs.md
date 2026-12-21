# Lecteurs à modèle

Un lecteur à modèle est un Parser qui lit un Document à l'aide d'un modèle téléchargé à part : poids, et parfois un moteur d'exécution. Ses empreintes, ses licences et la licence de ses sorties sont figées dans `src/librarian_bench/defaults/lecteurs.yaml`. Le code ne réécrit jamais ce fichier.

## `ocria_nano` : OCRia-nano par LiteParse

Ce lecteur lit chaque page d'un PDF par OCR, sur CPU et sans réseau, avec OCRia-nano exécuté par LiteParse (story 11.1).

| Élément | Version | Licence |
| --- | --- | --- |
| LiteParse (bibliothèque Python et binaire `lit`), extra `liteparse` | `2.26.0` | Apache-2.0 |
| Poids OCRia-nano (LlamaIndex) | `1.5.2` | OCRia-nano Model License : OpenRAIL-M modifiée, **non OSI**, usage de recherche |
| ONNX Runtime, build CPU (`Microsoft.ML.OnnxRuntime`) | `1.31.1` | MIT |

### Installation

```
uv sync --extra liteparse
librarian-bench installer --lecteur ocria_nano
```

`installer` lance `lit models pull ocria-nano@1.5.2`, sans clé, et range le modèle sous `<LIBRARIAN_BENCH_HOME>/modeles/liteparse/ocria-nano/` (variable `LITEPARSE_MODEL_DIR`). Le dossier cible doit être hors de tout dépôt git, ou dans un dossier ignoré qui ne contient aucun fichier suivi. Sinon `installer` refuse (code 2), et il refuse aussi si git ne peut pas trancher. Le défaut `./.librarian-bench/` est ignoré par le `.gitignore` du dépôt.

Ensuite, `installer` compare chaque fichier du modèle et d'ONNX Runtime à `lecteurs.yaml`. Un fichier d'empreinte différente est supprimé, et la commande sort en code 1 en affichant les deux empreintes. Un modèle déjà installé et conforme n'est pas retéléchargé.

Domaines contactés au téléchargement, et seulement à ce moment :
- `huggingface.co` pour les poids (`llamaindex/OCRia-nano`, révision `v1.5.2`) ;
- `api.nuget.org` pour ONNX Runtime, avec `github.com` (releases de `microsoft/onnxruntime`) en repli.

Rien n'est téléchargé pendant le parsing ni pendant les tests (NFR-1). Avant tout parsing, le préflight de `librarian-bench run` refuse en code 4 une Expérience qui nomme `ocria_nano` si l'extra manque (`uv sync --extra liteparse`) ou si le modèle est absent ou d'empreinte différente (`librarian-bench installer --lecteur ocria_nano`).

### Réglages

Les réglages sont fixes : une Configuration ne peut pas les changer, et lui donner des `params` est refusé à la validation (code 2). Ils sont écrits dans la `version` du Parser. En changer un invalide donc le cache de parsing et la clé d'index (AD-10).
- OCR forcé : chaque page est rendue en image, puis lue par OCRia-nano, même si le PDF a une couche texte.
- Résolution de 200 dpi.
- CPU seul : ONNX Runtime CPU, `CUDA_VISIBLE_DEVICES` vide pendant les appels.
- Sortie texte : un Block par page non vide, et un Ancrage `<doc_id>#p<page>` par page, comme `pdf_text`.

Le lecteur n'utilise jamais le mode serveur d'OCR de LiteParse (`--ocr-server-url`) ni aucune clé LlamaCloud.

### Règle de publication

Le dépôt est public, et les sorties d'OCRia-nano sont sous la licence du modèle (`licence_sortie` dans `lecteurs.yaml`, affichée par `librarian-bench registre`). En conséquence :
- aucun poids du modèle ni aucun fichier d'ONNX Runtime n'entre dans le dépôt ;
- aucune sortie du modèle n'y entre non plus, ni rien de ce qui en dérive : texte extrait, cache de parsing, caches d'index (Passages, vecteurs, résumés), Réponses et prompts du Cache de réponses, `answers.jsonl`, verdicts et justifications des Juges, paquet d'annotation, extraits cités dans un Rapport, une page ou un compte rendu ;
- une erreur de lecture se décrit par sa catégorie et son nombre, jamais par une citation ;
- on ne publie que les scores, les temps, la mémoire et l'énergie.

Tout ce qui précède reste sous `LIBRARIAN_BENCH_HOME`, qui n'est jamais commité.

### Ce que la garde de licence couvre

Le banc applique ces règles lui-même (`corpus/garde_licence.py`) pour tout Parser dont la `licence_sortie` n'est pas nulle ; un Parser sans licence restreinte, comme `pdf_text`, n'est pas concerné et ne lance pas git.
- **`LIBRARIAN_BENCH_HOME`** doit être hors de tout dépôt git, ou dans un dossier ignoré (`.gitignore`) qui ne contient aucun fichier suivi. Sinon, `run` (dès la validation, avant le préflight), sa reprise, `rejuger`, `rapport`, `calibrer`, `corpus profiler --parser` et `corpus paliers --parser` sortent en code 2, avant tout parsing et toute écriture, avec le chemin et la licence. En Python, `ingest` (même avec un cache de parsing déjà rempli) et `instancier_parser`, la seule voie d'instanciation d'un Parser par le banc, lèvent `ConfigError`. git introuvable dans un dépôt vaut refus.
- **Chemins de sortie hors de `LIBRARIAN_BENCH_HOME`** : `corpus profiler --sortie` et `calibrer --sortie` passent par la même garde ; pour `calibrer`, le fichier de verdicts écrit à côté (`<nom>_verdicts.jsonl`) aussi.
- **Rapport** : son en-tête porte « Sorties sous licence restreinte (<licence>) : ne publier que les scores, temps, mémoire et énergie » et nomme les Configurations concernées ; aucun texte issu de ces Configurations n'y est imprimé (raisons d'inapplicabilité masquées, erreurs de lecture réduites à leur catégorie).
- **Paquet d'annotation** : `annotations exporter` refuse en entier une Exécution qui contient une telle Configuration (code 2, Configurations nommées) ; le paquet porte la Réponse, les Passages et le texte des Ancrages.

La garde ne couvre pas un fichier copié à la main hors de `LIBRARIAN_BENCH_HOME`, ni un compte rendu écrit d'après une Exécution : la garde de publication des fichiers suivis par git vient avec la story 11.3. Le test réel `tests/real/test_real_ocria_nano.py` (marqueur `real_local`) referme les sockets avant de parser, et n'affiche ni n'écrit le texte extrait : il n'affiche qu'un ratio.

## Docling : lecteur `docling`

Ce lecteur lit chaque page d'un PDF, scanné ou non, avec Docling, sur CPU et sans réseau (story 11.2). C'est la référence de lecture de documents du cadrage (niveau 4, « Formats ») à laquelle `ocria_nano` est comparé.

| Élément | Version ou révision | Licence |
| --- | --- | --- |
| Docling, extra `docling` | `2.140.0` | MIT |
| RapidOCR (bibliothèque) | `3.10.0` | Apache-2.0 |
| ONNX Runtime, build CPU de PyPI, extra `docling` | `1.32.0` | MIT |
| `docling-layout-heron` (mise en page, `docling-project/docling-layout-heron`) | `8f39ad3c0b4c58e9c2d2c84a38465abf757272d8` | Apache-2.0 |
| `tableformer-accurate` (tableaux, `docling-project/docling-models`, étiquette `v2.3.0`) | `fc0f2d45e2218ea24bce5045f58a389aed16dc23` | CDLA-Permissive-2.0 |
| `rapidocr-pp-ocrv6-small` (OCR PP-OCRv6 de PaddleOCR, `RapidAI/RapidOCR` sur ModelScope) | `v3.10.0` | Apache-2.0 |

Les licences des modèles sont relevées sur leur fiche (Hugging Face, ModelScope) à la révision figée. Celle de TableFormer, CDLA-Permissive-2.0, figure dans la liste blanche SPDX (`corpus/declare.py`) depuis la décision du 2026-12-21 : son §3.1 ne pose aucune restriction ni obligation sur l'usage, la modification ou le partage des résultats d'une analyse des données (§5.4), et le partage des données elles-mêmes impose seulement de joindre le texte de la licence (§2.1). La `licence_sortie` de `docling` est donc nulle : ses sorties sont sans restriction de licence et la garde de licence décrite plus haut ne s'applique pas à ce lecteur (elle reste en vigueur pour `ocria_nano`).

### Installation

```
uv sync --extra docling
librarian-bench installer --lecteur docling
```

`installer` télécharge les 8 fichiers de `lecteurs.yaml`, et rien d'autre, sous `<LIBRARIAN_BENCH_HOME>/modeles/docling/` (le dossier `artifacts_path` de Docling), avec la même garde git que pour `ocria_nano`. Les deux dépôts Hugging Face sont lus à leur révision figée, fichier par fichier. Les trois modèles de RapidOCR viennent des URL de son registre (version `3.10.0`). Chaque fichier est comparé à `lecteurs.yaml`. Un fichier d'empreinte différente est supprimé, et la commande sort en code 1 en affichant les deux empreintes. Un fichier déjà conforme n'est pas retéléchargé. Taille : environ 416 Mo (mise en page 172 Mo, TableFormer 213 Mo, RapidOCR 32 Mo).

Domaines contactés au téléchargement, et seulement à ce moment :
- `huggingface.co`, puis ses CDN `*.hf.co` (Xet, LFS), pour la mise en page et TableFormer ;
- `www.modelscope.cn` pour les modèles de RapidOCR.

Avant tout parsing, le préflight de `librarian-bench run` refuse en code 4 une Expérience qui nomme `docling` si l'extra manque (`uv sync --extra docling`) ou si un modèle est absent ou d'empreinte différente (`librarian-bench installer --lecteur docling`). Au parsing, `HF_HUB_OFFLINE=1` est posé et les modèles sont lus dans leur dossier : rien n'est téléchargé (NFR-1).

### Réglages

Ils sont fixes, écrits dans la `version` du Parser (avec les versions de Docling, de RapidOCR et d'ONNX Runtime, toutes trois épinglées dans l'extra, et la révision de chaque modèle), et une Configuration qui donne des `params` est refusée à la validation (code 2) :
- OCR de pleine page forcé : la couche texte d'un PDF n'est jamais lue, chaque page est rendue à 216 dpi puis lue par RapidOCR (PP-OCRv6 small) sur ONNX Runtime ;
- classifieur d'orientation des lignes désactivé : il retournait à tort une ligne droite de l'affiche de régate du Mini-corpus. Son modèle reste installé, car Docling l'exige au chargement ;
- mise en page par `heron`, ordre de lecture de Docling ;
- tableaux reconnus par TableFormer en mode précis, écrits en Markdown dans le texte de leur page ;
- 4 fils de calcul, appareil `cpu`, `CUDA_VISIBLE_DEVICES` vide pendant les appels ;
- ni enrichissement de code ou de formules, ni classification ou description d'images, ni service distant.

Texte d'une page : les éléments de la page dans l'ordre de lecture, en-têtes et pieds de page compris, un élément par ligne. Un Block par page non vide, et un Ancrage `<doc_id>#p<page>` par page, comme `pdf_text`.

Le test réel `tests/real/test_real_docling.py` (marqueur `real_local`) referme les sockets, pose `HF_HUB_OFFLINE=1` et vide `CUDA_VISIBLE_DEVICES` avant de parser. Il n'affiche que des ratios et des temps, jamais le texte extrait.
