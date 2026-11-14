# Rapport : exp-10-3

Exécution `20261114-182630-9f59a5`, statut `completed`.

## Expérience

- Expérience résolue : [experiment.resolved.yaml](../experiment.resolved.yaml), empreinte `720cbd1dacc9d9e4cd92a72db5a17b39df7dcf1f6a5b5497f84d875f4843c1bc`.
- Profil d'exécution : `test`.
- Partie utilisée : `dev` (graine 42).
- Modèles gelés au : 2026-10-26 (Catalogue du 2026-10-26).
- Modèles : `fake-llm-a`, `fake-embedder`, `fake-llm-c`, `fake-llm-b`.
- Configurations : `bm25`, `rag-naif`, `raptor`.
- Conditions : `standard`.

## Configurations non dominées (Qualité × coût total)

**Coûts fictifs** : Exécution en Faux LLM pur, `cost_eur_real` vaut 0. Ce front se calcule sur `cost_eur_fake` (coût factice, jamais dépensé) : il ne dit rien d'une dépense réelle.

Front `qualite-cout` (standard, palier 20) : 1 Configuration(s) non dominée(s) sur 3. Une Configuration est dominée si une autre a une Qualité au moins égale pour un coût au plus égal, l'un des deux strictement. Aucun score global ni pondération entre Critères : le front garde seulement les compromis.

| config_id | Qualité [IC 95 %] | Coût total (€) | Latence p95 (s) |
| --- | --- | --- | --- |
| `rag-naif` | 0,00 [0,00 ; 0,00] | 0,0033 € | 0,025 |

