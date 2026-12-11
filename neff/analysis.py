"""Compose the registered analysis: load -> exclude -> estimate -> intervals.

Everything this module needs already existed. `stats.py` implements every
registered estimator and `panel.py` implements every registered exclusion --
but nothing called them together, so on 11 Dec the study would have been
assembling its own headline number for the first time, under time pressure,
against data it could no longer change. This is the driver, written while
collection is still running and there is still time for what it finds to
matter.

IT IS BLIND BY DEFAULT. `run()` permutes outcomes unless `blind=False` is
passed explicitly. A permuted run breaks the forecast-to-outcome link while
keeping every shape that can break the pipeline -- real missingness, real
ragged days, real event clustering, real panel dimensions -- so it exercises
the whole path and reveals nothing about the effect. The registered plan fixes
every analytic choice in advance, so there is nothing legitimate to gain by
looking early, and a pipeline that has only ever been run on the real numbers
is one whose bugs were found by their effect on the answer.
"""

from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .panel import (
    Panel,
    _rows,
    apply_coverage_exclusion,
    apply_filing_deadline_exclusion,
    apply_settled_question_exclusion,
    apply_stale_source_exclusion,
    load_panel,
)
from .stats import (
    _moving_block_indices,
    block_bootstrap_ci,
    mean_pairwise_correlation,
    n_eff_from_errors,
    pairwise_error_correlations,
)

BLOCK_DAYS = 5        # PREREGISTRATION.md 5.2
N_BOOT = 2000         # PREREGISTRATION.md 5.2
ALPHA = 0.05          # PREREGISTRATION.md 5.2


def resolution_event(source_ref: str) -> str:
    """The settlement that decides a question, which is coarser than the question.

    A Kalshi ticker is SERIES-EXPIRY-STRIKE. Every strike on one ladder settles
    against ONE print: the five KXAAAGASWNJ-26SEP07 rungs at 4.15 through 4.19
    all resolved to 1.0 on 2026-09-07 from a single AAA gas figure. They are one
    surprise observed five times, not five observations.

    EDGAR refs (`edgar:CIK:PERIOD`) carry no strike -- one company's next filing
    is already one event -- so they are returned unchanged.
    """
    if ":" in source_ref:
        return source_ref
    parts = source_ref.split("-")
    return "-".join(parts[:2]) if len(parts) > 2 else source_ref


# Below this many resolved tasks a coverage fraction is a small-sample artefact
# rather than a measurement. It changes NOTHING about whether 5.6 is applied --
# the registered rule runs regardless -- it only makes the driver say out loud
# that the verdict is provisional. Mirrors COVERAGE_MIN_DAYS in
# scripts/check_days.py, which makes the same distinction for the daily alarm.
COVERAGE_JUDGEMENT_MIN_TASKS = 20


def apply_registered_exclusions(panel: Panel) -> Tuple[Panel, Dict[str, object]]:
    """Every exclusion that governs the primary estimate, in one place.

    Kept together deliberately. Each was previously reachable only from tests,
    and an analysis that forgets one silently readmits exactly what it excluded.
    This docstring claimed to be complete while 5.6 was missing from it, which is
    the same failure one level up: the promise was here and the code was not.

    Order is not free. The two ROW rules run first because they change the
    denominator the COLUMN rule measures against -- coverage means coverage of
    the tasks that actually survive into the estimate, not of everything ever
    collected.

    Returns the panel and a report of what the column rule removed, because 5.6
    requires both halves: excluded from the primary panel AND reported separately.

    One registered rule runs before this, in `load_panel`: 3.3's "resolves on or
    before 11 Dec 2026" (deviation 30). It needs the day each resolution was
    recorded, which the panel does not carry, so a resolution recorded after the
    cutoff never reaches a panel at all.
    """
    panel = apply_stale_source_exclusion(panel)      # 11, deviation 3
    panel = apply_filing_deadline_exclusion(panel)   # 11, deviation 16
    panel = apply_settled_question_exclusion(panel)  # 3.3
    panel, below_floor = apply_coverage_exclusion(panel)  # 5.6
    return panel, {"models_below_coverage_floor": below_floor}


def _permute_outcomes(panel: Panel, seed: int) -> Panel:
    """Break the forecast-to-outcome link, keep every shape.

    Errors are recomputed from the shuffled outcomes rather than shuffled
    directly: shuffling the error matrix would carry each row's missingness
    pattern with it and could not produce the error structure the real pipeline
    sees. This keeps NaN exactly where the panel actually failed to answer.
    """
    rng = np.random.default_rng(seed)
    outcomes = np.array(panel.outcomes, dtype=float)
    rng.shuffle(outcomes)
    return Panel(
        forecasts=panel.forecasts,
        outcomes=outcomes,
        errors=panel.forecasts - outcomes[:, None],
        task_ids=list(panel.task_ids),
        model_keys=list(panel.model_keys),
        market_implied=panel.market_implied,
        state=list(panel.state),
        question_ids=list(panel.question_ids),
        asked_on=list(panel.asked_on),
    )


