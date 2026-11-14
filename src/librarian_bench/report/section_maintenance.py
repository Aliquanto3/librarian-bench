"""Section « Maintenance » de `report.md` et `maintenance.csv` (story 10.3, FR-58).

Par Configuration (et par Palier) : ce que coûte le Poste `update` et ce que la mise à jour fait à
la Qualité. Elle réutilise `calculer_couts` (coûts, énergie, appels), `calculer_fraicheur` et les
règles de `scores` ; seuls les tokens et la durée du Poste `update` se lisent de `traces.jsonl`.
Sans Scénario déclaré : ni section ni fichier.
"""

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import yaml

from librarian_bench import registry
from librarian_bench.core.errors import ConfigError
from librarian_bench.core.jsonl import lire_jsonl
from librarian_bench.report.couts import Couts, LigneCout, _q
from librarian_bench.report.fraicheur import LigneFraicheur
from librarian_bench.report.lecture import Execution, lire_json
from librarian_bench.report.scores import QUALITE, TOUS, etiquette_palier, qualite, verdicts_oui_non
from librarian_bench.stats import mcnemar
from librarian_bench.stats.bootstrap import bootstrap_ci, graine_derivee

log = logging.getLogger(__name__)

SOURCE_RUNNER = "runner"
SOURCE_SCENARIO = "scenario"
ENTETE_MAINTENANCE = [
    "config_id", "tier", "incremental", "docs_changed", "docs_changed_source", "update_calls",
    "update_input_tokens", "update_output_tokens", "update_cost_real", "update_cost_fake",
    "update_kwh", "update_seconds", "per_doc_cost_real", "per_doc_input_tokens",
    "per_doc_output_tokens", "per_doc_kwh", "per_doc_seconds", "ratio_cost_update_indexing",
    "ratio_tokens_update_indexing", "base_quality", "base_ci_low", "base_ci_high", "base_correct",
    "base_wrong", "base_abstained", "after_quality", "after_ci_low", "after_ci_high",
    "after_correct", "after_wrong", "after_abstained", "freshness", "mcnemar_n", "mcnemar_b",
    "mcnemar_c", "mcnemar_p", "update_cost_uncached", "per_doc_cost_uncached",
    "update_cache_hits", "indexing_cost_uncached",
]  # fmt: skip
_ZERO = Decimal(0)
_Cle = tuple[str, int | None]  # (config_id, tier)


@dataclass(frozen=True)
class QualitePhase:
    """Réponses `ok` notées (Qualité connue) d'une phase : `juste + faux + abstention = n`."""

    n: int
    qualite: float | None
    ci_low: float | None
    ci_high: float | None
    juste: int
    faux: int
    abstention: int


@dataclass(frozen=True)
class LigneMaintenance:
    config_id: str
    tier: int | None
    incremental: bool | None  # `None` : Architecture inconnue du registre
    docs_changed: int | None
    docs_source: str  # SOURCE_RUNNER ou SOURCE_SCENARIO
    appels: int
    tokens_in: int
    tokens_out: int
    cout_reel: Decimal
    cout_fake: Decimal
    kwh: Decimal
    methode_energie: str  # `measured`, `mixed`, `estimated` ou « — »
    energies_multiples: bool
    secondes: Decimal
    indexing_cout: Decimal
    indexing_tokens: int
    base: QualitePhase
    apres: QualitePhase
    fraicheur: LigneFraicheur | None
    mcnemar: mcnemar.ResultatMcNemar | None
    # Story 10.6 : coût API hors cache (`api_uncached`, sans possession, converti en EUR) des
    # Postes `update` et `indexing`, et appels du Poste `update` servis par le Cache de réponses.
    cout_hors_cache: Decimal = _ZERO
    indexing_hors_cache: Decimal = _ZERO
    hits_cache: int = 0

    def par_doc(self, x: Decimal | int) -> Decimal | None:
        if not self.docs_changed:
            return None
        return Decimal(x) / self.docs_changed

    @property
    def ratio_cout(self) -> Decimal | None:
        return self.cout_reel / self.indexing_cout if self.indexing_cout else None

    @property
    def ratio_tokens(self) -> Decimal | None:
        if not self.indexing_tokens:
            return None
        return Decimal(self.tokens_in + self.tokens_out) / self.indexing_tokens


