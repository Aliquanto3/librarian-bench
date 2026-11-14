"""Corpus `doc-projet` tiré de l'historique git (story 10.1) : script et corpus livré."""

import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
import yaml

from librarian_bench.corpus import scenario as sc
from librarian_bench.corpus.declare import declare, licence_restrictive
from librarian_bench.corpus.ingest import ingest
from librarian_bench.measure.tokenizers import make_tokenizer

RACINE = Path(__file__).resolve().parents[3]
LIVRE = RACINE / "corpora" / "doc-projet"
IMPL = "_bmad-output/implementation-artifacts"
PRDS = "_bmad-output/planning-artifacts/prds"


@pytest.fixture(scope="module")
def cg() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "corpus_depuis_git", RACINE / "scripts" / "corpus_depuis_git.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["corpus_depuis_git"] = module
    spec.loader.exec_module(module)
    return module


def _git(depot: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(depot), "-c", "user.name=t", "-c", "user.email=t@t.invalid",
         "-c", "commit.gpgsign=false", *args],
        capture_output=True, check=True,
    )  # fmt: skip
    return res.stdout.decode("utf-8")


def _ecrire(depot: Path, fichiers: dict[str, str | bytes | None]) -> None:
    for rel, contenu in fichiers.items():
        p = depot / rel
        if contenu is None:
            p.unlink()
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(contenu if isinstance(contenu, bytes) else contenu.encode("utf-8"))


BASE = {
    "README.md": "# Projet\n\nDépôt C:\\Users\\anael\\projet, contact a.b@example.org.\n"
    "Voir https://example.org/Users/bob/page.\n",
    "docs/guide.md": "# Guide\n\nLancer `~/outil` contre http://localhost:11434.\n",
    "docs/obsolete.md": "# Obsolète\n",
    "docs/stable.md": "# Stable\r\nLigne.\r\n",
    "docs/sous/niche.md": "# Exclu (deux niveaux)\n",
    "docs/notes.txt": "pas du markdown\n",
    f"{PRDS}/prd-ancien-2026/prd.md": "# PRD ancien\n",
    f"{PRDS}/prd-ancien-2026/addendum.md": "# Addendum\n",
    f"{IMPL}/epics.md": "# Exclu\n",
    f"{IMPL}/sprint-status.yaml": "exclu: true\n",
    f"{IMPL}/epic-1-context.md": "# Contexte 1\n",
    f"{IMPL}/8-1-licences.md": "# 8.1\n\nChemin /home/bob/x et /c/Users/anael/y.\n",
    f"{IMPL}/7-1-ancienne.md": "# Exclu (7.x)\n",
    f"{IMPL}/RUN-STATUS.md": "# Exclu\n",
}
CIBLE: dict[str, str | bytes | None] = {
    "README.md": "# Projet v2\n\nDépôt C:\\Users\\anael\\projet.\n",
    "docs/obsolete.md": None,
    "docs/stable.md": "# Stable\nLigne.\n\n\n",  # identique après nettoyage
    f"{PRDS}/prd-ancien-2026/prd.md": None,
    f"{PRDS}/prd-ancien-2026/addendum.md": None,
    f"{PRDS}/prd-nouveau-2026/prd.md": "# PRD renommé\n",
    f"{PRDS}/prd-nouveau-2026/addendum.md": "# Addendum\n",
    f"{IMPL}/9-3-modalité-sans-objet.md": "# 9.3\n\nÉcrit par noreply@anthropic.com.\n",
}


@pytest.fixture
def depot(tmp_path: Path) -> Path:
    d = tmp_path / "depot"
    d.mkdir()
    _git(d, "init", "-q")
    _ecrire(d, dict(BASE))
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "base")
    _git(d, "tag", "base")
    _ecrire(d, CIBLE)
    _git(d, "add", "-A")
    _git(d, "commit", "-qm", "cible")
    _git(d, "tag", "cible")
    return d