Qualité de la phase `base` ; coût total = indexation + mise à jour + requête, phases cumulées, Coût de possession compris, `judging` et `evalset` exclus. Les fronts Qualité × énergie (kWh mesurés, mixtes et estimés à part), Qualité × latence p95 et (taux d'un Critère, coût total) par Critère, ainsi que ceux des autres Conditions et Paliers (`qualite-cout@perfect_context`, `…@palier-N`), sont dans `pareto.csv` (`front, config_id, x, y`). Le coût cumule toutes les phases (dont `after_update`), la Qualité est celle de la phase `base`.

## Profil de corpus

| Champ | Valeur |
| --- | --- |
| Corpus | minicorpus |
| Empreinte | 0687c3cc057269a8 |
| Parser | markdown+pdf_text |
| Tokenizer | approx |
| Documents | 20 |
| Tokens | 4247 |
| Langue dominante | fr |
| Formats | {'markdown': 16, 'pdf': 4} |
| Volatilité | low |

## Juges

| Configuration | Panel admissible | Égalités |
| --- | --- | --- |
| `bm25` | `fake-llm-b`, `fake-llm-c` | 0 |
| `rag-naif` | `fake-llm-b`, `fake-llm-c` | 0 |
| `raptor` | `fake-llm-b`, `fake-llm-c` | 0 |

Juges exclus par la calibration : aucun.

## Calibration des Juges

Calibration absente : aucun `calibration.json` (`librarian-bench calibrer`).

## Configurations inapplicables

Aucune.

## Scores

Taux de oui avec IC bootstrap à 95 % ; aucun score global. Qualité : `correctness` oui, ou `abstention_correctness` oui pour une Question `unanswerable`. Les verdicts `na` (sans objet : Réponse vide ou abstention en `faithfulness`) sortent du taux ; « (n 12, 3 na) » donne alors le `n` effectif et le nombre de `na`.

| Configuration | Palier | Phase | n | Qualité | correctness | completeness | faithfulness | citation_correctness | abstention_correctness |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bm25` | 20 | base | 3 | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 1,00 [1,00 ; 1,00] | 1,00 [1,00 ; 1,00] |
| `rag-naif` | 20 | base | 3 | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 0,33 [0,00 ; 1,00] | 1,00 [1,00 ; 1,00] |
| `raptor` | 20 | base | 3 | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 0,00 [0,00 ; 0,00] | 0,33 [0,00 ; 1,00] | 1,00 [1,00 ; 1,00] |

## Qualité par Type de question

| Configuration | Palier | Phase | Type | n | Qualité |
| --- | --- | --- | --- | --- | --- |
| `bm25` | 20 | base | factual | 3 | 0,00 [0,00 ; 0,00] |
| `rag-naif` | 20 | base | factual | 3 | 0,00 [0,00 ; 0,00] |
| `raptor` | 20 | base | factual | 3 | 0,00 [0,00 ; 0,00] |

Les taux par Critère et par Type sont dans `scores.csv`.

## Résultats par Palier

Qualité de la phase `base` sur le sous-corpus de chaque Palier (FR-54), avec le coût total de la Configuration (€, phases cumulées) et la latence p95 (s). Un Palier ne se compare qu'à lui-même : les Paliers ne sont jamais mêlés dans un score. Une Citation est toujours tirée du contexte de l'index du Palier (le Generator retire toute étiquette absente du contexte et la compte dans `invalid_citations`, ce qui rend le Critère faux), donc `citation_correctness` se lit déjà sur le sous-corpus du Palier. Exécution en Faux LLM pur : le coût total est fictif (`cost_eur_fake`).

| Configuration | Condition | Palier | n | Qualité [IC 95 %] | Coût total (€) | Latence p95 (s) |
| --- | --- | --- | --- | --- | --- | --- |
| `bm25` | standard | 20 | 3 | 0,00 [0,00 ; 0,00] | 0,0040 | 0,028 |
| `rag-naif` | standard | 20 | 3 | 0,00 [0,00 ; 0,00] | 0,0033 | 0,025 |
| `raptor` | standard | 20 | 3 | 0,00 [0,00 ; 0,00] | 0,0048 | 0,001 |

## Fraîcheur

Aucun Scénario de mise à jour dans cette Expérience : pas de Fraîcheur.

## Questions contaminées

Les Questions contaminées (FR-12) sont exclues de tous les scores ci-dessus et de `scores.csv`, `retrieval.csv` et `pairs.csv` ; leur Qualité figure ici seulement.

Aucune Réponse à une Question contaminée.

## Recherche

Un Passage est pertinent si ses Ancrages recoupent ceux de référence ; la méthode reprend `retrieval_method`. La Baseline `no_context` n'a pas de recherche. Détail par Type : `retrieval.csv`.

| Configuration | Palier | Phase | Condition | Méthode | n | rappel@5 | MRR | nDCG@5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bm25` | 20 | base | standard | ranked | 3 | 1,00 [1,00 ; 1,00] | 1,00 [1,00 ; 1,00] | 1,00 [1,00 ; 1,00] |
| `rag-naif` | 20 | base | standard | ranked | 3 | 1,00 [1,00 ; 1,00] | 0,53 [0,25 ; 1,00] | 0,64 [0,43 ; 1,00] |
| `raptor` | 20 | base | standard | ranked | 3 | 1,00 [1,00 ; 1,00] | 0,53 [0,25 ; 1,00] | 0,64 [0,43 ; 1,00] |

## Comparaisons appariées

Chaque paire de Configurations se compare dans un même groupe (condition, palier, phase), sur les Questions communes (`n_common`) : McNemar exact pour la Qualité et les Critères, bootstrap apparié pour les métriques de recherche. Une paire où l'un des deux verdicts est `na` (sans objet) est exclue du test et de `n_common`. Toutes les lignes sont dans `pairs.csv`.

| A | B | Condition | Palier | Phase | Différence de Qualité (A − B) | p-valeur (McNemar exact) | n_common |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `bm25` | `rag-naif` | standard | 20 | base | 0,000 | 1,0000 | 3 |
| `bm25` | `raptor` | standard | 20 | base | 0,000 | 1,0000 | 3 |
| `rag-naif` | `raptor` | standard | 20 | base | 0,000 | 1,0000 | 3 |

**Multiplicité.** Aucune correction (Holm, Bonferroni) n'est appliquée aux 27 comparaisons de `pairs.csv` : une p-valeur isolée sous 0,05 parmi plusieurs se lit avec prudence. Une paire sans Question commune n'a pas de p-valeur, donc aucune « Qualité égale » n'en est déduite.

## Coûts, énergie et latence

- Taux de change daté du 2026-10-13 (BCE, 1 EUR = 1,1188 USD) : 1 USD = 0,8938 EUR.
- Coût de possession du calcul local (date 2026-10-17) : 0,2001 €/kWh, PC de référence (RTX 3050 8 Go) à 1200 € sur 20000 h. Le stockage de l'index n'est pas compté (sa taille n'est pas dans les fichiers de l'Exécution).
- Intensité carbone (FR, 2026-10-17) : 19,6 g CO2e/kWh.
- **Somme des `wl.cost` des spans d'un fournisseur réel (hors `fake`), en euros : 0,0000 €** (possession en plus : 0,0000 €), dont 0,0000 € hors Configuration (`judging`, `evalset`).
- Coûts **fictifs** (spans `fake` et possession d'une énergie du compteur factice, jamais dépensés, colonne `cost_eur_fake`) : 0,0262 €, hors `cost_eur_real`. Faux LLM pur : `cost_eur_real` vaut 0 ; les fronts de Pareto, le coût par requête et le point mort se calculent sur `cost_eur_fake`.
- **Avertissement** : les kWh `measured` (compteur matériel), `mixed` (une part lue par compteur, une autre estimée par formule) et `estimated` (modèle d'estimation) restent dans trois colonnes, jamais additionnées : leurs périmètres ne se comparent pas. Le CO2e suit la même séparation.
- Source de l'énergie (`wl.energy_source`, spans avec énergie) : `ecologits` (22), `fake` (22).

### Coût total par Configuration

Indexation + mise à jour + requête, possession comprise ; `judging` et `evalset` sont hors coût d'une Configuration.

| Configuration | Condition | Palier | € réel | € sans cache | dont possession (€) |
| --- | --- | --- | --- | --- | --- |
| `bm25` | standard | 20 | 0,0000 | 0,0000 | 0,0000 |
| `rag-naif` | standard | 20 | 0,0000 | 0,0000 | 0,0000 |
| `raptor` | standard | 20 | 0,0000 | 0,0000 | 0,0000 |

### Coûts et énergie par Poste

| Configuration | Condition | Palier | Phase | Poste | € réel | € sans cache | dont possession (€) | kWh mesurés | kWh mixtes | kWh estimés | CO2e mesuré (g) | CO2e mixte (g) | CO2e estimé (g) | Appels | € fictif (fake) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bm25` | standard | 20 | base | indexing | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.001000 | 0,000 | 0,000 | 0,020 | 0 | 0,0002 |
| `bm25` | standard | 20 | base | query | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.001391 | 0,000 | 0,000 | 0,027 | 3 | 0,0038 |
| `rag-naif` | standard | 20 | base | indexing | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.001000 | 0,000 | 0,000 | 0,020 | 1 | 0,0002 |
| `rag-naif` | standard | 20 | base | query | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.001317 | 0,000 | 0,000 | 0,026 | 6 | 0,0031 |
| `raptor` | standard | 20 | base | indexing | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.001483 | 0,000 | 0,000 | 0,029 | 7 | 0,0046 |
| `raptor` | standard | 20 | base | query | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.001000 | 0,000 | 0,000 | 0,020 | 6 | 0,0002 |

### Postes hors Configuration (`judging`, `evalset`)

| Configuration | Condition | Palier | Phase | Poste | € réel | € sans cache | dont possession (€) | kWh mesurés | kWh mixtes | kWh estimés | CO2e mesuré (g) | CO2e mixte (g) | CO2e estimé (g) | Appels | € fictif (fake) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bm25` | standard | 20 | base | judging | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.000856 | 0,000 | 0,000 | 0,017 | 6 | 0,0077 |
| `rag-naif` | standard | 20 | base | judging | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.000709 | 0,000 | 0,000 | 0,014 | 6 | 0,0064 |
| `raptor` | standard | 20 | base | judging | 0,0000 | 0,0000 | 0,0000 | 0.000000 | 0.000000 | 0.000000 | 0,000 | 0,000 | 0,000 | 6 | 0,0000 |

### Latence, débit et coût par requête

Latence des Réponses `ok` (somme des spans `query`, hors reprise) ; débit = Réponses ÷ durée murale de la phase query ; coût par requête = Poste `query` (appels des Réponses en échec compris) ÷ Réponses `ok`.

| Configuration | Condition | Palier | Phase | n | p50 (s) | p95 (s) | Débit (Q/min) | €/requête | €/1 000 requêtes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bm25` | standard | 20 | base | 3 | 0,024 | 0,028 | 2420,6 | 0,001254 | 1,2541 |
| `rag-naif` | standard | 20 | base | 3 | 0,022 | 0,025 | 2588,4 | 0,001040 | 1,0395 |
| `raptor` | standard | 20 | base | 3 | 0,001 | 0,001 | 65167,8 | 0,000067 | 0,0667 |

### Point mort

N* = (indexation_A − indexation_B) ÷ (requête_B − requête_A), pour A plus cher à l'indexation que B, en Condition standard et phase `base`. Il n'est donné que si la Qualité de A est égale ou supérieure à celle de B et si requête_A < requête_B ; sinon la raison est écrite.

| A (indexation plus chère) | B | Palier | Point mort N* (requêtes) |
| --- | --- | --- | --- |
| `rag-naif` | `bm25` | 20 | 1 |
| `raptor` | `bm25` | 20 | 4 |
| `raptor` | `rag-naif` | 20 | 5 |

## Réponses non notées

Seules les Réponses `ok` sont notées. `non jugées` : Réponses `ok` auxquelles manque un verdict de Panel (Juge en échec), reprises par `librarian-bench run --reprendre`.

| Configuration | Palier | Phase | Condition | ok | error | inapplicable | budget_exceeded | non jugées |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bm25` | 20 | base | standard | 3 | 0 | 0 | 0 | 0 |
| `rag-naif` | 20 | base | standard | 3 | 0 | 0 | 0 | 0 |
| `raptor` | 20 | base | standard | 3 | 0 | 0 | 0 | 0 |