def clamp_binds(rho_bar: float, n_models: int, tol: float = 1e-6) -> bool:
    """Is rho_bar sitting on the floor where N_eff stops meaning anything?

    `stats.n_eff` clamps rho_bar at -1/(M-1), the point below which an
    equicorrelation matrix stops being positive semi-definite. The clamp is
    correct and prevents a division by zero -- but what it returns instead is
    not small, it is astronomical: at M = 9 the blind rehearsal produced an
    N_eff upper bound of 1.1e12 from a panel of five rows.

    A finite nonsense number is more dangerous than an exception, because it
    propagates into a percentile interval and prints. So the driver asks the
    question explicitly rather than letting the value speak for itself.
    """
    if not np.isfinite(rho_bar) or n_models < 2:
        return False
    return rho_bar <= (-1.0 / (n_models - 1)) + tol


def _interval(
    errors: np.ndarray, groups: Sequence, block_size: int, n_boot: int = N_BOOT
) -> Dict[str, float]:
    point, lo, hi = block_bootstrap_ci(
        errors,
        statistic="n_eff",
        block_size=block_size,
        n_boot=n_boot,
        alpha=ALPHA,
        groups=groups,
    )
    # Headroom is N_eff - 1 (PREREGISTRATION.md 2). A shift is monotone, so the
    # percentile interval transforms directly rather than needing its own run.
    return {
        "n_eff": point,
        "n_eff_lo": lo,
        "n_eff_hi": hi,
        "headroom": point - 1.0,
        "headroom_lo": lo - 1.0,
        "headroom_hi": hi - 1.0,
    }


def estimate(panel: Panel, n_boot: int = N_BOOT) -> Dict[str, object]:
    """The registered primary estimate, with every interval 5.2 requires.

    `n_boot` exists so tests can exercise the composition cheaply. It defaults
    to the registered 2000 and production never passes it; the suite gates
    collection, so a full-resample test run would cost every day 60+ seconds of
    the workflow's budget to re-derive a number no test asserts.
    """
    errors = panel.errors
    out: Dict[str, object] = {
        "n_tasks": panel.n_tasks,
        "n_models": panel.n_models,
        "coverage": panel.coverage(),
        "distinct_questions": len(set(panel.question_ids)),
        "distinct_events": len(set(resolution_event(q) for q in panel.question_ids)),
        "rho_bar": mean_pairwise_correlation(errors),
        "point_n_eff": n_eff_from_errors(errors),
    }
    if panel.n_tasks == 0:
        return out

    # 5.2, interval 1 of 2: moving blocks of five TASK-DAYS. Optimistic.
    out["day_blocked"] = _interval(errors, panel.asked_on, BLOCK_DAYS, n_boot)

    # 5.2, interval 2 of 2: whole clusters resampled, block_size=1. Registered
    # AS WRITTEN, on source_ref. This is the interval 5.2 says governs the claim
    # where the two disagree, so it is computed exactly as registered.
    out["event_clustered_registered"] = _interval(errors, panel.question_ids, 1, n_boot)

    # SENSITIVITY, NOT REGISTERED. 11, deviation 5.
    #
    # 5.2 justifies the clustered interval with the CPI ladder -- "every strike
    # on a CPI ladder settles against a single print and therefore shares a
    # single surprise" -- and then operationalises it as `source_ref`. Those are
    # not the same grouping: source_ref CONTAINS the strike, so the ladder it
    # names as the motivating case is split back into one cluster per rung.
    # Measured on the 241 tasks collected to 2026-09-08: 80 source_refs against
    # 40 actual settlements. The interval registered as the conservative bound
    # therefore treats about twice as many clusters as independent as there are,
    # which is the precise error it exists to avoid.
    #
    # The registered interval is not replaced -- 9 gives up the right to revise
    # it and it still governs. This is reported alongside, always labelled.
    events = [resolution_event(q) for q in panel.question_ids]
    out["event_clustered_settlement"] = _interval(errors, events, 1, n_boot)

    # Surfaced, never silently absorbed. If the clamp binds, N_eff is not an
    # effective panel size any more and no interval built on it is reportable;
    # 5.5 already refuses the mirror-image blowup at high rho as "not a
    # reportable headline", and this is the same refusal at the other end.
    # THE TWO HALVES OF THE FORMULA MUST BE ESTIMATED ON THE SAME PANEL.
    #
    #     N_eff = M / (1 + (M - 1) * rho_bar)
    #
    # `stats.n_eff_from_errors` takes M from the column count. `rho_bar` is a
    # mean over pairs that clear `min_overlap`. A model too sparse to form one
    # estimable pair therefore contributes nothing to rho_bar while still raising
    # M -- silently, with no NaN and no error, and in the direction that
    # overstates the panel's independence.
    #
    # The 5.6 coverage floor removes the ordinary version of this before we get
    # here. This catches the version it cannot: a model ABOVE 80% coverage whose
    # answered tasks still fail to overlap anyone else's by `min_overlap`. Named
    # rather than fixed, because M is the registered estimator's own quantity and
    # 9 gives up the right to revise it -- so the honest move is to say the
    # number is not usable, not to quietly compute a different one.
    _, estimable_pairs = pairwise_error_correlations(errors)
    in_a_pair = {i for pair in estimable_pairs for i in pair}
    contributes_nothing = [
        panel.model_keys[i] for i in range(panel.n_models) if i not in in_a_pair
    ]

    out["clamp_binds"] = clamp_binds(float(out["rho_bar"]), panel.n_models)
    out["n_eff_exceeds_m"] = bool(float(out["point_n_eff"]) > panel.n_models + 1e-9)
    warnings_out: List[str] = []
    if out["clamp_binds"]:
        warnings_out.append(
            f"rho_bar {out['rho_bar']:.6f} is at the -1/(M-1) floor for M="
            f"{panel.n_models}: N_eff is unbounded here and must not be reported."
        )
    if out["n_eff_exceeds_m"]:
        warnings_out.append(
            f"N_eff {float(out['point_n_eff']):.3f} exceeds M={panel.n_models}. "
            "That is arithmetically possible when rho_bar < 0, but 'more "
            "independent opinions than forecasters' is not a claim; it means "
            "rho_bar is noise-dominated at this sample size."
        )
    if len(set(panel.asked_on)) < BLOCK_DAYS:
        warnings_out.append(
            f"only {len(set(panel.asked_on))} distinct day(s): the day-blocked "
            f"bootstrap resamples the same day and its interval is degenerate."
        )
    if out["distinct_events"] < 2:
        warnings_out.append(
            f"only {out['distinct_events']} distinct settlement(s): every row "
            "traces to one surprise, so the panel has ~1 independent observation."
        )
    if contributes_nothing:
        warnings_out.append(
            f"{len(contributes_nothing)} model(s) form no estimable pair and so "
            f"contribute nothing to rho_bar, yet still count toward M="
            f"{panel.n_models}: {', '.join(contributes_nothing)}. The two halves "
            "of N_eff are being estimated on different panels; N_eff is not "
            "reportable until they agree."
        )
    out["models_without_an_estimable_pair"] = contributes_nothing
    out["warnings"] = warnings_out
    return out