def _produire(cg: ModuleType, depot: Path, sortie: Path, scenario: str = "s1", **kw):
    return cg.produire(depot, "base", "cible", scenario, sortie, make_tokenizer("approx"), **kw)


# Fichiers du Jeu d'évaluation (story 10.2) : livrés à côté du corpus, jamais écrits par le script.
JEU_EVALUATION = frozenset({"questions.yaml", "questions-maj-petite.yaml", "validation.md"})


def _arbre(dossier: Path) -> dict[str, bytes]:
    return {
        p.relative_to(dossier).as_posix(): p.read_bytes()
        for p in sorted(dossier.rglob("*"))
        if p.is_file()
    }


# 1. Sélection et noms ---------------------------------------------------------------------


def test_noms_des_documents(cg: ModuleType):
    assert cg.nom_document("README.md") == "README.md"
    assert cg.nom_document("docs/cadrage.md") == "cadrage.md"
    assert cg.nom_document("docs/sous/x.md") is None
    assert cg.nom_document("docs/x.txt") is None
    assert cg.nom_document(f"{PRDS}/prd-a-1/prd.md") == "prd.md"
    assert cg.nom_document(f"{PRDS}/prd-a-1/addendum.md") == "prd-addendum.md"
    arch = "_bmad-output/planning-artifacts/architecture/architecture-x"
    assert cg.nom_document(f"{arch}/ARCHITECTURE-SPINE.md") == "architecture-spine.md"
    assert cg.nom_document(f"{arch}/contracts.md") == "contracts.md"
    assert cg.nom_document(f"{IMPL}/epic-9-context.md") == "epic-9-context.md"
    assert cg.nom_document(f"{IMPL}/9-3-modalité.md") == "9-3-modalité.md"
    for exclu in (
        f"{IMPL}/epics.md",
        f"{IMPL}/RUN-STATUS.md",
        f"{IMPL}/sprint-status.yaml",
        f"{IMPL}/.memlog.md",
        f"{IMPL}/reviews/8-1-revue.md",
        f"{IMPL}/fix-1.md",
        f"{IMPL}/recette-v0.3.md",
        f"{IMPL}/run-autonome.md",
        f"{IMPL}/epic-8-retro-2026-10-20.md",
        f"{IMPL}/7-1-x.md",
        "_bmad-output/planning-artifacts/epics.md",
        "src/README.md",
    ):
        assert cg.nom_document(exclu) is None, exclu


def test_collision_de_noms(cg: ModuleType):
    a, b = f"{PRDS}/prd-a/prd.md", f"{PRDS}/prd-b/prd.md"
    with pytest.raises(cg.ErreurCorpus) as exc:
        cg.selectionner([b, a])
    assert a in str(exc.value) and b in str(exc.value) and "'prd.md'" in str(exc.value)


def test_lecture_git_avec_nom_accentue(cg: ModuleType, depot: Path):
    sha = cg.resoudre(depot, "cible")
    lus = cg.lire_revision(depot, sha)
    assert sorted(lus) == [
        "8-1-licences.md",
        "9-3-modalité-sans-objet.md",
        "README.md",
        "epic-1-context.md",
        "guide.md",
        "prd-addendum.md",
        "prd.md",
        "stable.md",
    ]
    assert lus["prd.md"] == "# PRD renommé\n"


def test_revision_inconnue(cg: ModuleType, depot: Path, tmp_path: Path, capsys):
    code = cg.main(
        ["--depot", str(depot), "--base", "nexiste-pas", "--cible", "cible", "--scenario", "s",
         "--sortie", str(tmp_path / "out"), "--tokenizer", "approx"]
    )  # fmt: skip
    assert code == 2
    assert "révision inconnue : 'nexiste-pas'" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


# 2. Nettoyage -----------------------------------------------------------------------------