def _comptes_scenario(ex: Execution) -> int | None:
    """Nombre d'opérations du Scénario déclaré (repli sans `corpus_change.json`)."""
    if not ex.experience.scenario:
        return None
    try:
        with open(ex.experience.scenario, encoding="utf-8") as f:
            ops = yaml.safe_load(f)["operations"]
        return sum(1 for o in ops if o.get("op") in ("add", "modify", "delete"))
    except (OSError, yaml.YAMLError, KeyError, TypeError, AttributeError):
        log.warning("Scénario illisible : Documents changés inconnus")
        return None


def _changes(ex: Execution) -> dict[tuple[str, int | None], int]:
    brut = lire_json(ex.run_dir / "corpus_change.json")
    sortie: dict[tuple[str, int | None], int] = {}
    if not isinstance(brut, list):
        return sortie
    for e in brut:
        try:
            tier = e["tier"] if isinstance(e["tier"], int) else None
            sortie[(str(e["parser"]), tier)] = sum(
                len(e[k]) for k in ("added", "modified", "removed")
            )
        except (KeyError, TypeError):
            continue
    return sortie


def _traces(ex: Execution) -> dict[tuple[str, str, int | None, str, str], list[Any]]:
    """(config, condition, tier, phase, poste) -> [tokens entrée, tokens sortie, secondes, hits
    du Cache]."""
    sortie: dict[tuple[str, str, int | None, str, str], list[Any]] = {}
    for s in lire_jsonl(ex.run_dir / "traces.jsonl"):
        config, post = s.get("wl.config_id"), s.get("wl.post")
        if not config or post not in ("indexing", "update") or s.get("wl.resumed") is True:
            continue
        tier = s.get("wl.tier")
        cle = (
            str(config), str(s.get("wl.condition", "standard")),
            tier if isinstance(tier, int) else None, str(s.get("wl.phase", "base")), str(post),
        )  # fmt: skip
        acc = sortie.setdefault(cle, [0, 0, _ZERO, 0])
        for i, nom in ((0, "gen_ai.usage.input_tokens"), (1, "gen_ai.usage.output_tokens")):
            v = s.get(nom)
            if isinstance(v, int) and not isinstance(v, bool):
                acc[i] += v
        lat = s.get("wl.latency_s")
        hit = s.get("wl.llm_cache_hit") is True
        acc[3] += int(hit)
        if not hit and isinstance(lat, int | float):
            acc[2] += Decimal(str(lat))
    return sortie


def _qualite_phase(
    ex: Execution, config: str, tier: int | None, phase: str
) -> tuple[QualitePhase, dict[str, bool]]:
    valeurs: list[float] = []
    par_question: dict[str, bool] = {}
    juste = faux = abstention = 0
    for a in sorted(ex.reponses.values(), key=lambda r: r.question_id):
        if (a.config_id, a.condition, a.tier, a.phase) != (config, "standard", tier, phase):
            continue
        q = ex.jeu.get(a.question_id)
        if q is None or a.status != "ok" or q.contaminated_by:
            continue
        oui = qualite(q, verdicts_oui_non(ex, a.answer_id))
        if oui is None:
            continue
        valeurs.append(float(oui))
        par_question[q.id] = oui
        if a.abstained:
            abstention += 1
        elif oui:
            juste += 1
        else:
            faux += 1
    s = ex.experience.stats
    ic = bootstrap_ci(
        valeurs,
        seed=graine_derivee(
            ex.experience.seed, config, "standard", etiquette_palier(tier), phase, TOUS, QUALITE
        ),
        n_resamples=s.resamples,
        confidence=s.confidence,
    )
    resultat = QualitePhase(
        len(valeurs),
        None if ic is None else ic.mean,
        None if ic is None else ic.low,
        None if ic is None else ic.high,
        juste,
        faux,
        abstention,
    )
    return resultat, par_question