def asked_before(panel: Panel, first_day_left_out: Optional[str]) -> Panel:
    """Only the task-days asked before `first_day_left_out`. DEVIATION 24's sensitivity.

    Applied BEFORE the registered exclusions, and that order is the point: 5.6 then
    judges each model's coverage on the task-days it is estimated on. `gpt_small` is
    not asked from 2026-10-23, when no host serves it any more; on the whole panel
    5.6 may remove it, and on the task-days asked before its retirement it is
    complete, so there the primary panel keeps all nine models and H3 and H6 keep
    the OpenAI within-family pair. Restricting after the exclusions would carry the
    whole-panel verdict into the sub-panel and defeat the sensitivity.
    """
    if not first_day_left_out:
        return panel
    return _rows(panel, [i for i, day in enumerate(panel.asked_on) if day and day < first_day_left_out])


def run(
    blind: bool = True,
    seed: int = 0,
    model_keys: Optional[List[str]] = None,
    n_boot: int = N_BOOT,
    asked_before_day: Optional[str] = None,
    **load_kwargs,
) -> Dict[str, object]:
    """Load the panel, apply the registered exclusions, estimate.

    `blind=True` (the default) permutes outcomes. Ask for `blind=False` only
    when the freeze has passed and the real estimate is the thing wanted.
    `asked_before_day` is deviation 24's sensitivity (see `asked_before`).
    """
    panel = asked_before(load_panel(model_keys=model_keys, **load_kwargs), asked_before_day)
    before = panel.n_tasks
    models_before = list(panel.model_keys)
    panel, exclusion_report = apply_registered_exclusions(panel)
    if blind:
        panel = _permute_outcomes(panel, seed)

    result = estimate(panel, n_boot=n_boot)
    result["blind"] = blind
    result["tasks_before_exclusions"] = before
    result["tasks_excluded"] = before - panel.n_tasks
    result["models_before_exclusions"] = models_before
    result["models_excluded"] = exclusion_report["models_below_coverage_floor"]
    if asked_before_day:
        result["asked_before"] = asked_before_day

    # 5.6 says "reported separately", not "quietly dropped". A registered panel
    # member leaving the estimate is the single largest thing that can happen to
    # M without anyone deciding it, so it is stated in the result and in the
    # warnings the driver prints.
    below = result["models_excluded"]
    if below:
        result.setdefault("warnings", []).insert(0, (
            f"5.6 coverage floor removed {len(below)} model(s) from the primary "
            f"panel: " + ", ".join(f"{k} at {v:.1%}" for k, v in sorted(below.items()))
            + f". M is {panel.n_models}, not {len(models_before)}, and M is inside "
            f"the estimator. Report these models separately."
        ))
        if panel.n_tasks < COVERAGE_JUDGEMENT_MIN_TASKS:
            result["warnings"].insert(1, (
                f"that coverage verdict rests on {panel.n_tasks} resolved task(s); "
                f"it is registered and applied as registered, but it is not yet a "
                f"stable measurement of a 15-week panel."
            ))
    return result


