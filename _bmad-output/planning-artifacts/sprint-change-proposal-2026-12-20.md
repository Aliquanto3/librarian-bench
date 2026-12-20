---
date: 2026-12-20
scope: moderate
status: approved
source: veille-agents-code/tests-pratiques/T22-ocria-nano/ (protocole.md, resultats.md)
branch: planif/epic-11
---

# Proposition de changement de sprint : epic 11, lecture des scans sur CPU (lot v0.5.0)

## 1. Problème

Le test T22 de la veille pose une question : **OCRia-nano est-il un bon lecteur « CPU léger » pour des scans ?** OCRia-nano est un modèle d'OCR de 32 M de paramètres en ONNX, exécuté par LiteParse (Apache-2.0).

La phase 0 du test, faite le 2026-12-20 sans dépense d'API, a donné trois résultats :
- **Sécurité** : LiteParse `2.26.0` (SHA `6269ef2`) n'appelle pas LlamaCloud. Il coupe lui-même la télémétrie d'ONNX Runtime. Au téléchargement du modèle, il contacte seulement huggingface.co, api.nuget.org et github.com, et vérifie le SHA-256 des fichiers.
- **PDF numériques** : sur les 4 PDF du Mini-corpus, `pdf_text` (pypdfium2), déjà dans le banc, est exact et environ 300 fois plus rapide. OCRia-nano n'y apporte rien.
- **Pages rendues en image** : OCRia-nano atteint 0,984 à 0,995 (ratio difflib sur les mots), à environ 1,5 s par page sur CPU. Ces pages sont trop propres pour juger les points faibles annoncés par les auteurs (anciens scans, tableaux).

La phase 1 n'a pas pu se faire telle quelle : le banc n'a pas de lecteur Docling (l'extra `docling` est déclaré dans `pyproject.toml`, mais aucun Parser ne l'utilise), et son corpus n'a aucun scan.

Anaël a tranché le 2026-12-20 :
1. Trois stories : 11.1 lecteur OCRia-nano par LiteParse, 11.2 lecteur Docling, 11.3 corpus de scans et mesure réelle.
2. Des scans fabriqués à partir du Mini-corpus : pages rendues en image puis dégradées, plus une variante avec tableaux. De vrais scans du domaine public viendront plus tard, et seulement si OCRia-nano passe le critère.
3. Les stories s'écrivent maintenant. Le code attend la recette et la publication de la `v0.4.0`.

## 2. Impact