def qualite_par_question(
    ex: Execution, config: str, tier: int | None, phase: str
) -> dict[str, bool]:
    """Qualité de chaque Question notée d'une phase (Condition standard, Questions non
    contaminées, Réponses `ok`) : les vecteurs de la section, pour un écart apparié (story 10.6)."""
    return _qualite_phase(ex, config, tier, phase)[1]


def _incremental(architecture: str) -> bool | None:
    try:
        registry.discover()
        classe: Any = registry.get("architecture", architecture)
        return bool(classe.capabilities.incremental_update)
    except (ConfigError, AttributeError):
        return None


def _energie(ligne: LigneCout | None) -> tuple[Decimal, str, bool]:
    """kWh d'une seule méthode (mesuré, sinon mixte, sinon estimé) : jamais additionnées (AD-17)."""
    if ligne is None:
        return _ZERO, "—", False
    presentes = [
        (m, v)
        for m, v in (
            ("measured", ligne.kwh_measured),
            ("mixed", ligne.kwh_mixed),
            ("estimated", ligne.kwh_estimated),
        )
        if v
    ]
    if not presentes:
        return _ZERO, "—", False
    return presentes[0][1], presentes[0][0], len(presentes) > 1


def calculer_maintenance(
    ex: Execution, couts: Couts, fraicheur: list[LigneFraicheur]
) -> list[LigneMaintenance]:
    """Une ligne par (Configuration, Palier) ayant un Poste `update` ou une Réponse `after_update`
    en Condition standard ; vide sans Scénario."""
    if not ex.experience.scenario:
        return []
    lignes_cout = {c.cle: c for c in couts.lignes}
    traces = _traces(ex)
    cles: set[_Cle] = {
        (c.cle[0], c.cle[2])
        for c in couts.lignes
        if c.cle[1] == "standard" and c.cle[3] == "after_update" and c.cle[4] == "update"
    } | {
        (a.config_id, a.tier)
        for a in ex.reponses.values()
        if a.condition == "standard" and a.phase == "after_update"
    }
    changes = _changes(ex)
    repli = _comptes_scenario(ex)
    confs = {c.id: c for c in ex.experience.configurations}
    fraich = {(f.cle[0], f.cle[2]): f for f in fraicheur if f.cle[1] == "standard"}
    sortie: list[LigneMaintenance] = []
    for config, tier in sorted(cles, key=lambda k: (k[0], -1 if k[1] is None else k[1])):
        conf = confs.get(config)
        parser = conf.parser.name if conf else ""
        if (parser, tier) in changes:
            docs, source = changes[(parser, tier)], SOURCE_RUNNER
        else:
            docs, source = repli, SOURCE_SCENARIO
        cu = lignes_cout.get((config, "standard", tier, "after_update", "update"))
        ci = lignes_cout.get((config, "standard", tier, "base", "indexing"))
        tu = traces.get((config, "standard", tier, "after_update", "update"), [0, 0, _ZERO, 0])
        ti = traces.get((config, "standard", tier, "base", "indexing"), [0, 0, _ZERO, 0])
        kwh, methode, multiples = _energie(cu)
        base, qb = _qualite_phase(ex, config, tier, "base")
        apres, qa = _qualite_phase(ex, config, tier, "after_update")
        sortie.append(
            LigneMaintenance(
                config, tier, _incremental(conf.architecture) if conf else None, docs, source,
                cu.n_calls if cu else 0, tu[0], tu[1], cu.real if cu else _ZERO,
                cu.fake if cu else _ZERO, kwh, methode, multiples, tu[2],
                ci.real if ci else _ZERO, ti[0] + ti[1], base, apres, fraich.get((config, tier)),
                mcnemar.compare(qb, qa), cu.api_uncached if cu else _ZERO,
                ci.api_uncached if ci else _ZERO, tu[3],
            )
        )  # fmt: skip
    return sortie


