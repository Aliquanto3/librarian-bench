# LibrarianBench

Banc de comparaison des architectures de recherche documentaire IA. Cadrage : `docs/cadrage.md`. Grille de contre-revue : `REVIEW.md` (à lire en priorité).

## Commandes
- Installer : `uv sync`
- Tests ciblés : `uv run pytest -q --tb=short tests/<fichier>` ; suite complète une fois avant intégration : `uv run pytest -q --tb=short`
- Lint / format : `uv run ruff check .` et `uv run ruff format .`
- Typage : `uv run pyright`
- Contrôle rapide (avant chaque rapport de dev-story) : `uv run python .claude/cost-kit/controle_rapide.py`

## Conventions
- Python ≥ 3.12, gestion par `uv`, code dans `src/librarian_bench/`, tests dans `tests/`.
- Dépôt public : aucun secret, aucune donnée client, aucun corpus sous licence restrictive dans le dépôt.
- Enchaînement par story (chaîne hybride `A1` d'`agent-cost-kit` via `story-workflow`) : `dev-story` (Gemini Helium Medium) → `second-avis` (Gemini Helium Medium) → `reviewer` (Claude Opus `medium` via CLI `claude`, repli Antigravity si indisponible) → intégration via PR.
- Branches préfixées (`feat/`, `fix/`, `docs/`, `chore/`, `bench/`, `audit/`), jamais de push direct sur `main` ; sous Windows, créer les worktrees Git hors du dépôt.
