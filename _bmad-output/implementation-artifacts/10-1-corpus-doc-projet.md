# Story 10.1 : Corpus `doc-projet` tiré de l'historique git

Statut : ready-for-dev. Story à risque (licence, publication d'un corpus) : spec relue avant le code. Epic 10, `planning-artifacts/epics.md` (FR-56).

## But

Un script reproductible, `scripts/corpus_depuis_git.py`, tire de l'historique git la documentation de LibrarianBench figée à une révision de base, et un Scénario de mise à jour (contracts §4.7, story 2.6) fait des changements réels jusqu'à une révision cible. Il écrit `corpora/doc-projet/`.

## Interface

```
uv run python scripts/corpus_depuis_git.py --base <rev> --cible <rev> --scenario <id> [--sortie corpora/doc-projet] [--depot .]
```

- Lit tout par `git show <rev>:<chemin>` et `git ls-tree -r --name-only <rev>` (sous-processus `git`, arguments en liste, sans shell). Ni checkout, ni `git stash`, ni écriture dans l'index ou l'arbre de travail : le test le vérifie (`git status --porcelain` et `git write-tree` identiques avant et après).
- Journal sur la sortie standard : révisions résolues (SHA courts), nombre de Documents et de tokens de la base, nombre d'opérations par type, nombre de remplacements par jeton. Code de sortie non nul et message clair en cas d'erreur (révision inconnue, bornes dépassées, nom de Document en double).
- Fonctions pures testables séparément de l'accès git : sélection des chemins, nom de Document, nettoyage, calcul des opérations, rendu YAML.

## Documents retenus (à chaque révision)

Motifs appliqués à la liste de `git ls-tree` de la révision (chemins POSIX) :

| Motif | Nom du Document (`source_path`) |
| --- | --- |
| `README.md` | `README.md` |
| `docs/*.md` (un niveau) | nom du fichier |
| `_bmad-output/planning-artifacts/prds/prd-*/prd.md` | `prd.md` |
| `_bmad-output/planning-artifacts/prds/prd-*/addendum.md` | `prd-addendum.md` |
| `_bmad-output/planning-artifacts/architecture/architecture-*/ARCHITECTURE-SPINE.md` | `architecture-spine.md` |
| `_bmad-output/planning-artifacts/architecture/architecture-*/contracts.md` | `contracts.md` |
| `_bmad-output/implementation-artifacts/epic-*-context.md` | nom du fichier |
| `_bmad-output/implementation-artifacts/8-*.md` et `9-*.md` (specs des stories 8.x et 9.x) | nom du fichier |

- Le nom du Document ne dépend pas du dossier parent : le renommage `prd-wavelibrarian-…` → `prd-librarian-bench-…` entre `v0.2.0` et `v0.3.0` donne un `modify`, pas un `delete` suivi d'un `add`.
- Exclus par construction : `epics.md`, `RUN-STATUS*`, `verifications-reelles-*`, rétrospectives, `sprint-status.yaml`, `.memlog.md`, `reviews/`, `reconcile-cadrage.md`, `review-rubric.md`, `recette-*`, `run-autonome.md`, `fix-*`.
- Deux chemins d'une même révision qui donnent le même nom : erreur (message avec les deux chemins).
- Les noms gardent leurs caractères accentués (UTF-8), tels que dans git.

## Nettoyage (même fonction pour la base et la cible)

- Chemins locaux absolus remplacés par le jeton `<chemin-local>` : lecteur Windows (`[A-Za-z]:\` ou `[A-Za-z]:/` suivi d'un nom), `/c/Users/…`-style (`/[a-z]/Users/`), `/home/<nom>/`, `/Users/<nom>/`, `~/` n'est pas un chemin absolu et reste. Le remplacement couvre le chemin jusqu'au premier blanc, guillemet, accent grave, parenthèse fermante ou fin de ligne.
- Adresses électroniques remplacées par `<adresse>` (motif usuel `local@domaine.tld`). `noreply@anthropic.com` est remplacée comme les autres.
- Fins de ligne normalisées en `\n`, fichier terminé par un seul `\n`, encodage UTF-8 sans BOM.
- Aucun autre changement de contenu (le nom de l'auteur du dépôt reste : décision 10.1 de `decisions-a-confirmer.md`).

## Sorties

```
corpora/doc-projet/
  corpus.yaml            # écrit par le script, en-tête de commentaires : origine, révision de base (SHA complet), licence
  docs/<nom>             # Documents de la base, nettoyés ; le dossier est vidé puis réécrit
  scenario/<id>.yaml     # Scénario ; en-tête : base et cible (SHA complets), nombre d'opérations
  scenario/updates/<id>/<nom>   # contenus des add et modify, nettoyés
```

- `corpus.yaml` : `corpus_id: doc-projet`, `path: docs`, `lang: fr`, `license: Apache-2.0`, `publishable: true`, `volatility: medium`, sans `documents:` particuliers ni `tiers` (sauf si le schéma l'exige, alors la valeur minimale valide). Validé par `corpus/declare.py` (liste blanche SPDX de la story 8.1).
- Si `docs/` contient déjà un corpus d'une autre base (SHA de l'en-tête de `corpus.yaml` différent), le script échoue sans rien écrire, sauf `--remplacer-base`. Les deux Scénarios du lot partagent la base `v0.2.0` (cache d'index de base partagé en 10.5).
- Lancer le script pour un Scénario ne touche pas aux fichiers d'un autre Scénario.
- Écriture déterministe : opérations triées par nom de Document, puis `add` / `modify` / `delete` dans cet ordre de tri ; ids `op-1`, `op-2`… ; YAML rendu sans horodatage. Deux exécutions identiques donnent des fichiers identiques octet pour octet (test).

## Opérations du Scénario

Comparaison des ensembles {nom → texte nettoyé} de la base et de la cible :
- nom absent de la base, présent à la cible : `add` (`source: updates/<id>/<nom>`, `target: <nom>`) ;
- présent aux deux, textes nettoyés différents : `modify` ;
- présent aux deux, textes nettoyés identiques : aucune opération ;
- présent à la base, absent de la cible : `delete`.
`scenario_id: doc-projet-<id>`, `corpus_id: doc-projet`. Scénario sans opération : erreur.

## Bornes

Après production, la base comme le corpus à la cible (base + Scénario appliqué) respectent au plus **60 Documents** et **400 000 tokens**, comptés avec le tokenizer de référence du profil de corpus (`measure/tokenizers.py`, `make_tokenizer` avec le nom utilisé par `corpus profiler`). Au-delà : échec avant toute écriture, message qui donne les deux comptes et les deux bornes. Estimation : 25 Documents à `v0.2.0`, 37 à `v0.3.0`, environ 100 000 tokens.

## Scénarios du lot (produits et commités par la story)

- `maj-lot` : `--base v0.2.0 --cible v0.3.0` (attendu : environ 12 `add` — specs 9.x et `epic-9-context.md` — et une vingtaine de `modify`, dont le renommage WaveLibrarian → LibrarianBench).
- `maj-petite` : `--base v0.2.0 --cible d800ca1` (commit du 2026-10-26 qui ne modifie que `docs/cadrage.md` ; attendu : un seul `modify`).

## Tests (`tests/unit/corpus/test_corpus_depuis_git.py`)

Dépôt git temporaire construit par le test (`git init`, deux ou trois commits avec renommage de dossier, ajout, suppression, fichier exclu, chemin local et adresse dans le texte) :
1. Sélection et noms : motifs retenus, exclusions, renommage de dossier → `modify`, collision de noms → erreur.
2. Nettoyage : chaque forme de chemin local et une adresse remplacées, `~/` et une URL `https://…` intacts, compte par jeton exact.
3. Opérations : add / modify / delete et absence d'opération pour un texte identique après nettoyage.
4. Reproductibilité : deux exécutions → arbres de sortie identiques octet pour octet ; `git status --porcelain` et `git write-tree` inchangés.
5. Bornes : dépassement des Documents puis des tokens (bornes injectées petites) → échec, message avec les deux comptes, rien d'écrit.
6. Intégration sur le vrai corpus livré : `corpus.yaml` accepté par la déclaration (licence, publiable) ; ingestion du corpus et chargement + application des deux Scénarios (story 2.6) sans erreur ; nombre d'opérations de chaque `CorpusChange` égal à celui de l'en-tête du Scénario ; aucun `[A-Za-z]:\\`, `/Users/`, `/home/` ni `@…\.` restant dans `docs/` et `updates/`.
7. Le profil : `librarian-bench corpus profiler` sur `corpora/doc-projet` passe (test ou commande consignée dans le rapport de dev).

## Contrats

`contracts.md` §4.1 (corpus livrés : ajouter `doc-projet`) et §4.7 (Scénarios du `doc-projet`, convention `updates/<id>/`).

## Hors périmètre

Questions (10.2), Expériences (10.4, 10.5), toute modification de `src/` hors besoin strict (si l'ingestion échoue sur un Document réel, le signaler plutôt que contourner).
