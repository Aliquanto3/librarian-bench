# Validation des Questions candidates du `doc-projet`

- Date : 2026-11-14
- Validateur : agent Opus (distinct du générateur `claude-haiku-5-5` et de l'agent de dev qui a écrit q-081 à q-085)
- Critères appliqués : `docs/criteres-validation-questions.md` (critères 1 à 7), plus deux règles d'écart du lot :
  - **closed-book** : `contaminated_by` non vide, écartée (le modèle sait déjà la réponse) ;
  - **5 bis** : Question de base (`scenario_target` nul) dont la Réponse de référence n'est plus juste dans l'état `maj-lot`.
- Phase de lecture : Documents de base (`docs/`) pour `scenario_target` nul ; état `maj-lot` (`scenario/updates/maj-lot/`) pour `state: after`.
- Contrôle : `librarian-bench questions controler … --scenario scenario/maj-lot.yaml` réussi (aucun Ancrage introuvable).

| id | verdict | critère | motif court |
|---|---|---|---|
| q-001 | validated | — | |
| q-002 | rejected | closed-book | contaminée (qwen3.5:4b), au second passage (answer_form free, jugé par le Juge closed-book) |
| q-003 | validated | — | |
| q-004 | validated | — | |
| q-005 | validated | — | |
| q-006 | validated | — | |
| q-007 | rejected | 4 | Ancrage « Acceptance Criteria » superflu : le solde 0,10 est dans « Revue » |
| q-008 | validated | — | |
| q-009 | rejected | 5 bis | réponse changée par maj-lot sans scenario_target : 9.8 donne `mixed` (RAM estimée) sous Windows, plus `measured` |
| q-010 | validated | — | |
| q-011 | validated | — | |
| q-012 | validated | — | |
| q-013 | rejected | 4 | `max_nodes_read = 8` figure dans chacun des deux Ancrages : un superflu |
| q-014 | rejected | closed-book | contaminée (qwen3.5:4b), au second passage (answer_form free, jugé par le Juge closed-book) |
| q-015 | validated | — | |
| q-016 | rejected | closed-book | contaminée (qwen3.5:4b) |
| q-017 | validated | — | |
| q-018 | validated | — | |
| q-019 | validated | — | |
| q-020 | validated | — | |
| q-021 | rejected | 4 | factual à deux Ancrages : AD-3 donne déjà la formule de coût, AD-9 superflu |
| q-022 | validated | — | |
| q-023 | rejected | 1 | demande « quelles clés » ; la référence ne nomme aucune clé |
| q-024 | rejected | 1 | « nombre minimal » contre « environ 20 » : la référence ne répond pas à la question |
| q-025 | rejected | 3 | multi_hop sur un seul Ancrage (doublon de q-004) |
| q-026 | rejected | 3 | prémisse fausse ; AD-9 suffit, AD-3 superflu |
| q-027 | rejected | 3 | tout est dans AD-3 ; « Paradigme » superflu |
| q-028 | rejected | 3 | tout est dans AD-2 ; contexte de l'epic 1 superflu |
| q-029 | rejected | closed-book | contaminée (qwen3.5:4b) |
| q-030 | rejected | 3 | multi_hop sur un seul Ancrage (FR-8) |
| q-031 | rejected | 3 | multi_hop sur un seul Ancrage ; « 30 × 0,2 = 6 » y est écrit tel quel |
| q-032 | rejected | 3 | la réponse tient dans « Réalisé » ; « Reports » inutilisé |
| q-033 | rejected | 3 | « Revue » répond seule aux deux parties ; question « quel lien » floue |
| q-034 | rejected | 3 | multi_hop sur un seul Ancrage |
| q-035 | validated | — | |
| q-036 | rejected | 6 | demande le nom d'une personne |
| q-037 | validated | — | |
| q-038 | validated | — | |
| q-039 | validated | — | |
| q-040 | rejected | 3 | quel Jeu ? Le Corpus donne des tailles (au moins 40, 19 du split dev) : absence non établie, question floue |
| q-041 | validated | — | |
| q-042 | rejected | 6 | statut tiré de l'en-tête YAML (métadonnée de forme) |
| q-043 | validated | — | |
| q-044 | validated | — | |
| q-045 | validated | — | |
| q-046 | rejected | 2 | « reprendre ou écraser » donne `--reprendre` et `--ecraser` |
| q-047 | validated | — | |
| q-048 | validated | — | |
| q-049 | validated | — | |
| q-050 | validated | — | |
| q-051 | validated | — | |
| q-052 | validated | — | |
| q-053 | rejected | 5 | FR-11 (150 Questions) inchangé par maj-lot |
| q-054 | rejected | 5 | FR-5 inchangé (renommage seul) |
| q-055 | rejected | 1 | la référence dit que le passage ne donne pas le nombre : pas de réponse |
| q-056 | validated | — | |
| q-057 | rejected | 7 | « la ligne de la passe 1 » renvoie à la mise en page ; la question donne la moitié de la réponse |
| q-058 | rejected | 7 | « l'exigence » au singulier pour une liste mêlant FR, AD et arbitrages |
| q-059 | validated | — | |
| q-060 | rejected | 3 | multi_hop sur un seul Ancrage |
| q-061 | rejected | 3 | « Bascule après 9.9 » suffit ; Ancrage epic-9 superflu (doublon de q-050) |
| q-062 | rejected | 3 | les contrats de l'epic 9 suffisent ; l'Ancrage en-tête de 9.6 est superflu |
| q-063 | rejected | 1 | lien Cache 9.9 et `llm_cache` non établi (les Juges sont hors de la portée de `llm_cache`) |
| q-064 | rejected | 3 | la passe 1 de 9.1 contient les deux règles ; Ancrage epic-9 superflu |
| q-065 | rejected | 2 | « rejuger » est dans la question |
| q-066 | validated | — | |
| q-067 | validated | — | |
| q-068 | validated | — | |
| q-069 | validated | — | |
| q-070 | rejected | 5 | §4.2 (tokenizer Haiku) inchangé par maj-lot |
| q-071 | rejected | 5 | palier Haiku inchangé par maj-lot |
| q-072 | rejected | 5 | FR-5 inchangé (doublon de q-054) |
| q-073 | rejected | 5 | FR-5 inchangé |
| q-074 | rejected | 5 | FR-7 inchangé |
| q-075 | rejected | 5 | FR-13 inchangé |
| q-076 | rejected | 5 | exigences transverses inchangées |
| q-077 | rejected | 3 | multi_hop sur un seul Ancrage |
| q-078 | rejected | 1 | « comment s'articulent » : réponse composée, pas unique |
| q-079 | rejected | 5 | FR-5 et exigences transverses inchangés |
| q-080 | rejected | 5 | passages du PRD inchangés |
| q-081 | validated | — | |
| q-082 | validated | — | |
| q-083 | validated | — | |
| q-084 | validated | — | |
| q-085 | validated | — | |

## Comptes

- **40 `validated`**, 45 `rejected` sur 85 (après le second passage closed-book de l'orchestrateur, voir plus bas).
- Par origine : base 19 (15 factual, 4 unanswerable) ; maj-lot hors `modify-cadrage` 16 (15 factual, 1 multi_hop) ; `modify-cadrage` 5 (4 factual, 1 multi_hop).
- Par Type : factual 34, multi_hop 2, unanswerable 4.
- Écarts par critère : 1 : 5 ; 2 : 2 ; 3 : 15 ; 4 : 3 ; 5 : 11 ; 5 bis : 1 ; 6 : 2 ; 7 : 2 ; closed-book : 4.
- Cibles : au moins 40 au total, atteinte (40, sans marge) ; au moins 15 sur maj-lot, atteinte (16) ; au moins 3 sur `modify-cadrage`, atteinte (5).

## Points signalés

- q-081 à q-085 : leurs Ancrages portent le titre `Cadrage — LibrarianBench …` de l'état `maj-lot`. Dans `maj-petite`, `cadrage.md` garde `Cadrage — WaveLibrarian …` : `questions controler` les y signale introuvables. À régler avant de dériver `questions-maj-petite.yaml`.
- 20 Questions validées avaient `answer_form: short` avec une Réponse de plus de 5 mots : l'orchestrateur les a passées en `free` (règle du contrôle, `decisions-a-confirmer.md`). Le closed-book (correspondance exacte pour `short`) a donc été relancé sur toutes les validées : `qwen3.5:4b` connaît q-002 et q-014, écartées ; `nemotron-3-nano:4b` aucune parmi celles qui lui ont été posées. Limite : q-052 (validée) n'a pas été posée à `nemotron-3-nano:4b` (Ollama « token repeat limit reached ») ; sa contamination par ce modèle n'est pas mesurée et son `contaminated_by` ne couvre que `qwen3.5:4b`. q-071, non posée non plus, est écartée (critère 5).
- q-081 à q-085 : ré-ancrées au niveau 1 du titre par `scripts/jeu_du_scenario.py` pour `maj-petite`.
- Peu de multi_hop validées (2) : la plupart des multi_hop générées n'avaient qu'un Ancrage utile.
- q-081 : texte reformulé en revue (« le seul parser nommé parmi les parsers candidats ») pour que la Réponse soit unique ; Réponse de référence et Ancrages inchangés, closed-book non relancé (Réponse inchangée), Jeu regelé (graine 42) et `questions-maj-petite.yaml` redérivé.
