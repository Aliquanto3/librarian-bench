# Story 10.1 : Corpus `doc-projet` tiré de l'historique git

Statut : review. Story à risque (licence, publication d'un corpus) : spec relue avant le code. Epic 10, `planning-artifacts/epics.md` (FR-56).

## But

Un script reproductible, `scripts/corpus_depuis_git.py`, tire de l'historique git la documentation de LibrarianBench figée à une révision de base, et un Scénario de mise à jour (contracts §4.7, story 2.6) fait des changements réels jusqu'à une révision cible. Il écrit `corpora/doc-projet/`.

## Interface

```
uv run python scripts/corpus_depuis_git.py --base <rev> --cible <rev> --scenario <id> [--sortie corpora/doc-projet] [--depot .]
```

- Lit tout par `git show <rev>:<chemin>` et `git ls-tree -r -z --name-only <rev>` (sous-processus `git`, arguments en liste, sans shell). **`-z` obligatoire** : sans lui, git cite et échappe les noms accentués (`"9-3-modalit\303\251-…"`), qui échapperaient aux motifs sans erreur (7 specs 9.x perdues). Sorties décodées en UTF-8 ; `git show` reçoit le chemin exact lu par `ls-tree`. Ni checkout, ni `git stash`, ni écriture dans l'index ou l'arbre de travail : le test le vérifie (`git status --porcelain` et `git write-tree` identiques avant et après).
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

- Chemins locaux absolus remplacés par le jeton `<chemin-local>`, **en une seule passe d'une seule expression régulière à alternatives** (pas de double compte : `C:/Users/…` ne compte qu'une fois) : lecteur Windows `(?<![A-Za-z0-9])[A-Za-z]:[\\/](?![\\/])` suivi d'un nom (le lookbehind et le refus de `//` protègent les URL : `https://` ne doit jamais être touché, plus de 60 URL dans `cadrage.md`), style `/c/Users/` (`(?<![A-Za-z0-9.:/])/[a-z]/Users/`), `/home/<nom>/`, `/Users/<nom>/` (même lookbehind, pour ne pas mordre dans une URL `…/Users/…`). `~/` n'est pas un chemin absolu et reste ; `localhost:11434` reste. Le remplacement couvre le chemin jusqu'au premier blanc, guillemet, accent grave, parenthèse ou crochet fermant, ou fin de ligne.
- Adresses électroniques remplacées par `<adresse>` (motif `[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}`, une seule constante réutilisée par le test 6). `noreply@anthropic.com` est remplacée comme les autres ; `@property`, `nDCG@k`, `@register(` ne le sont pas.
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
- Garde-fou de suppression : le script ne vide `<sortie>/docs/` que si `<sortie>/corpus.yaml` existe et porte l'en-tête produit par le script (ligne reconnue `# Produit par scripts/corpus_depuis_git.py`), ou si `docs/` est absent ou vide ; sinon il échoue sans rien écrire (protège `--sortie .`, qui viderait le `docs/` du dépôt). Il ne supprime que des fichiers ordinaires de `docs/` et de `scenario/updates/<id>/`, jamais de sous-dossier hors de ces deux-là.
- Si `docs/` contient déjà un corpus d'une autre base (SHA de l'en-tête de `corpus.yaml` différent), le script échoue sans rien écrire, sauf `--remplacer-base`. Les deux Scénarios du lot partagent la base `v0.2.0` (cache d'index de base partagé en 10.5).
- Lancer le script pour un Scénario ne touche pas aux fichiers d'un autre Scénario.
- Écriture déterministe : opérations triées par nom de Document, puis `add` / `modify` / `delete` dans cet ordre de tri ; ids stables par Document (voir « Opérations du Scénario ») ; YAML rendu sans horodatage. Deux exécutions identiques donnent des fichiers identiques octet pour octet (test).

## Opérations du Scénario

Comparaison des ensembles {nom → texte nettoyé} de la base et de la cible :
- nom absent de la base, présent à la cible : `add` (`source: updates/<id>/<nom>`, `target: <nom>`) ;
- présent aux deux, textes nettoyés différents : `modify` ;
- présent aux deux, textes nettoyés identiques : aucune opération ;
- présent à la base, absent de la cible : `delete`.
`scenario_id: doc-projet-<id>`, `corpus_id: doc-projet`. Scénario sans opération : erreur.

Ids d'opération stables par Document (contrat de l'orchestrateur, pour `scenario_target.operation` des Questions de 10.2, communes aux deux Scénarios) : `id: <op>-<nom du Document sans extension>`, caractères gardés tels quels (accents compris), blancs seuls remplacés par `-` ; par ex. `modify-cadrage`, `add-9-3-modalité-sans-objet`. Deux ids identiques dans un Scénario : erreur avec les deux noms. L'ordre de tri ne change pas.

