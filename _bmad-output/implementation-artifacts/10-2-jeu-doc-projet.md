# Story 10.2 : Jeu d'évaluation du `doc-projet`

Statut : ready-for-dev après intégration de 10.1. Non à risque ; question de méthode (critères publiés). Epic 10 (FR-57). Spec courte de l'orchestrateur.

## Déroulé (trois temps, l'orchestrateur enchaîne)

1. **dev-story (Sonnet)** : critères écrits, candidates générées et filtrées closed-book, outil de dérivation du Jeu de `maj-petite`. Dépense réelle bornée à **1,00 USD** (Registre).
2. **Validation (agent Opus distinct, lancé par l'orchestrateur)** : applique les critères, passe chaque candidate à `validated` ou l'écarte, écrit `corpora/doc-projet/validation.md`.
3. **Gel (orchestrateur ou reprise du dev)** : `questions controler`, `questions geler`, dérivation, commit.

## Choix de méthode (notés)

1. **Questions de base** (`scenario_target: null`) : `librarian-bench questions generer corpora/doc-projet/corpus.yaml --profil gpu` (modèle de génération par défaut du profil, `claude-haiku-5-5`), répartition proposée `factual=24,multi_hop=10,unanswerable=6`.
2. **Questions de mise à jour `maj-lot`** (`scenario_target: {operation: <id>, state: after}`, ids stables de 10.1, par ex. `add-9-3-modalité-sans-objet`) : générées sur un **corpus temporaire hors dépôt** (dossier du scratchpad ou `.librarian-bench/tmp/`, jamais commité) qui ne contient que les Documents de `maj-lot` dont le contenu change en substance, dans leur état `v0.3.0` (produit par `scripts/corpus_depuis_git.py --base v0.3.0 …` vers ce dossier, puis réduit). Les Ancrages portent les mêmes noms de Documents (noms plats de 10.1). Répartition proposée `factual=20,multi_hop=6`. Un `modify` qui ne fait que renommer WaveLibrarian en LibrarianBench n'est **pas** un changement en substance : pas de Question dessus.
3. **Questions de `maj-petite`** (`modify-cadrage`, 3 lignes changées par `d800ca1`) : la génération aléatoire ne tombe pas sur un changement si petit ; **5 Questions écrites par l'agent de dev** sur ces lignes, `origin: {kind: model, name: claude-code-dev-agent}` (précédent : Mini-corpus), `scenario_target: {operation: modify-cadrage, state: after}`, Ancrages sur la section de `cadrage.md` qui les contient. Vérifier que ces lignes sont toujours à `v0.3.0` : la Question vaut alors aussi pour `maj-lot` (même id d'opération, présent dans les deux Scénarios).
4. **Closed-book** : `questions closed-book … --profil gpu --modeles qwen3.5:4b,nemotron-3-nano:4b` (les deux Generators de l'epic ; local, gratuit). `ollama ps` vide avant, aucun autre usage du GPU pendant. `nemotron-3-nano:4b` est au Catalogue (ajouté par l'orchestrateur) ; ne pas toucher `models.yaml`.
5. **Fichier unique et dérivé** : `corpora/doc-projet/questions.yaml` est le Jeu de `maj-lot` (contrat). `corpora/doc-projet/questions-maj-petite.yaml` en est dérivé par `scripts/jeu_du_scenario.py <questions.yaml> <scenario.yaml> <sortie>` : garde les Questions sans `scenario_target` et celles dont l'`operation` existe dans le Scénario, **conserve ids, split et Gel** (pas de nouveau tirage), recalcule l'empreinte avec la fonction du Gel (`evalset`), déterministe. Sans cela, l'Exécution `maj-petite` compterait en Fraîcheur des Questions sur des Documents qu'elle n'ajoute pas.
6. **Fusion des candidates** dans un seul `questions.yaml` : ids uniques et continus, champs du format §3.1 ; si l'outil `generer` n'accepte pas d'ajouter à un fichier existant depuis un autre corpus, petit outil de fusion dans `scripts/` (testé), ou édition par code, jamais à la main.

## Critères de validation (`docs/criteres-validation-questions.md`, publiés avec la mesure)