- **Epics 1 à 10** : aucun n'est rouvert. L'epic 10 reste en `review` (story 10.6, attente humaine).
- **Nouvel epic 11** : 3 stories, ajoutées à `epics.md` avec FR-61 à FR-65, le critère chiffré et les règles communes. Elles sont aussi inscrites dans `sprint-status.yaml` en `backlog`.
- **PRD** : aucune modification. FR-56 à FR-60 n'étaient pas non plus dans le PRD ; les exigences de lot vivent dans `epics.md`. L'epic réalise le niveau 4 du cadrage (« Formats », Docling contre VLM) pour sa partie lecture de PDF, et éclaire l'hypothèse H8 (« l'OCR coûte environ 11 points de recherche »).
- **Architecture** (à mettre à jour par les stories, comme pour l'epic 10) :
  - AD-1 : ajouter `liteparse` et `docling` à la règle « Seuls … importent » et au contrat `import-linter`. Seuls les modules de lecteur importent ces bibliothèques.
  - `contracts.md` §2 : ajouter l'attribut de Parser `licence_sortie` (lu dans `defaults/lecteurs.yaml`) et la règle des lecteurs : `Params` vide, réglages dans `version`.
  - `contracts.md` §4.1 : ajouter les corpus `scans-*` à la liste des corpus livrés.
  - `contracts.md` §4.4 : ajouter les Expériences `scans-*` et la clé `judges.reference_corpus` (texte de référence donné au Juge, story 11.3 temps 2) ; §5 : son empreinte dans le manifeste.
  - `contracts.md` §7 : ajouter la mention de licence restreinte dans l'en-tête du Rapport.
  - `contracts.md` §8 : ajouter `installer --lecteur`, le refus au préflight (code 4) d'un lecteur non installé, la garde de licence (code 2) et le refus du paquet d'annotation.
  - Couche `corpus` : la garde de licence y vit (`corpus/garde_licence.py`), appelée par une fonction unique d'instanciation des Parsers (`instancier_parser`), car `corpus` ne peut pas importer `runner` (contrat `import-linter`).
- **UX** : aucune. Le produit n'a qu'une interface en ligne de commande.
- **Dépôt public** : c'est le point délicat (voir §3, Risques).

## 3. Approche retenue

C'est un ajustement direct : on ajoute un epic, sans rien défaire de l'existant.

**Ordre des travaux** : en série, 11.1 temps 1 et 2, 11.2, 11.3 temps 1 à 4. Chaque étape touche `pyproject.toml` et `uv.lock` (extra `liteparse`, extra `docling` épinglé, Pillow déclaré dans le groupe `dev`) ; deux branches parallèles entreraient en conflit sur ces fichiers.

**Risques et parades :**
- **Licence d'OCRia-nano** (OpenRAIL-M modifiée, non OSI). Le risque est qu'une sortie du modèle, ou un texte qui en dérive, arrive dans le dépôt public. Quatre parades :
  - Le lecteur déclare `licence_sortie` (dans `defaults/lecteurs.yaml`). Toute ingestion (cache de parsing compris) ou instanciation du lecteur par le banc (Exécution, reprise, rejugement, Rapport, calibration, profil de corpus) est refusée si `LIBRARIAN_BENCH_HOME` est dans un arbre git sans y être ignoré. Un chemin de sortie hors de ce dossier passe par la même garde.
  - Le Rapport porte une mention de licence et n'imprime aucun texte. Un test le vérifie avec une phrase sentinelle.
  - Le paquet d'annotation refuse ces Configurations. Les copies publiées passent un test de liste blanche des colonnes.
  - Avant chaque commit de la story 11.3 et à la recette, `scripts/garde_publication.py` refuse tout fichier suivi par git (compte rendu, `run-autonome.md`, page) qui contient une suite de 8 mots propre à une sortie d'OCRia-nano, c'est-à-dire absente du texte de référence. `git ls-files` est aussi contrôlé.
- **Modèles téléchargés par Docling** : leurs licences sont relevées par la story et figées dans `lecteurs.yaml`. Une licence hors de la liste blanche SPDX applique au lecteur `docling` la même garde.
- **Taille d'échantillon** : le Mini-corpus a 47 Questions, mais 4 portent sur un état après mise à jour (Scénario), absent des scans. Il en reste 43 (18 dev, 25 test) ; 8 Ancrages seulement pointent vers ses 4 PDF. D'où deux choix :
  - **Rendre en image les 20 Documents**, Markdown compris. Les Ancrages de titres sont convertis en Ancrages de page, ce qui garde les 43 Questions.
  - **Réunir dev et test pour le verdict.** C'est permis parce qu'aucun réglage n'est fait sur dev. Même ainsi, l'IC de l'Écart restera large (le lot v0.4.0 l'a montré avec 18 et 34 Questions). Le verdict se prend donc sur l'estimation ; il est dit « à titre indicatif » si la borne haute de l'IC dépasse 5 points, ce qui est le cas attendu avec 43 Questions.
- **Durée** : avec un Generator `qwen3.5:4b` sur CPU, il faut compter environ 344 appels de génération non servis par le Cache (non mesuré, à estimer sur les 5 premières Questions de la première Exécution).

