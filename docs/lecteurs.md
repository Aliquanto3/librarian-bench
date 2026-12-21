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