## Bornes

Après production, la base comme le corpus à la cible (base + Scénario appliqué) respectent au plus **60 Documents** et **400 000 tokens**, comptés sur le **texte brut nettoyé** de chaque Document (borne de garde, pas le compte du profil, qui porte sur les blocs parsés), avec le tokenizer `reference` (`measure/tokenizers.py`, `make_tokenizer`) pour le script livré ; option `--tokenizer` (défaut `reference`), et les tests injectent `approx` (sans réseau, NFR-1). Au-delà : échec avant toute écriture, message qui donne les deux comptes et les deux bornes. Estimation : 25 Documents à `v0.2.0`, 37 à `v0.3.0`, 330 à 415 ko, soit 110 000 à 130 000 tokens.

## Scénarios du lot (produits et commités par la story)

- `maj-lot` : `--base v0.2.0 --cible v0.3.0` (attendu : environ 12 `add` — specs 9.x et `epic-9-context.md` — et une vingtaine de `modify`, dont le renommage WaveLibrarian → LibrarianBench).
- `maj-petite` : `--base v0.2.0 --cible d800ca1` (commit du 2026-10-26 qui ne modifie que `docs/cadrage.md` ; attendu : un seul `modify`).

## Tests (`tests/unit/corpus/test_corpus_depuis_git.py`, écart assumé au nom de l'epic : rangement du dépôt)

Dépôt git temporaire construit par le test (`git init`, deux ou trois commits avec renommage de dossier, ajout, suppression, fichier exclu, **nom de fichier accentué**, chemin local, URL `https://` et adresse dans le texte) :
1. Sélection et noms : motifs retenus, exclusions, renommage de dossier → `modify`, collision de noms → erreur.
2. Nettoyage : chaque forme de chemin local et une adresse remplacées, `~/`, `localhost:11434`, `@property`, `nDCG@k` et des URL `https://…` intacts (dont une vraie ligne à URL de `docs/cadrage.md` à `v0.2.0`), `C:/Users/x/y` compté une seule fois, compte par jeton exact.
2 bis. Garde-fou : `--sortie` vers un dossier dont `docs/` est non vide sans `corpus.yaml` produit par le script → échec, rien supprimé.
3. Opérations : add / modify / delete et absence d'opération pour un texte identique après nettoyage.
4. Reproductibilité : deux exécutions → arbres de sortie identiques octet pour octet ; `git status --porcelain` et `git write-tree` inchangés.
5. Bornes : dépassement des Documents puis des tokens (bornes injectées petites) → échec, message avec les deux comptes, rien d'écrit.
6. Intégration sur le vrai corpus livré : `corpus.yaml` accepté par la déclaration (licence, publiable) ; ingestion du corpus et chargement + application des deux Scénarios (story 2.6) sans erreur ; nombre d'opérations de chaque `CorpusChange` égal à celui de l'en-tête du Scénario ; aucune occurrence du motif de chemin local ni du motif d'adresse du nettoyage (mêmes constantes) dans `docs/` et `updates/` ; 25 Documents à la base, 7 specs 9.x à nom accentué présentes en `add` de `maj-lot`.
7. Le profil : `librarian-bench corpus profiler` sur `corpora/doc-projet` passe (test ou commande consignée dans le rapport de dev).

## Contrats

`contracts.md` §4.1 (corpus livrés : ajouter `doc-projet`) et §4.7 (Scénarios du `doc-projet`, convention `updates/<id>/`).