**Effort** : 11.1 moyen à fort, en deux temps (1 : lecteur, installateur, préflight ; 2 : garde de licence sur toutes les voies d'ingestion, Rapport, paquet d'annotation). 11.2 moyen. 11.3 est la plus grosse story, en quatre temps (corpus et Jeu ; outils de mesure ; mesure payante ; publication et recette). Chaque temps passe par `dev-story` → `second-avis` → `reviewer`.

## 4. Changements

### 4.1 `epics.md`

| Endroit | Changement |
|---|---|
| Inventaire des FR | FR-61 à FR-65 ajoutées après FR-60 |
| Table de couverture | 5 lignes ajoutées ; la phrase « les 45 FR du MVP » devient « les 55 FR (45 du MVP, FR-56 à FR-65 des lots v0.4.0 et v0.5.0) » (le compte n'avait pas été mis à jour par l'epic 10) |
| Liste des epics | entrée « Epic 11 » |
| Fin du fichier | section « Epic 11 » : contexte, règles communes, exigences, critère, dépendances, stories 11.1, 11.2 et 11.3 (temps 1 à 3) |

### 4.2 `sprint-status.yaml`

Ajout de `epic-11: backlog`, de `11-1-lecteur-ocria-nano-via-liteparse`, `11-2-lecteur-docling`, `11-3-corpus-de-scans-et-mesure-réelle-mixte` (`backlog`) et de `epic-11-retrospective: optional`.

### 4.3 Critère fixé avant les runs

Le critère est écrit dans `epics.md`. En voici le résumé.

- **Règle** : OCRia-nano est gardé si sa Qualité est à 5 points ou moins de celle de Docling, pour un temps CPU d'extraction au moins 3 fois plus faible.
- **Où on le mesure** : sur la variante de scan principale `ordinaire`, avec les splits dev et test réunis (43 Questions). L'Écart est apparié, c'est-à-dire calculé sur les mêmes Questions pour les deux lecteurs. Le temps CPU compte le chargement des modèles ; on retient la médiane de 3 répétitions.
- **Ce que tolère la règle** : une Question vaut 2,3 points. OCRia-nano peut donc rater 2 Questions de plus que Docling (4,7 points), pas 3 (7,0 points).
- **Exemples recalculés contre la règle** :
  - Docling 30/43 = 69,8 %, OCRia-nano 28/43 = 65,1 % : Écart de 4,7 points. Temps CPU 120 s contre 35 s : rapport 3,43. OCRia-nano est gardé.
  - OCRia-nano à 27/43 = 62,8 % : Écart de 7,0 points. Il est écarté, quel que soit le temps.
  - OCRia-nano à 28/43 mais en 45 s : rapport 2,67. Il est écarté.

### 4.4 Dépense et plafond

Seul le Juge `claude-opus-5-5` est payant.

- **Coût par Réponse jugée et payée** : environ 0,0157 USD (un appel du Juge par Réponse). Ce chiffre vient du lot v0.4.0 sur le Mini-corpus, compté hors hits du Cache : Exécution `20261114-205316-5e2e1f`, 1,41 USD pour 90 jugements payés (144 Réponses, dont 54 servies par le Cache) ; Exécution `20261114-204050-a9f2f0`, 0,97 USD pour 69 jugements payés (75 servis par le Cache), soit 0,0141. La première version de cette proposition divisait 0,97 USD par les 144 Réponses, Cache compris (0,0067) : elle sous-estimait la dépense de moitié.
- **Réponses jugées et payées** :

| Configurations | Réponses payées |
|---|---|
| `numerique` (corpus `texte`, `pdf_text`) | 43 |
| `docling` et `ocria-nano`, 3 variantes chacun | 2 × 3 × 43 = 258 |
| `pypdfium2` : contexte vide, donc mêmes Réponses dans les 3 variantes, servies par le Cache après la première | 43 |
| **Total** | **344, soit environ 344 × 0,0157 = 5,40 USD** |

