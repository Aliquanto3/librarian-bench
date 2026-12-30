# REVIEW.md

Grille de contre-revue de LibrarianBench (relecteur humain ou agent). Tout écart à la section 1 est `Important`.

## 1. Invariants non négociables

- **Couches et confinement (`AD-1`, `import-linter`)** : `cli` > `runner`|`report` > `architectures` > `components` > `evalset` > `scoring` > `corpus` > `llm`|`measure`|`stats` > `config` > `registry` > `ports` > `core`. `anthropic`/`httpx`/`httpx2` confinés à `llm/providers/`, `sentence_transformers` à `components/embedders/`, `opentelemetry`/`codecarbon`/`ecologits` à `measure/` (plus `ecologits` dans `llm/providers/anthropic.py`).
- **Passerelle unique et argent (`AD-3`, `AD-9`)** : tout appel LLM passe par `ctx.gateway` (`MeteredGateway`) ; montants en `Decimal` (jamais `float`), coûts lus depuis `traces.jsonl`, plafond dans `ledger.sqlite`.
- **Étanchéité des références (`AD-6`)** : `Architecture.answer` ne voit que `QuestionInput`, jamais la réponse ni les ancrages de référence.
- **Hors ligne et dépôt public** : suite par défaut sans réseau (`--disable-socket`) ; aucun secret, aucune donnée privée, aucun chemin local, ni sortie de modèle sous licence restrictive (OpenRAIL-M) dans le dépôt.
- **Charte HTML** : pages livrées conformes aux jetons de la charte générique v2.1 (vérifié par `tests/unit/report/test_page_annotation_charte.py`).

## 2. Points d'accroche partagés

Un diff qui touche la colonne de gauche sans vérifier celle de droite est suspect.

| Quand on ajoute ou modifie… | Penser aussi à… |
|---|---|
| Un Composant ou une Architecture | `@register(kind, name)`, `Params` (`extra="forbid"`, `frozen=True`), `index_key()` / `query_params`, `tests/conformance/test_architectures.py` |
| Un rôle LLM (`LLMRole`) | `llm/roles.py` (schéma + clés d'`inputs`) **et** `llm/providers/fake.py` (`AD-4`) |
| Un fournisseur ou une lib confinée | `[tool.importlinter]` dans `pyproject.toml`, `llm/preflight.py` (ou `runner/installer.py`) |
| Un champ YAML ou paramètre de coût | `config/schemas.py` (`extra="forbid"`), `defaults/*.yaml`, `contracts.md` |
| Un résultat publié (`v0.4.0+`) | Copies versionnées dans `docs/resultats-*/` et `tests/unit/test_publication_*.py` |

## 3. Tests exclus de la boucle rapide

Par défaut, `pytest` coupe les sockets (`--disable-socket`) et exclut `real_api` et `real_local`. Quand un provider, un parser/lecteur, une validation ou un contrat partagé change :

- `git grep` des symboles touchés dans tout `tests/` (`tests/real/` et `tests/conformance/` compris) ;
- exécuter les tests ciblés (`uv run pytest -q --tb=short tests/conformance/test_architectures.py` et, pour un test réel local, `uv run pytest -q -m real_local tests/real/<fichier>.py`) ;
- passer le contrôle rapide avant chaque rapport : `uv run python .claude/cost-kit/controle_rapide.py` (`ruff check`, `ruff format --check`, `pyright`, `lint-imports`).

## 4. Concurrence et état partagé

- Verrou `LIBRARIAN_BENCH_HOME/run.lock` ; transactions SQLite `BEGIN IMMEDIATE` (`ledger.sqlite`, `llm_cache.sqlite`) ; journaux JSONL append-only et reprise idempotente par clés (`AD-11`).
- Cache d'index atomique : écriture dans `index/.tmp-<key>/`, ajout de `manifest.json`, puis `os.replace` (`AD-10`).

## 5. Hygiène des tests

- Zéro mock de modules internes : utiliser `fake` (Faux LLM), le faux embedder et `tmp_path`.
- Ne doubler que les frontières externes (API/HTTP, horloge, aléatoire, fichiers hors dépôt).
- Oracles écrits en dur (valeurs, bornes, cas d'erreur, messages) : jamais une formule recopiée du code testé.