Une candidate est `validated` si et seulement si :
1. La réponse est unique et vérifiable dans les Ancrages cités, sans connaissance extérieure.
2. La question ne contient pas sa réponse, ni ne la rend devinable par sa seule formulation.
3. Le Type déclaré est juste (`factual` : un Ancrage suffit ; `multi_hop` : au moins deux Ancrages nécessaires ; `unanswerable` : la réponse n'est nulle part dans le Corpus de la phase concernée et la question est plausible pour ce Corpus).
4. Les Ancrages sont minimaux (aucun superflu) et résolus.
5. Question de mise à jour : la réponse dépend du changement (Document ajouté, ou passage modifié en substance) ; elle serait différente ou impossible sur le Corpus de base.
6. Pas de question sur des métadonnées de forme (numéro de ligne, nombre de mots, nom de fichier) ni sur une donnée personnelle.
7. Français correct, question autonome (pas de « ce document »).
Motif d'écart : une ligne par Question écartée dans `validation.md`, avec le numéro du critère.

## Cibles

Au moins 40 `validated` au total, dont au moins 15 `scenario_target` sur les Documents de `maj-lot` et au moins 3 sur `modify-cadrage`. Si une cible manque après validation, un second tour de génération ciblé (même budget de la story), consigné.

## Fichiers

`docs/criteres-validation-questions.md`, `corpora/doc-projet/questions.yaml`, `corpora/doc-projet/questions-maj-petite.yaml`, `corpora/doc-projet/validation.md`, `scripts/jeu_du_scenario.py`, `tests/unit/evalset/test_jeu_du_scenario.py` (dérivation : filtre, split et ids conservés, empreinte, déterminisme), et `tests/unit/corpus/` ou `evalset/` : un test qui charge les deux Jeux livrés et passe `questions controler` avec `--scenario` correspondant. `contracts.md` §3 (Jeux du `doc-projet`, dérivation par Scénario).

## Dépense

Consignée par le dev depuis le Registre (USD par commande), reportée par l'orchestrateur dans `run-autonome.md`.

## Revue

### Passe 1 (2026-11-14, SHA revu 6c9eb99, CI absente)

Branche rebasée sur `main` (8e3d148) avant la revue ; le projet n'a pas de CI de branche.

- Nit, low, second avis 1 (`fusionner_questions.py`, ids réutilisables si la plus haute est retirée) : corrigé (docstring exacte ; les écartées restent dans le fichier en `rejected`, donc aucun retrait en pratique).
- Nit, low, second avis 2 (q-081, réponse non unique « parsers candidats dont MinerU ») : réel (la question laisse croire à plusieurs parsers nommés) ; corrigé, texte reformulé (« le seul parser nommé ») sans changer Réponse ni Ancrages ; regel graine 42 sans `--forcer` (partition inchangée), empreinte 55282cfe…, `questions-maj-petite.yaml` redérivé, `questions controler` réussi sur les deux Jeux ; noté dans `validation.md`.
- Nit, low, second avis 3 (q-052 non posée à nemotron) : corrigé, limite écrite dans `validation.md` (contamination par ce modèle non mesurée).
- Nit, low, second avis 4 (règles 5 bis et closed-book absentes des critères publiés) : corrigé ; la section « Filtre closed-book » disait aussi qu'une Question contaminée reste dans le Jeu, à l'inverse de ce qui a été appliqué : réalignée.
- Nit, low, second avis 5 (normaliser les `heading_path` dans `jeu_du_scenario.py`) : rejeté, `ParsedCorpus.resolve` ne normalise que les titres voulus, pas les `heading_path` ; normaliser ici créerait des Ancrages que `resolve` refuserait.
- Nit, low, second avis 6 (test du corpus livré qui exclut les fichiers du Jeu) : corrigé, `_arbre` ne filtre plus rien ; le test de régénération prouve que le script n'écrit aucun fichier du Jeu et compare le reste octet pour octet.
- Pre-existing, low, reviewer : `resolve` compare les `heading_path` bruts aux titres normalisés : un titre à espaces multiples ne se résout jamais (aucun cas dans le `doc-projet`).
- Pre-existing, low, reviewer : le Gel tire la part dev sur toutes les Questions d'un Type puis force en test celles de mise à jour : dev ne garde que 6 Questions (factual 4 sur 15 de base), comportement documenté de `geler` (story 4.x), à garder en tête pour les Expériences dev.
- Complexité : 0 constat (scripts ponctuels, Jeu de 85 Questions).