- **Condition de l'économie `pypdfium2`** : le Cache de réponses partagé entre Configurations (`llm_cache.isoler_configurations: false`, écrit dans les Expériences) et la même référence donnée au Juge (`judges.reference_corpus`). Sans le Cache : 430 Réponses, environ 6,75 USD.
- **Plus grosse Exécution** : 3 × 25 = 75 Réponses, environ 1,18 USD.
- **Plafonds** : **2 USD par Exécution** ; **11 USD pour le lot** (environ deux fois l'estimation), validé par Anaël le 2026-12-20 (option A). L'ancien plafond de 5 USD est sous l'estimation corrigée.
- **Variante moins chère (option B), écartée par Anaël le 2026-12-20** : ne juger que `numerique` et la variante `ordinaire` (celle du verdict), et publier `propre` et `degrade` avec l'exactitude et le temps d'extraction seulement : 43 + 2 × 43 + 43 = 172 Réponses, environ 2,70 USD, plafond de 5 USD tenu.
- **Accord** : aucune Exécution payante ne part sans l'accord d'Anaël, consigné au journal de `run-autonome.md`.

### 4.5 Choix techniques consignés (non soumis à arbitrage)

- Les scans fabriqués ne sont pas commités : des images de pages sont trop lourdes pour le dépôt. Sont commités le générateur, la graine, les empreintes SHA-256, le texte de référence par page et le Jeu dérivé.
- **Chaîne commune aux trois lecteurs** :
  - architecture `naive_rag` avec k = 5 ;
  - embedder `multilingual-e5-small` sur CPU ;
  - Generator `qwen3.5:4b` au profil `cpu` ;
  - Juge unique `claude-opus-5-5`, avec la calibration `opus.json`. La règle de Famille est tenue, puisque le Generator est local.
- **Paramètres des variantes** (tableau de la story 11.3) : bruit, inclinaison, compression JPEG et, pour `degrade`, flou et 150 dpi.
- **Référence du Juge** : le runner donne aujourd'hui au Juge le texte des Ancrages lu par le Parser de la Configuration. Sur des scans, la référence changerait d'un lecteur à l'autre (vide pour `pypdfium2`, sorties d'OCRia-nano pour `ocria-nano`). La story 11.3 (temps 2) ajoute `judges.reference_corpus` : le Juge lit le texte de référence dans le corpus `texte` (PDF à couche texte des 20 Documents, d'où viennent aussi les scans). La Configuration `numerique` tourne sur ce même corpus, avec le même Jeu et les mêmes Ancrages.
- **Mesure de l'extraction** : un script à part (`mesurer_extraction.py`), avec un processus neuf par répétition et sans cache de parsing. Le Rapport d'Exécution ne la mesure pas, car il passe par le cache de parsing. `ecart_apparie.py` lit ses JSON (`--temps-a`, `--temps-b`) pour rendre le verdict.
- **Réglages des lecteurs figés dans le code** : `Params` vide, réglages écrits dans `version`. Le banc instancie aujourd'hui tout Parser avec ses `Params` par défaut et range son cache par nom ; câbler des `Params` de Parser toucherait le runner et toutes les clés de cache, sans besoin pour la mesure.
- **Jeu des scans** : les 43 Questions hors Scénario, avec leur `split` d'origine. Le Gel est écrit par le script sans nouveau tirage (un `questions geler` retirerait au sort les Types amputés).
- **Commandes** : le banc n'a pas de commande `valider`. La validation est la première étape de `run` ; les tests appellent `validate_file`. Un lecteur non installé est refusé au préflight (code 4), pour que les Expériences livrées se valident en CI sans l'extra.

### 4.6 Lecture de la « variante avec tableaux » (confirmée par Anaël le 2026-12-20)

**La « variante avec tableaux »** : j'ai lu l'arbitrage 2 comme une demande de tableaux dans les scans. Les deux Documents à tableaux du Mini-corpus (`atlas-vaelmor.md`, `registre-navires.md`) sont donc rendus en grilles tracées dans chaque variante. La page de résultats donne à part les Questions qui portent sur une page à tableau.

L'autre lecture serait un quatrième corpus, fait de Documents nouveaux riches en tableaux. Elle demande d'écrire des Documents et des Questions, avec un coût de génération et de validation des Questions.

## 5. Passage à l'exécution

- **Classement** : modéré. Le backlog gagne un epic, sans retour arrière. Développement par la chaîne agent-cost-kit.
- **Préalable** : recette et publication de la `v0.4.0` (Anaël), puis fusion de `planif/epic-11` dans `main`.
- **Relecture de la spec** : la spec est à risque (licence). Elle est relue avant tout code par `second-avis` puis `reviewer` ; les constats Important sont corrigés sur la branche.
- **Ensuite, par story** : `dev-story` → `second-avis` → `reviewer` → intégration.
- **Hors de ce dépôt** : une fois le verdict rendu, mettre à jour `resultats.md` de T22 dans `veille-agents-code`. Si OCRia-nano est gardé, ouvrir le lot « vrais scans du domaine public ».
- **Critères de succès de l'epic** :
  - un verdict rendu selon le critère ci-dessus, avec son IC ;
  - une page `docs/resultats-scans.md` publiée sans aucune sortie d'OCRia-nano ;
  - `git ls-files` sans fichier de `LIBRARIAN_BENCH_HOME`, et `garde_publication.py` qui passe ;
  - une dépense sous le plafond accordé par Anaël (11 USD) ;
  - la `v0.5.0` publiée après la recette.

## 6. Revue de la spec, 2026-12-20

Relue par `second-avis` (Haiku) puis `reviewer` (Opus), chaque constat vérifié contre le code de `main` (`04c28cf`). Verdict : **spec corrigée, prête pour le développement** après les corrections ci-dessous ; aucun constat Important ouvert.

| # | Étiquette | Sévérité | Source | Constat | Suite |
|---|---|---|---|---|---|
| 1 | Important | high | second avis | Les `params` d'un Parser ne sont jamais transmis : `ingest` et `scenario.py` instancient `cls(cls.Params(), None)` ; `ocr`, `dpi`, `tableaux` auraient été validés puis ignorés | Corrigé : `Params` vide, réglages en constantes dans `version` (règle commune) |
| 2 | Important | high | second avis | Cache de parsing et clé d'index ne connaissent que le nom du Parser, pas ses `params` | Corrigé par le même choix : la `version` porte les réglages |
| 3 | Important | high | second avis | Garde de licence limitée à `run` alors que `ingest` est appelé par la reprise, le Rapport, `calibrer`, `corpus profiler` et `paliers` | Corrigé : garde dans `corpus/garde_licence.py`, appelée par `instancier_parser`, seule voie d'instanciation ; chemins de sortie gardés aussi |
| 4 | Important | medium | second avis | « Le compte rendu ne cite aucun texte » sans mécanisme, alors que comptes rendus et `run-autonome.md` sont suivis par git | Corrigé : `scripts/garde_publication.py` (suites de 8 mots propres aux sorties), avant chaque commit et à la recette |
| 5 | Important | medium | second avis, élargi | Retirer `scenario_target` change le split au Gel. Plus grave : les 4 Questions de Scénario (q-044 à q-047) ont leur réponse dans l'état après mise à jour, absent des scans | Corrigé : Jeu de 43 Questions, split copié, Gel écrit sans tirage ; critère, exemples et coûts recalculés |
| 6 | Important | medium | second avis | `ecart_apparie.py` ne lit pas le temps d'extraction ; défaut `--phase after_update` et graine liée au Scénario | Corrigé : `--temps-a`, `--temps-b`, `--phase base` sans Scénario, graine fixée dans le critère |
| 7 | Important | medium | second avis | `licence_sortie` statique alors que 11.2 la rendait dépendante de l'installation ; `installer` aurait réécrit un fichier du paquet | Corrigé : `licence_sortie` figée dans `lecteurs.yaml` par la story, `installer` compare sans réécrire |
| 8 | Important | medium | second avis | Marqueur réel à nommer ; `real_local` rouvre les sockets (`tests/conftest.py`), ce qui contredisait « sockets bloquées » | Corrigé : `real_local`, commande donnée, sockets refermées par le test |
| 9 | Nit | low | second avis | L'économie `pypdfium2` suppose le Cache partagé | Corrigé : `isoler_configurations: false` explicite, coût sans Cache donné (2,90 USD) |
| 10 | Nit | low | second avis | `pdf_text` garde `version = "1"` sans version de bibliothèque | Corrigé : précisé (pypdfium2 borné par `uv.lock`) ; Pre-existing, non changé |
| 11 | Important | medium | second avis | Pillow transitif, `psutil` transitif : 11.3 touche `pyproject.toml`, « fichiers disjoints » faux | Corrigé : Pillow déclaré au temps 1, stories en série |
| 12 | Nit | low | second avis | Octets JPEG variables d'un OS à l'autre | Corrigé : écart d'octets signalé sans invalider la mesure ; dates de PDF fixées |
| 13 | Nit | low | second avis | Règle de l'IC sous-spécifiée ; avec ce n, la borne dépassera presque toujours 5 points | Corrigé : bootstrap, rééchantillonnages et graine précisés ; le cas attendu est dit |
| 14 | Important | high | reviewer | La commande `librarian-bench valider` n'existe pas | Corrigé : validation de `run` (code 2) et `validate_file` dans les tests |
| 15 | Important | medium | reviewer | Extra ou modèle absent refusé « à la validation » : les Expériences livrées n'auraient pas validé en CI, sans l'extra | Corrigé : refus au préflight (code 4) |
| 16 | Important | medium | reviewer | `runner/garde_licence.py` appelé depuis `corpus` violerait les couches d'`import-linter` | Corrigé : module dans `corpus` |
| 17 | Important | medium | reviewer | `lit models pull` télécharge aussi ONNX Runtime (code exécutable) depuis nuget ou github | Corrigé : empreintes d'ONNX Runtime figées et vérifiées |
| 18 | Nit | low | reviewer | Test réel Docling en `ocr: auto` sans `Params` possible | Corrigé : PDF d'origine lu en OCR forcé, seuil 0,95 |
| 19 | Pre-existing | low | reviewer | `epics.md` (story 10.5) cite aussi `librarian-bench valider` | Noté, non corrigé (epic 10 fermé) |
| 20 | Pre-existing | low | reviewer | L'ingestion ignore les `params` de tout Parser ; sans effet tant qu'aucun n'en déclare | Noté : à câbler par le premier Parser qui en aura besoin |

Points qui reviennent à Anaël, sans bloquer le développement :
- **Échantillon** : 43 Questions au lieu de 47. Le verdict « gardé » sera très probablement « à titre indicatif ».
- ~~**Coût** : estimation ramenée à environ 2,32 USD (2,90 USD sans Cache partagé), plafond du lot inchangé à 5 USD.~~ Remplacé par la passe 2 (constat P2-1).
- La lecture de la « variante avec tableaux » (§4.6) : confirmée le 2026-12-20.

### Passe 2 (2026-12-20, `reviewer`, Opus)

Relecture des corrections de la passe 1 contre le code de `main` (`04c28cf`). Vérifiés exacts : `cls(cls.Params(), None)` dans `corpus/ingest.py` et `corpus/scenario.py` ; `instancier_parser` à créer (n'existe pas) ; couches d'`import-linter` (`corpus` sous `components` et `runner`) ; `validate_file` (`config/validate.py`) et vérification des `params` par le registre ; préflight en code 4 (`llm/preflight.py`, `cli.py`) ; `real_local` rouvre les sockets (`tests/conftest.py`) ; `evalset.freeze.empreinte`, `verify_frozen`, `geler` qui refuse une bascule de split sans `--forcer` ; `scripts/ecart_apparie.py` (positionnel `run_dir`, `--phase` à `after_update` par défaut, graine liée au Scénario) ; `paired_bootstrap`, `graine_derivee` ; `llm_cache.isoler_configurations` ; profil `cpu` à `num_gpu: 0` ; `doc_id` = empreinte des octets (pas de collision de cache entre variantes) ; liste blanche SPDX (`LICENCES_OUVERTES`) ; police DejaVu et `make_minicorpus_pdfs.py`. Comptes vérifiés dans `corpora/minicorpus/questions.yaml` : 47 Questions, 18 dev, 29 test, q-044 à q-047 à `scenario_target` (toutes en test), donc 43 = 18 + 25 ; 8 Ancrages vers les 4 PDF ; tableaux de 18 et 7 lignes. Exemples du critère recalculés : 30/43 = 69,8 %, 28/43 = 65,1 %, Écart 4,7 ; 27/43 = 62,8 %, Écart 7,0 ; 120/35 = 3,43 ; 120/45 = 2,67 : justes.

| # | Étiquette | Sévérité | Constat | Suite |
|---|---|---|---|---|
| P2-1 | Important | high | Coût par Réponse faux : 0,97 USD divisé par 144 Réponses, alors que 75 jugements de cette Exécution étaient servis par le Cache (`verifications-reelles-2026-11-14-v0.4.0.md`) ; vrai coût 0,0141 à 0,0157 USD. Estimation 5,40 USD (et non 2,32), au-dessus du plafond de 5 USD | Corrigé : chiffres recalculés (5,40 ; 6,75 ; 1,18 ; 2,70) ; plafond du lot proposé à 11 USD, variante à 2,70 USD proposée ; à trancher par Anaël |
| P2-2 | Important | high | Le Juge reçoit comme `reference_texts` le texte des Ancrages lu par le Parser de la Configuration (`runner/execute.py`, `_corpus_de_phase`) : vide pour `pypdfium2`, sorties d'OCRia-nano pour `ocria-nano`. La Qualité des lecteurs n'aurait pas été jugée sur la même référence | Corrigé : clé `judges.reference_corpus` (11.3 temps 2) et corpus `texte` (11.3 temps 1), avec critère de test |
| P2-3 | Important | high | `numerique` sur le Mini-corpus d'origine avec le Jeu des scans : ses Ancrages (`<nom>.pdf`, pages) ne se résolvent pas sur les `.md` d'origine ; Ancrages de référence perdus pour le Juge et le Rapport | Corrigé : `numerique` sur le corpus `texte` (`pdf_text`), mêmes Ancrages |
| P2-4 | Important | medium | Garde de licence seulement dans `instancier_parser` : un cache de parsing plein n'instancie rien, donc `rapport` (qui relit toujours le Corpus par le cache) et une reprise y échappaient ; `rejuger` n'ingère pas mais écrit verdicts et justifications | Corrigé : garde aussi à l'entrée d'`ingest` avant le cache, et dans `rejuger` ; critère étendu |
| P2-5 | Important | medium | Garde de licence sans le cas « dossier ignoré mais fichiers déjà suivis » ni « git introuvable » ; `corpus/declare.py` (`_verifier_droits`, AD-19) les traite déjà, en fail-closed | Corrigé : même logique imposée, critère étendu |
| P2-6 | Important | medium | `questions controler` exige que le `corpus_id` du Jeu soit celui du Corpus (`cli.py`) : impossible de passer « sur les trois corpus » sans `corpus_id` commun | Corrigé : `corpus_id: minicorpus-scans` pour le Jeu et les quatre corpus |
| P2-7 | Important | medium | `garde_publication.py` passait à vide sans sortie à comparer (cache absent, autre `LIBRARIAN_BENCH_HOME`) | Corrigé : code 2 « rien à comparer », comptes annoncés, test du texte de référence (pas de faux positif) |
| P2-8 | Important | medium | Taille : 11.1 (une quinzaine de fichiers sur cinq couches) et le temps 2 de 11.3 (outils et Exécutions payantes) trop gros pour un passage `dev-story` | Corrigé : 11.1 en deux temps ; 11.3 en quatre temps (outils sans réseau séparés de la mesure payante) |
| P2-9 | Nit | low | `ecart_apparie.py --runs` sur deux Expériences : seed et `stats` à rendre identiques | Corrigé : exigés, refus sinon |
| P2-10 | Nit | low | Champs gardés des Questions incomplets (`follow_up`, `cross_lingual`, `lang`, `answer_form`, `history`, `origin`) ; nom des Documents des Ancrages | Corrigé : tous les champs gardés, Ancrages vers `<nom>.pdf` |
| P2-11 | Nit | low | Texte de référence des pages Markdown mal défini (« texte exact rendu ») | Corrigé : `pdf_text` de la page du corpus `texte`, test à 0,99 contre le Markdown source |
| P2-12 | Nit | low | Temps CPU des sous-processus sous Windows (pas de temps des enfants terminés) ; préflight des lecteurs hors de la couche `llm` ; export OTLP | Corrigé : méthode à consigner ; contrôle dans `runner` ou `cli` ; aucun export OTLP dans les Expériences |
| P2-13 | Nit | low | Le prompt du Juge part vers l'API Anthropic avec la Réponse (et le contexte pour `faithfulness`), dérivés des sorties d'OCRia-nano | Noté dans les règles communes : traitement, pas publication ; admis par Anaël le 2026-12-20 |

Verdict de la passe 2 : **prête pour le développement** après ces corrections, sous réserve de l'accord de dépense (P2-1) avant le temps 3 de 11.3 ; aucun constat Important ouvert. Pas de troisième passe proposée.

Points qui reviennent à Anaël (passe 2) :
1. **Coût** : estimation corrigée à environ 5,40 USD (6,75 USD sans Cache). Option A : plafond du lot à 11 USD, les trois variantes jugées. Option B : seules `numerique` et `ordinaire` jugées, `propre` et `degrade` publiées sur l'exactitude et le temps : environ 2,70 USD, plafond de 5 USD tenu, mais sans Qualité pour les diagnostics. Recommandation : A, car la variante `degrade` est celle qui teste le point faible annoncé d'OCRia-nano.
2. **Licence** : les prompts du Juge (Réponse générée depuis les sorties d'OCRia-nano) partent vers l'API Anthropic. La règle vise le dépôt public ; ce traitement par un tiers est-il admis par l'usage de recherche ? Recommandation : oui (aucune publication, aucune conservation dans le dépôt) ; sinon, juger `ocria-nano` sans le Critère `faithfulness`, ce qui ne retire pas la Réponse du prompt.

## 7. Décisions d'Anaël après relecture (2026-12-20)

1. **Coût** : option A retenue. Plafond du lot à 11 USD et 2 USD par Exécution ; les trois variantes de scans sont jugées. L'accord de lancer les Exécutions payantes reste à donner et à consigner dans `run-autonome.md` au moment de la mesure (story 11.3, temps 3).
2. **Licence** : l'envoi des prompts du Juge à l'API Anthropic (Réponses tirées des sorties d'OCRia-nano, contexte pour `faithfulness`) est admis au titre de l'usage de recherche : c'est un traitement, pas une publication. La règle du dépôt public reste entière.
3. **Tableaux** : la lecture du §4.6 est confirmée. Les tableaux du Mini-corpus sont rendus en grilles dans chaque variante, avec une ventilation à part des Questions sur page à tableau ; pas de corpus nouveau.
4. **Échantillon** : 43 Questions, verdict probablement « à titre indicatif » : pris acte.