# --- resampling shared by the hypotheses built after H1 --------------------------------
#
# H2 to H6 each need 5.2's intervals on a statistic `estimate` does not compute.
# They draw them here, so no two of them can mean different things by a resample
# (PREREGISTRATION.md 11, deviation 20).

RESAMPLINGS = ("day_blocked", "event_clustered_registered", "event_clustered_settlement")
GOVERNING = "event_clustered_registered"


def resampled(panel: Panel, statistic: Callable[[np.ndarray], object], n_boot: int = N_BOOT,
              seed: int = 0) -> Dict[str, np.ndarray]:
    """Bootstrap draws of any statistic of a panel's rows, under every interval 5.2 requires.

    `statistic` receives the row indices of one resample and returns a number, or
    a vector computed from that same resample. The resamplings are 5.2's two --
    moving blocks of five task-days, and whole questions (`source_ref`, which
    governs) -- and whole settlements, the sensitivity of deviation 5, run in that
    order from one generator as `h1.tercile_contrast` runs them. Returns an
    (n_boot,) or (n_boot, k) array for each, NaN where a draw was undefined.
    """
    rng = np.random.default_rng(seed)
    groupings = (
        ("day_blocked", panel.asked_on, BLOCK_DAYS),
        ("event_clustered_registered", panel.question_ids, 1),
        ("event_clustered_settlement", [resolution_event(q) for q in panel.question_ids], 1),
    )
    out: Dict[str, np.ndarray] = {}
    for label, groups, block in groupings:
        draws = [np.asarray(statistic(_moving_block_indices(panel.n_tasks, block, rng, groups)),
                            dtype=float) for _ in range(n_boot)]
        out[label] = np.array(draws, dtype=float)
    return out


def percentile_interval(draws: np.ndarray) -> Dict[str, Optional[float]]:
    """The 95% percentile interval of the defined draws, and how many were undefined."""
    values = np.asarray(draws, dtype=float).ravel()
    finite = values[np.isfinite(values)]
    if not finite.size:
        return {"lo": None, "hi": None, "undefined_draws": int(values.size)}
    return {
        "lo": float(np.percentile(finite, 100 * ALPHA / 2)),
        "hi": float(np.percentile(finite, 100 * (1 - ALPHA / 2))),
        "undefined_draws": int(values.size - finite.size),
    }


def sign_of(interval: Optional[Dict[str, Optional[float]]]) -> Optional[int]:
    """+1 if the interval lies above zero, -1 below it, 0 if it holds zero, None if undefined."""
    lo, hi = (interval or {}).get("lo"), (interval or {}).get("hi")
    if lo is None or hi is None:
        return None
    return 1 if lo > 0 else (-1 if hi < 0 else 0)


def claimed_sign(intervals: Dict[str, Dict[str, Optional[float]]]) -> Optional[int]:
    """The sign that may be claimed: the registered interval's, only where settlements agree.

    Deviation 17 (3) makes the claim for H1 the weaker of its question- and
    settlement-clustered verdicts; deviation 20 applies the same rule to every
    interval H2 to H5 decide on. Undefined if either interval is.
    """
    registered = sign_of(intervals.get(GOVERNING))
    settlement = sign_of(intervals.get("event_clustered_settlement"))
    if registered is None or settlement is None:
        return None
    return registered if registered == settlement else 0


def intervals(draws: Dict[str, np.ndarray], column: Optional[int] = None
              ) -> Dict[str, Dict[str, Optional[float]]]:
    """`percentile_interval` of each resampling's draws, or of one column of them."""
    out: Dict[str, Dict[str, Optional[float]]] = {}
    for label, values in draws.items():
        values = np.asarray(values, dtype=float)
        if column is not None and values.ndim == 2:
            values = values[:, column]
        out[label] = percentile_interval(values)
    return out