def test_nettoyage_chemins_et_adresses(cg: ModuleType):
    texte = (
        "a C:\\Users\\x\\y b\n"
        "c C:/Users/x/y) d\n"
        "e `/c/Users/anael/proj/f.md` g\n"
        "h /home/bob/projet/x.py\n"
        "i /Users/alice/proj]\n"
        "j a.b+c@exemple.fr et noreply@anthropic.com\n"
        "k ~/outil http://localhost:11434 @property nDCG@k @register(\n"
        "l https://example.org/Users/bob/x et D:\\\\serveur\n"
        "m C:\\Users\\x\\Mes Documents\\a.md fin\n"
        "n | C:\\Users\\x\\a.md|b | /home/bob/a,b, puis\n"
        "o https://example.org/-/home/x/y.md https://user@host.org/p file:///C:/Users/x/a\n"
    )
    net, compte = cg.nettoyer(texte)
    assert net == (
        "a <chemin-local> b\n"
        "c <chemin-local>) d\n"
        "e `<chemin-local>` g\n"
        "h <chemin-local>\n"
        "i <chemin-local>]\n"
        "j <adresse> et <adresse>\n"
        "k ~/outil http://localhost:11434 @property nDCG@k @register(\n"
        "l https://example.org/Users/bob/x et D:\\\\serveur\n"
        "m <chemin-local> fin\n"
        "n | <chemin-local>|b | <chemin-local>, puis\n"
        "o https://example.org/-/home/x/y.md https://user@host.org/p file:///<chemin-local>\n"
    )
    assert compte == {"<chemin-local>": 9, "<adresse>": 2}


def test_chemin_compte_une_seule_fois(cg: ModuleType):
    net, compte = cg.nettoyer("C:/Users/x/y")
    assert (net, dict(compte)) == ("<chemin-local>\n", {"<chemin-local>": 1})


def test_fins_de_ligne_et_bom(cg: ModuleType):
    assert cg.nettoyer("\ufeffa\r\nb\rc\n\n\n") == ("a\nb\nc\n", {})
    assert cg.nettoyer("a") == ("a\n", {})


# Ligne réelle de `docs/cadrage.md` à v0.2.0 (ligne 22, tronquée) : les URL restent intactes.
LIGNE_CADRAGE = (
    "| H1 | Le RAG hybride (BM25 + dense + reranker) domine le dense seul, à coût proche | "
    "Partiellement soutenue : l'hybride avec reranker gagne nettement (rappel@5 de 0,59 à 0,82, "
    "[arXiv 2604.01733](https://arxiv.org/html/2604.01733)), mais une fusion RRF non réglée peut "
    "faire moins bien que le dense ([arXiv 2609.22770](https://arxiv.org/abs/2609.22770)) |\n"
)


def test_ligne_reelle_du_cadrage_intacte(cg: ModuleType):
    assert cg.nettoyer(LIGNE_CADRAGE) == (LIGNE_CADRAGE, {})


def test_cadrage_v020_url_intactes(cg: ModuleType):
    res = subprocess.run(
        ["git", "-C", str(RACINE), "show", "v0.2.0:docs/cadrage.md"],
        capture_output=True,
        check=False,
    )
    if res.returncode != 0:
        pytest.skip("tag v0.2.0 absent du clone")
    brut = res.stdout.decode("utf-8")
    net, compte = cg.nettoyer(brut)
    assert brut.count("https://") > 60
    assert net == brut.replace("\r\n", "\n").rstrip("\n") + "\n"
    assert compte == {}


# 2 bis. Garde-fou -------------------------------------------------------------------------


def test_garde_fou_docs_etranger(cg: ModuleType, depot: Path, tmp_path: Path):
    sortie = tmp_path / "repo-racine"
    _ecrire(sortie, {"docs/precieux.md": "# À garder\n", "README.md": "x\n"})
    avant = _arbre(sortie)
    with pytest.raises(cg.ErreurCorpus, match="n'a pas été produit par ce script"):
        _produire(cg, depot, sortie)
    assert _arbre(sortie) == avant