# --- CSV -------------------------------------------------------------------------------------


def _k(x: Decimal | None) -> str:
    return "" if x is None else f"{x:.9f}"


def _qd(x: Decimal | None) -> str:
    return "" if x is None else _q(x)


def _f(x: float | None) -> str:
    return "" if x is None else f"{x:.6f}"


def lignes_csv(lignes: list[LigneMaintenance]) -> list[list[Any]]:
    sortie: list[list[Any]] = []
    for x in lignes:
        mc = x.mcnemar
        phases: list[Any] = []
        for p in (x.base, x.apres):
            phases += [_f(p.qualite), _f(p.ci_low), _f(p.ci_high), p.juste, p.faux, p.abstention]
        sortie.append(
            [
                x.config_id, "all" if x.tier is None else x.tier,
                "" if x.incremental is None else str(x.incremental).lower(),
                "" if x.docs_changed is None else x.docs_changed, x.docs_source, x.appels,
                x.tokens_in, x.tokens_out, _q(x.cout_reel), _q(x.cout_fake), f"{x.kwh:.9f}",
                f"{x.secondes:.6f}", _qd(x.par_doc(x.cout_reel)), _k(x.par_doc(x.tokens_in)),
                _k(x.par_doc(x.tokens_out)), _k(x.par_doc(x.kwh)), _k(x.par_doc(x.secondes)),
                _k(x.ratio_cout), _k(x.ratio_tokens), *phases,
                "" if x.fraicheur is None else _f(x.fraicheur.taux),
                "" if mc is None else mc.n_common, "" if mc is None else mc.b,
                "" if mc is None else mc.c, "" if mc is None else _f(mc.p_value),
                _q(x.cout_hors_cache), _qd(x.par_doc(x.cout_hors_cache)), x.hits_cache,
                _q(x.indexing_hors_cache),
            ]
        )  # fmt: skip
    return sortie


# --- Markdown --------------------------------------------------------------------------------


def _nb(x: float | Decimal, decimales: int = 2) -> str:
    return f"{float(x):.{decimales}f}".replace(".", ",")


def _opt(x: Decimal | None, decimales: int = 4) -> str:
    return "—" if x is None else _nb(x, decimales)


def _pct(n: int, total: int) -> str:
    return "—" if total == 0 else _nb(100 * n / total, 1) + " %"


def _table(entete: list[str], lignes: list[list[str]]) -> list[str]:
    sortie = ["| " + " | ".join(entete) + " |", "| " + " | ".join("---" for _ in entete) + " |"]
    sortie += ["| " + " | ".join(ligne) + " |" for ligne in lignes]
    return [*sortie, ""]


def _qualite_texte(p: QualitePhase) -> str:
    if p.qualite is None or p.ci_low is None or p.ci_high is None:
        return "n/a"
    return f"{_nb(p.qualite)} [{_nb(p.ci_low)} ; {_nb(p.ci_high)}]"


