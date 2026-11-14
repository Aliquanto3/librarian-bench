# Critères de validation des Questions du `doc-projet`

Publiés avec la mesure (story 10.2, FR-57). Le Jeu d'évaluation du `doc-projet` est produit en trois temps : génération par un modèle (`generated`), application de ces critères par un relecteur distinct du générateur, puis Gel. Un relecteur ne valide pas ce qu'il a généré.

Une candidate est `validated` si et seulement si elle remplit les sept critères et les deux règles qui suivent. Sinon elle est écartée (`rejected`), avec le numéro du critère en cause dans `corpora/doc-projet/validation.md` (une ligne par Question écartée).

1. **Réponse unique et vérifiable.** La Réponse de référence est unique et se vérifie dans les Ancrages cités, sans connaissance extérieure.
2. **Question qui ne se répond pas d'elle-même.** La question ne contient pas sa réponse et sa seule formulation ne la rend pas devinable.
3. **Type juste.** `factual` : un Ancrage suffit. `multi_hop` : au moins deux Ancrages sont nécessaires. `unanswerable` : la réponse n'est nulle part dans le Corpus de la phase concernée et la question est plausible pour ce Corpus.
4. **Ancrages minimaux et résolus.** Aucun Ancrage superflu ; chaque Ancrage se résout dans le Corpus de la phase de la Question (après le Scénario pour `state: after`).
5. **Question de mise à jour.** La réponse dépend du changement (Document ajouté, ou passage modifié en substance) ; elle serait différente ou impossible sur le Corpus de base. Un simple renommage de WaveLibrarian en LibrarianBench n'est pas un changement en substance.
6. **Pas de métadonnée de forme ni de donnée personnelle.** Aucune question sur un numéro de ligne, un nombre de mots ou un nom de fichier, ni sur une donnée personnelle.
7. **Français correct et question autonome.** Pas de formulation du type « ce document » : la question se comprend sans le passage sous les yeux.

Deux règles s'ajoutent aux sept critères (motifs `5 bis` et `closed-book` de `validation.md`) :

- **5 bis. Question de base stable.** Une Question de base (sans `scenario_target`) dont la Réponse de référence n'est plus juste après `maj-lot` est écartée : elle mesurerait la Fraîcheur sans être comptée comme Question de mise à jour.
- **Contamination closed-book.** Une candidate dont `contaminated_by` n'est pas vide après le Filtre closed-book (un modèle local connaît déjà la Réponse sans Corpus) est écartée.

## Cibles

Au moins 40 Questions `validated` au total, dont au moins 15 de mise à jour sur les Documents de `maj-lot` et au moins 3 sur `modify-cadrage`. Si une cible manque, un second tour de génération ciblé est fait, dans le même budget, et consigné dans `validation.md`.

## Filtre closed-book

Le Filtre closed-book (`librarian-bench questions closed-book`) ne remplace pas ces critères : il remplit `contaminated_by` avec les modèles locaux qui connaissent déjà la Réponse. Pour le `doc-projet`, une candidate contaminée est écartée (règle ci-dessus) ; dans un Jeu déjà gelé, une Question contaminée resterait dans sa partie et le Rapport l'exclurait des scores principaux (FR-12).