def test_garde_fou_corpus_yaml_etranger(cg: ModuleType, depot: Path, tmp_path: Path):
    sortie = tmp_path / "autre"
    _ecrire(sortie, {"corpus.yaml": "corpus_id: autre\n"})
    with pytest.raises(cg.ErreurCorpus, match="n'a pas été produit"):
        _produire(cg, depot, sortie)
    assert _arbre(sortie) == {"corpus.yaml": b"corpus_id: autre\n"}


def test_garde_fou_sous_dossier(cg: ModuleType, depot: Path, tmp_path: Path):
    sortie = tmp_path / "out"
    _produire(cg, depot, sortie)
    _ecrire(sortie, {"docs/sous/x.md": "# x\n"})
    avant = _arbre(sortie)
    with pytest.raises(cg.ErreurCorpus, match="n'est pas un fichier ordinaire"):
        _produire(cg, depot, sortie)
    assert _arbre(sortie) == avant


def test_autre_base_refusee_sauf_remplacer(cg: ModuleType, depot: Path, tmp_path: Path):
    sortie = tmp_path / "out"
    cg.produire(depot, "cible", "base", "s1", sortie, make_tokenizer("approx"))
    avant = _arbre(sortie)
    with pytest.raises(cg.ErreurCorpus, match="autre base"):
        _produire(cg, depot, sortie)
    assert _arbre(sortie) == avant
    _produire(cg, depot, sortie, remplacer_base=True)
    assert (sortie / "docs" / "obsolete.md").is_file()
    assert not (sortie / "docs" / "9-3-modalité-sans-objet.md").exists()


def test_scenarios_independants(cg: ModuleType, depot: Path, tmp_path: Path):
    sortie = tmp_path / "out"
    _produire(cg, depot, sortie, "s1")
    s1 = {k: v for k, v in _arbre(sortie).items() if "s1" in k}
    _produire(cg, depot, sortie, "s2")
    assert {k: v for k, v in _arbre(sortie).items() if "s1" in k} == s1
    assert (sortie / "scenario" / "s2.yaml").is_file()


# 3. Opérations ----------------------------------------------------------------------------


def test_operations_et_ids_stables(cg: ModuleType):
    base = {"b.md": "x", "c.md": "même", "z z.md": "y", "README.md": "r"}
    cible = {"b.md": "x2", "c.md": "même", "a.md": "n", "README.md": "r2"}
    ops = cg.calculer_operations(base, cible, "maj")
    assert ops == [
        {"id": "modify-README", "op": "modify", "source": "updates/maj/README.md",
         "target": "README.md"},
        {"id": "add-a", "op": "add", "source": "updates/maj/a.md", "target": "a.md"},
        {"id": "modify-b", "op": "modify", "source": "updates/maj/b.md", "target": "b.md"},
        {"id": "delete-z-z", "op": "delete", "target": "z z.md"},
    ]  # fmt: skip
    assert cg.id_operation("add", "9-3-modalité-sans-objet.md") == "add-9-3-modalité-sans-objet"


def test_ids_en_double(cg: ModuleType):
    with pytest.raises(cg.ErreurCorpus, match="id d'opération en double 'add-a'"):
        cg.calculer_operations({}, {"a.md": "1", "a.txt": "2"}, "s")