def section_maintenance(lignes: list[LigneMaintenance]) -> list[str]:
    """Deux tableaux (coût du Poste `update`, qualité par phase) ; vide sans ligne."""
    if not lignes:
        return []
    cout: list[list[str]] = []
    qual: list[list[str]] = []
    for x in lignes:
        etiquette = f"`{x.config_id}`"
        if x.incremental is False:
            etiquette += " (réindexation complète)"
        palier = etiquette_palier(x.tier)
        docs = "n/a" if x.docs_changed is None else str(x.docs_changed)
        if x.docs_source == SOURCE_SCENARIO and x.docs_changed is not None:
            docs += " (compté sur le Scénario)"
        energie = f"{x.kwh:.6f} ({x.methode_energie})" + (" +" if x.energies_multiples else "")
        cout.append(
            [
                etiquette, palier, docs, str(x.appels), str(x.tokens_in), str(x.tokens_out),
                _nb(x.cout_reel, 4), _nb(x.cout_fake, 4), energie, _nb(x.secondes, 3),
                _opt(x.par_doc(x.cout_reel)), _opt(x.par_doc(x.tokens_in + x.tokens_out), 1),
                _opt(x.ratio_cout), _opt(x.ratio_tokens),
            ]
        )  # fmt: skip
        mc = x.mcnemar
        fr = x.fraicheur
        ligne = [etiquette, palier]
        for p in (x.base, x.apres):
            ligne += [
                _qualite_texte(p), _pct(p.juste, p.n), _pct(p.faux, p.n), _pct(p.abstention, p.n)
            ]  # fmt: skip
        ligne += [
            "n/a" if fr is None or fr.taux is None else _nb(fr.taux),
            "n/a" if mc is None else f"{mc.n_common} (b {mc.b}, c {mc.c})",
            "n/a" if mc is None else _nb(mc.p_value, 3),
        ]
        qual.append(ligne)
    return [
        "## Maintenance",
        "",
        "Coût du Poste `update` par Configuration (Condition standard, phase `after_update`) : "
        "appels, tokens (`gen_ai.usage.*`), coût réel (possession comprise ; le fictif, à part, "
        "ne s'additionne jamais), énergie d'une seule méthode (mesurée, sinon mixte, sinon "
        "estimée ; « + » : d'autres méthodes existent, non additionnées). Appels et tokens "
        "comptent aussi les appels servis par le Cache (tokens demandés, comme les appels de la "
        "section Coûts), jamais les appels repris. Durée = somme des latences d'appel "
        "(`wl.latency_s`) des spans du Poste, hors appels servis par le Cache (ils portent la "
        "latence d'origine) et repris ; ce n'est pas un temps mur. « Par Document » divise par "
        "le nombre de Documents changés (ajoutés + modifiés + supprimés) ; ratio = `update` / "
        "`indexing` (« — » si `indexing` vaut 0). Une Configuration non incrémentale réindexe "
        "tout : son coût `update` est celui de la réindexation.",
        "",
        *(
            [
                "« Compté sur le Scénario » : Exécution sans `corpus_change.json` ; le nombre "
                "est celui des opérations du Scénario, le même pour chaque Palier, même si un "
                "Palier ne contient pas tous les Documents touchés.",
                "",
            ]
            if any(x.docs_source == SOURCE_SCENARIO for x in lignes)
            else []
        ),
        *_table(
            [
                "Configuration",
                "Palier",
                "Documents changés",
                "Appels",
                "Tokens entrée",
                "Tokens sortie",
                "€ réel",
                "€ fictif",
                "kWh (méthode)",
                "Durée (s)",
                "€ / Document",
                "Tokens / Document",
                "Ratio € update/indexing",
                "Ratio tokens update/indexing",
            ],
            cout,
        ),  # fmt: skip
        "Qualité par phase (Condition standard, Questions non contaminées, Réponses `ok` "
        "notées) avec IC bootstrap ; juste, faux et abstention (Réponse `ok` abstenue) sont des "
        "parts des Réponses notées et totalisent 100 %. McNemar exact apparié sur les Questions "
        "communes aux deux phases (b : juste avant et faux après, c : l'inverse). La Fraîcheur "
        "est celle de la section Fraîcheur.",
        "",
        *_table(
            [
                "Configuration",
                "Palier",
                "Qualité base",
                "Juste base",
                "Faux base",
                "Abstention base",
                "Qualité après",
                "Juste après",
                "Faux après",
                "Abstention après",
                "Fraîcheur",
                "n commun",
                "p McNemar",
            ],
            qual,
        ),  # fmt: skip
    ]