## Réalisation

- Script `scripts/corpus_depuis_git.py`, tests `tests/unit/corpus/test_corpus_depuis_git.py` , corpus livré `corpora/doc-projet/` produit avec le tokenizer `reference` (encodage `o200k_base` en cache local, aucun téléchargement).
- `maj-lot` (v0.2.0 → v0.3.0) : base 25 Documents et 91 482 tokens, cible 37 Documents et 115 448 tokens ; 12 `add`, 21 `modify`, 0 `delete` ; 3 `<chemin-local>`, 0 `<adresse>`. `maj-petite` (v0.2.0 → d800ca1) : 1 `modify` (`modify-cadrage`).
- Écart assumé, plus strict que la spec : un `corpus.yaml` présent mais non produit par le script fait aussi échouer (même si `docs/` est vide), pour ne pas écraser la déclaration d'un autre corpus ; un `docs/` ou un `updates/<id>/` qui contient autre chose que des fichiers ordinaires fait échouer avant toute écriture.
- `corpora` ajouté à `extend-exclude` de ruff (`pyproject.toml`) : `ruff format .` reformatait les blocs Python de `contracts.md` dans le corpus livré. Un test régénère le corpus depuis les tags et le compare octet pour octet au corpus commité (sauté si les tags manquent) ; 28 tests au total.
- Profil (`librarian-bench corpus profiler corpora/doc-projet/corpus.yaml`) : 25 Documents markdown, 81 386 tokens sur les blocs parsés.

## Hors périmètre

Questions (10.2), Expériences (10.4, 10.5), toute modification de `src/` hors besoin strict (si l'ingestion échoue sur un Document réel, le signaler plutôt que contourner).

## Revue

### Passe 1 (2026-11-14, SHA revu c2f5a6c, CI absente)

Branche rebasée sur `main` (aucun conflit) ; pas de CI de branche dans le dépôt.

- Important, medium, second avis 1 : chemin local avec espace nettoyé jusqu'au premier blanc seulement (`Mes Documents\a.md` fuyait). Corrigé : la suite du chemin absorbe tout mot qui suit une espace et contient un séparateur ; un dernier mot sans séparateur reste (le nom d'utilisateur est toujours couvert). Test 2 étendu.
- Important, medium, second avis 2 : motifs appliqués dans les URL (`https://example.org/-/home/x/y.md`, `https://user@host.org/p`). Corrigé : expression unique à alternatives, URL réseau (tout schéma sauf `file:`) laissée intacte ; `file:///C:/Users/…` reste nettoyée. Test 2 étendu.
- Nit, low, second avis 3 : `|` et `,` avalés par le chemin. Corrigé : le chemin s'arrête sur `|` et sur une virgule suivie d'un blanc (`Dépôt <chemin-local>, contact` : la virgule est rendue, attente du test 3 ajustée).
- Important, medium, second avis 4 : `"\r" not in texte` vacueux avec `read_text`. Corrigé : `read_bytes` ; le contrôle d'absence de chemin et d'adresse devient `nettoyer(texte) == (texte, {})` (mêmes constantes, URL comprises).
- Important, medium, second avis 5 : critère 7 (profil) sans test. Corrigé : `test_corpus_livre_profile` (CLI `corpus profiler`, profil `test`, tokenizer `approx`, sans réseau).
- Nit, low, second avis 6 : exclusion ruff `corpora` à toute profondeur. Rejeté : aucun autre dossier `corpora` dans le dépôt, même forme que les exclusions voisines.
- Nit, low, second avis 7 : tokenizer `reference` non testé. Rejeté : documenté dans l'aide (`--tokenizer`), sans effet sur les fichiers produits (borne seulement), les tests restent sans réseau.
- Nit, low, second avis 8 : nom de l'auteur gardé dans le corpus. Rejeté pour le code : conforme à la décision 10.1, à confirmer à la recette.
- Corpus livré : inchangé par les nouveaux motifs (test de régénération octet pour octet vert, aucun fichier modifié).
- Complexité : 0 constat (script ponctuel, structures bornées à 60 Documents).