def test_scenario_produit(cg: ModuleType, depot: Path, tmp_path: Path):
    sortie = tmp_path / "out"
    journal = _produire(cg, depot, sortie)
    scen = yaml.safe_load((sortie / "scenario" / "s1.yaml").read_text(encoding="utf-8"))
    assert scen["scenario_id"] == "doc-projet-s1"
    assert scen["corpus_id"] == "doc-projet"
    assert [(o["id"], o["op"]) for o in scen["operations"]] == [
        ("add-9-3-modalité-sans-objet", "add"),
        ("modify-README", "modify"),
        ("delete-obsolete", "delete"),
        ("modify-prd", "modify"),  # renommage du dossier du PRD : modify, pas delete + add
    ]
    assert dict(journal.operations) == {"add": 1, "modify": 2, "delete": 1}
    assert (journal.documents_base, journal.documents_cible) == (8, 8)
    assert sorted(p.name for p in (sortie / "scenario" / "updates" / "s1").iterdir()) == [
        "9-3-modalité-sans-objet.md",
        "README.md",
        "prd.md",
    ]
    # base : 1 chemin README + 2 chemins 8-1 ; mises à jour : 1 chemin README.
    assert dict(journal.remplacements) == {"<chemin-local>": 4, "<adresse>": 2}
    readme = (sortie / "docs" / "README.md").read_text(encoding="utf-8")
    assert readme == (
        "# Projet\n\nDépôt <chemin-local>, contact <adresse>.\n"
        "Voir https://example.org/Users/bob/page.\n"
    )
    entete = (sortie / "corpus.yaml").read_text(encoding="utf-8")
    assert f"# Révision de base : {journal.base}\n" in entete
    assert entete.startswith(cg.ENTETE_SCRIPT)
    assert "# Opérations : 4\n" in (sortie / "scenario" / "s1.yaml").read_text(encoding="utf-8")
    assert journal.lignes()[3] == "Opérations : 1 add, 2 modify, 1 delete"


def test_scenario_vide_refuse(cg: ModuleType, depot: Path, tmp_path: Path):
    with pytest.raises(cg.ErreurCorpus, match="aucune opération"):
        cg.produire(depot, "base", "base", "s", tmp_path / "o", make_tokenizer("approx"))
    assert not (tmp_path / "o").exists()


def test_id_scenario_invalide(cg: ModuleType, depot: Path, tmp_path: Path):
    with pytest.raises(cg.ErreurCorpus, match="identifiant de Scénario invalide"):
        _produire(cg, depot, tmp_path / "o", "../x")


# 4. Reproductibilité ----------------------------------------------------------------------


def test_reproductible_et_depot_intact(cg: ModuleType, depot: Path, tmp_path: Path):
    _ecrire(depot, {"README.md": "modifié non commité\n", "docs/neuf.md": "# indexé\n"})
    _git(depot, "add", "docs/neuf.md")
    statut, arbre = _git(depot, "status", "--porcelain"), _git(depot, "write-tree")
    _produire(cg, depot, tmp_path / "a")
    _produire(cg, depot, tmp_path / "b")
    _produire(cg, depot, tmp_path / "b")
    assert _arbre(tmp_path / "a") == _arbre(tmp_path / "b")
    assert _git(depot, "status", "--porcelain") == statut
    assert _git(depot, "write-tree") == arbre
    assert (depot / "README.md").read_text(encoding="utf-8") == "modifié non commité\n"


# 5. Bornes --------------------------------------------------------------------------------


def test_borne_documents(cg: ModuleType, depot: Path, tmp_path: Path):
    with pytest.raises(cg.ErreurCorpus) as exc:
        _produire(cg, depot, tmp_path / "o", max_documents=7)
    msg = str(exc.value)
    assert "base 8 Documents" in msg and "cible 8 Documents" in msg
    assert "bornes : 7 Documents, 400000 tokens" in msg
    assert not (tmp_path / "o").exists()


def test_borne_tokens(cg: ModuleType, depot: Path, tmp_path: Path):
    with pytest.raises(cg.ErreurCorpus) as exc:
        _produire(cg, depot, tmp_path / "o", max_tokens=10)
    msg = str(exc.value)
    assert "bornes : 60 Documents, 10 tokens" in msg
    assert msg.count(" tokens") == 3
    assert not (tmp_path / "o").exists()


# 6. Corpus livré --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def livre(tmp_path_factory: pytest.TempPathFactory):
    declare_ = declare(LIVRE / "corpus.yaml")
    return declare_, ingest(declare_, bench_home=tmp_path_factory.mktemp("bench_doc_projet"))


def test_corpus_livre_declare(livre):
    declare_, parse = livre
    assert declare_.spec.publishable is True
    assert not licence_restrictive(declare_.spec.license)
    assert declare_.spec.license == "Apache-2.0"
    assert len(declare_.documents) == 25
    assert len(parse.documents) == 25


