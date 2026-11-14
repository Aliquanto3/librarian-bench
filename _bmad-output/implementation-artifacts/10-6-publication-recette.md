# Story 10.6 : Mesure publiée et recette, `v0.4.0` (mixte)

Statut : ready-for-dev après 10.5 (Exécutions réelles et compte rendu). **À risque (publication)** : spec relue par un agent Opus indépendant avant la rédaction. Epic 10 (FR-60). La page est rédigée et commitée en local ; **push, tag `v0.4.0`, release et toute diffusion attendent la recette d'Anaël** (`attente humaine`).

## Rédacteur

dev-story sur **Opus** (rédaction pour un lecteur client, chiffres à reprendre sans erreur), puis second avis et revue Opus comme une story de code. L'agent ne pousse rien, ne tague rien, n'appelle aucune API.

## Sources autorisées (et seules)

- `_bmad-output/implementation-artifacts/verifications-reelles-2026-11-14-v0.4.0.md` (comptes rendus de 10.4 et 10.5) ;
- les dossiers d'Exécution cités par ce compte rendu, `.librarian-bench/runs/<run_id>/report/` (`report.md`, `maintenance.csv`) : **chaque chiffre de la page se retrouve dans le `maintenance.csv` (ou le `report.md`) du `run_id` cité** ;
- `docs/criteres-validation-questions.md`, `corpora/doc-projet/validation.md`, `corpora/doc-projet/corpus.yaml` et en-têtes des Scénarios ;
- `decisions-a-confirmer.md` pour les choix de méthode à écrire dans le protocole et les limites.

## `docs/resultats-maintenance.md`

Destinée à un lecteur client, en français, sans jargon interne non défini. Sections :
1. **Question et hypothèse** : « la navigation d'index (`pageindex`) coûte bien moins à maintenir qu'un LLM Wiki (`llm_wiki`), à qualité égale » ; références `bm25_only` et `agentic`. L'hypothèse est attribuée à « un collègue » : **aucun nom**.
2. **Protocole** : corpus (Mini-corpus fictif ; `doc-projet` = documentation de LibrarianBench à `v0.2.0`, 25 Documents, licence Apache-2.0, tirée de git par `scripts/corpus_depuis_git.py`) ; Scénarios (`maj-petite` : une modification réelle ; `maj-lot` : `v0.2.0` → `v0.3.0`, 12 ajouts, 21 modifications) ; modèles et leurs rôles ; règle de Famille ; Juge unique Opus et sa calibration (Mini-corpus, kappas de la story 9.9) ; Questions générées, filtrées closed-book, validées par un agent selon des critères publiés (lien), comptes ; plafonds de sortie relevés après la première Exécution (dit honnêtement).
3. **Résultats** : tableau coût par Document changé × Qualité après mise à jour (avec IC) par Architecture et par Scénario, plus Fraîcheur, taux juste / faux / abstention, ratio `update` / `indexing` ; une ligne de lecture sous chaque tableau. Chaque tableau cite son `run_id`.
4. **Verdict** : confirmée, infirmée ou non tranchée, avec la règle de décision écrite **avant** de regarder les chiffres de 10.5 et reprise ici : *confirmée* si le coût `update` par Document de `pageindex` est au plus la moitié de celui de `llm_wiki` sur les deux Scénarios **et** si l'écart de Qualité après mise à jour (`pageindex` − `llm_wiki`) a un IC 95 % qui contient 0 ou est positif ; *infirmée* si le coût de `pageindex` est supérieur ou égal à celui de `llm_wiki` sur les deux Scénarios, ou si `pageindex` est significativement moins bon (IC entièrement négatif) ; *non tranchée* sinon. Effet du Generator (variante nemotron) sur ce verdict.
5. **Limites** : Juge calibré sur le Mini-corpus seulement ; Questions validées par un agent (échantillon contrôlé par l'utilisateur à la recette) ; un seul PC ; taille du corpus (25 Documents, environ 90 000 tokens) et nombre de Questions (IC larges) ; clé de cache d'index dépendante du Generator ; contexte tronqué à 8 000 tokens pour le Critère `faithfulness` ; plafonds de sortie par défaut relevés ; split dev du Mini-corpus sans Question de Scénario ; toute autre limite du compte rendu.
6. **Rejouer** : commandes pour rejouer le Rapport d'un `run_id` et pour régénérer le corpus.

Interdits (contrôlés par un test ou une commande consignée) : nom de personne hors des auteurs du dépôt (le nom du collègue n'apparaît nulle part), chemin local, adresse électronique, **coût de développement** (dépense des agents de développement, prix des sessions : seule la dépense d'API des Exécutions mesurées figure).

## Autres fichiers

- `README.md` : section courte « Coût de maintenance d'un index (v0.4.0) » : trois à cinq lignes, verdict, lien vers la page.
- `CHANGELOG.md` : entrée `0.4.0` (date 2026-11-14 ou date de recette) : corpus `doc-projet`, Jeu, section Maintenance, Expériences, mesure publiée, correctifs.
- `pyproject.toml` : `version = "0.4.0"` (et la version exposée par le paquet si elle est lue ailleurs ; `uv lock` si le verrou porte la version).
- `_bmad-output/implementation-artifacts/recette-v0.4.0.md` : étapes courtes et cochables pour Anaël : (1) relire la page ; (2) contrôler 10 Questions tirées au hasard (graine écrite, liste des ids fournie, avec pour chacune question, réponse de référence, Ancrage) du `doc-projet` ; (3) rejouer le Rapport d'un `run_id` (commande exacte) et comparer à la page ; (4) trancher les décisions `proposée` de `decisions-a-confirmer.md` (liste) ; (5) accord, puis commandes de publication préparées (push de `main`, `git tag -a v0.4.0`, `gh release create` avec notes, topic GitHub) **à ne lancer qu'après accord**.
- Test : `tests/unit/test_publication_v040.py` (ou dossier existant) : la page ne contient ni chemin local (motif de 10.1), ni adresse, ni le mot « collègue » suivi d'un nom propre, ni montant de session ; chaque `run_id` cité existe dans le compte rendu ; la version de `pyproject.toml` vaut `0.4.0`.
