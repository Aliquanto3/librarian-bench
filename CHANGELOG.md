# Changelog

## 0.4.0

Date provisoire : 2026-11-14 (à remplacer par la date de recette).

Contenu

- Corpus `doc-projet` : documentation de LibrarianBench à `v0.2.0` (25 Documents, Apache-2.0), tirée de l'historique git par `scripts/corpus_depuis_git.py` (chemins locaux et adresses retirés), avec deux Scénarios de mise à jour : `maj-petite` (une modification réelle) et `maj-lot` (`v0.2.0` → `v0.3.0`, 12 ajouts, 21 modifications).
- Jeu d'évaluation du `doc-projet` : Questions générées, filtrées closed-book, validées par un agent selon des critères publiés (`docs/criteres-validation-questions.md`), gelées ; Jeu de `maj-petite` dérivé par `scripts/jeu_du_scenario.py`.
- Section Maintenance du Rapport et `maintenance.csv` : coût du Poste `update` par Document changé, ratio `update` / `indexing`, Qualité avant et après mise à jour, Fraîcheur, McNemar apparié. Nouvelles colonnes en fin de fichier : `update_cost_uncached`, `per_doc_cost_uncached`, `update_cache_hits`, `indexing_cost_uncached` (coût API hors Cache de réponses, appels du Poste `update` servis par le Cache).
- `scripts/ecart_apparie.py` : écart de Qualité apparié entre deux Configurations (bootstrap à 95 %, graine dérivée), écrit dans un JSON déterministe.
- Expériences de maintenance du Mini-corpus et du `doc-projet` (`experiments/maintenance-*.yaml`).
- Mesure publiée : `docs/resultats-maintenance.md`, la navigation d'index (`pageindex`) face au LLM Wiki (`llm_wiki`), références `bm25_only` et `agentic`.

Résultats (détail dans `docs/resultats-maintenance.md`)

- Verdict sur l'hypothèse « `pageindex` coûte bien moins à maintenir que `llm_wiki`, à qualité égale », selon la règle fixée avant les Exécutions (commit `1fa9c51`) : **non tranchée**.
- Coût hors cache par Document changé : `pageindex` à 0,60 fois celui de `llm_wiki` sur `maj-petite` et à 0,79 fois sur `maj-lot` (de 21 à 40 % de moins, au-dessus de la moitié exigée).
- Écart de Qualité apparié `pageindex` − `llm_wiki` après mise à jour : +0,06 [−0,22 ; +0,33] (n = 18) sur `maj-petite`, −0,12 [−0,29 ; +0,06] (n = 34) sur `maj-lot` : ni non-infériorité à 10 points, ni infériorité.
- Constat annexe : `bm25`, sans coût de maintenance, a le meilleur point estimé de Qualité après mise à jour sur les deux Scénarios (écarts non significatifs).
- Copies versionnées des chiffres : `docs/resultats-maintenance/` (`maintenance.csv`, `pairs.csv` et écart apparié de chaque Exécution citée).
- Variante `nemotron-3-nano:4b` du `doc-projet` non lancée (plafond de dépense du lot) ; l'effet du Generator n'est mesuré que sur le Mini-corpus.

Correctifs

- Plafonds de sortie relevés après la première Exécution réelle (`summary_max_tokens` de `pageindex` à 1 024, `compile_max_tokens` de `llm_wiki` à 32 768), qui tronquaient sans erreur.
- Borne de coût par question d'`agentic` exprimée en EUR, la devise des modèles locaux.

## 0.3.1

Contenu

- Page d'annotation des Juges (`librarian-bench annotations page`) migrée vers la charte générique v2.1 : thème sombre par défaut, clair sous `prefers-color-scheme: light` et `[data-theme="light"]`, jetons de la charte, bouton principal neutre, verdicts Oui / Non en aplats de statut, bascule « Sans objet » en modèle de sélection (`primaire-doux`, texte `texte`, contour `primaire`), texte indicatif du champ de note en `texte-attenue`, contours `trait-fort`, focus visible, filet or sous le titre, Sora et Atkinson Hyperlegible avec leurs piles de repli.
- Test de la page (`tests/unit/report/test_page_annotation_charte.py`) : contrastes 4,5:1 et 3:1 dans les deux thèmes, pas d'aplat bleu de bouton, pas de couleur hors jetons.
- Captures dans `docs/media/charte-v2/`.

Limites

- La page reste autonome et hors ligne : les polices de la charte ne sont pas incorporées, le repli système s'applique si elles sont absentes du poste.
- Le README n'a ni schéma mermaid ni badge : rien à migrer. Les polices DejaVu de `scripts/fonts/` (génération de PDF) et les corpus (`corpora/`) ne changent pas.
- Les pages d'annotation déjà générées gardent l'ancien style jusqu'à leur régénération.
- Exemption de provenance : la clé `localStorage` garde le préfixe `wl-annot-` de l'ancien nom du projet (WaveLibrarian). La renommer ferait perdre aux annotateurs leur progression enregistrée dans le navigateur.

## 0.3.0

- Changement de nom : WaveLibrarian devient **LibrarianBench** (dépôt `librarian-bench`, paquet
  `librarian_bench`, commande `librarian-bench`). Pas d'alias de l'ancienne commande `wl`.
  Les anciens liens GitHub `Aliquanto3/wavelibrarian` redirigent vers le nouveau dépôt.
- Dépôt rendu générique : plus de référence à une marque tierce, ni d'information interne.
- Migration des données : le dossier d'état par défaut passe de `./.wl` à `./.librarian-bench`.
  Au premier lancement, l'ancien dossier est copié (bases SQLite reconnues à leur en-tête et copiées
  par l'API de sauvegarde, sans leurs `-wal`/`-shm` ni les fichiers de verrou et les venvs) ; il
  n'est jamais supprimé. Si la copie échoue, LibrarianBench continue d'utiliser `./.wl` (avec un
  avertissement) et retente la migration au lancement suivant. Arrêtez les Exécutions lancées avec
  l'ancienne version avant de migrer.
- Variables d'environnement : `LIBRARIAN_BENCH_HOME` remplace `WL_HOME`. L'ancienne reste lue en
  repli, avec un `FutureWarning` unique (visible par défaut).
- Les attributs de trace `wl.*` et le marqueur interne `[[wl:role=…]]` ne changent pas, pour que les
  anciennes Exécutions, caches et empreintes restent lisibles.
- La clé de stockage local `wl-annot-…` des pages d'annotation ne change pas non plus : les verdicts
  déjà saisis dans un navigateur restent retrouvés.
- Code : l'exception racine `WlError` devient `LibrarianBenchError`.

## 0.2.0

Version précédente (WaveLibrarian).