@pytest.mark.parametrize(("nom", "attendu"), [("maj-lot", None), ("maj-petite", 1)])
def test_scenarios_livres(livre, nom: str, attendu: int | None):
    _, parse = livre
    chemin = LIVRE / "scenario" / f"{nom}.yaml"
    texte = chemin.read_text(encoding="utf-8")
    entete = next(li for li in texte.splitlines() if li.startswith("# Opérations : "))
    n = int(entete.removeprefix("# Opérations : "))
    changement, _ = sc.appliquer(parse, sc.charger(chemin, parse))
    assert len(changement.added) + len(changement.removed) + len(changement.modified) == n
    if attendu is not None:
        assert n == attendu
        ops = yaml.safe_load(texte)["operations"]
        assert ops == [
            {"id": "modify-cadrage", "op": "modify", "source": "updates/maj-petite/cadrage.md",
             "target": "cadrage.md"}
        ]  # fmt: skip


def test_maj_lot_ajoute_les_specs_accentuees():
    ops = yaml.safe_load((LIVRE / "scenario" / "maj-lot.yaml").read_text(encoding="utf-8"))
    ajouts = {o["target"] for o in ops["operations"] if o["op"] == "add"}
    accentues = {a for a in ajouts if a.startswith("9-") and not a.isascii()}
    assert len(accentues) == 7
    assert "9-3-modalité-sans-objet.md" in ajouts
    assert "epic-9-context.md" in ajouts
    ids = {o["id"] for o in ops["operations"]}
    assert "modify-cadrage" in ids  # même id que dans maj-petite


def test_corpus_livre_sans_chemin_ni_adresse(cg: ModuleType):
    fichiers = [p for d in ("docs", "scenario") for p in (LIVRE / d).rglob("*") if p.is_file()]
    assert len(fichiers) > 25
    for p in fichiers:
        octets = p.read_bytes()
        texte = octets.decode("utf-8")
        assert cg.nettoyer(texte) == (texte, {}), p  # rien à nettoyer (URL comprises)
        assert b"\r" not in octets and texte.endswith("\n") and not texte.endswith("\n\n"), p


def test_corpus_livre_regenere_a_l_identique(cg: ModuleType, tmp_path: Path):
    """Le corpus commité est celui du script, octet pour octet (aucune retouche, ni de ruff)."""
    for rev in ("v0.2.0", "v0.3.0", "d800ca1"):
        res = subprocess.run(
            ["git", "-C", str(RACINE), "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"],
            capture_output=True,
            check=False,
        )
        if res.returncode != 0:
            pytest.skip(f"révision {rev} absente du clone")
    sortie = tmp_path / "doc-projet"
    for cible, nom in (("v0.3.0", "maj-lot"), ("d800ca1", "maj-petite")):
        cg.produire(RACINE, "v0.2.0", cible, nom, sortie, make_tokenizer("approx"))
    produit = _arbre(sortie)
    assert JEU_EVALUATION.isdisjoint(produit)
    livre = {k: v for k, v in _arbre(LIVRE).items() if k not in JEU_EVALUATION}
    assert produit == livre


def test_corpus_livre_profile(tmp_path: Path, bench_home: Path):
    """Critère 7 : `corpus profiler` passe sur le corpus livré (profil test : tokenizer approx)."""
    import json

    from typer.testing import CliRunner

    from librarian_bench.cli import app

    sortie = tmp_path / "profil"
    args = ["corpus", "profiler", str(LIVRE / "corpus.yaml"), "--profil", "test"]
    r = CliRunner().invoke(app, [*args, "--sortie", str(sortie)])
    assert r.exit_code == 0, r.output
    data = json.loads((sortie / "corpus_profile.json").read_text(encoding="utf-8"))
    assert (data["corpus_id"], data["n_documents"], data["tokenizer"]) == (
        "doc-projet",
        25,
        "approx",
    )
    assert data["n_tokens"] > 40_000
