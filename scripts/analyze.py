#!/usr/bin/env python
"""Run every registered analysis. Blind unless the freeze has passed.

    ./.venv/bin/python scripts/analyze.py                 # blind: outcomes permuted
    ./.venv/bin/python scripts/analyze.py --out run.json  # and write the result
    ./.venv/bin/python scripts/analyze.py --unblind       # refuses before 2026-12-12

A blind run is safe on any day and is how the pipeline is exercised: every shape
that can break it is real, and the forecast-to-outcome link is not. H2's statistic
reads no outcome, so its blind run shuffles ambiguity among the task-days that
have one instead. The only registered unblinded looks are the Week-5 fit
(`scripts/week5_prediction.py --publish`) and this script after the 11 Dec freeze
(PREREGISTRATION.md 11, deviation 17).

What it runs: the primary estimate with both registered intervals
(`analysis.run`); every quantity the plan reports always (`report`, the 5.4(a)
logprob re-estimate among them); H1 (`h1`); and H2 to H6 (`h2` to `h6`,
deviation 20). H3 and H6 are judged on the task-days asked before the first
retirement, and their primary-panel runs are reported beside them (deviation 27).
H1 is run again on each question type alone, read by `h1.question_mix_reading`,
and reported beside the pooled H1, which alone decides it (deviation 30).
What it does not run is listed in its output, so nobody mistakes a missing analysis
for a null one.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from neff import analysis, h1, h2, h3, h4, h5, h6, logprobs, report  # noqa: E402
from neff.config import DATA_FREEZE, RETIREMENTS  # noqa: E402
from neff.panel import bridge_report, load_panel, reliability_report  # noqa: E402

NOT_RUN = [
    "H2 rationale similarity: exploratory, demoted by PREREGISTRATION.md 4 (H2) for want of "
    "a validated method",
]


def _clean(value):
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if isinstance(value, np.ndarray):
        return _clean(value.tolist())
    if isinstance(value, (float, np.floating)):
        return None if not math.isfinite(float(value)) else float(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def _h1_line(part) -> str:
    """One H1 run in words: the claim, the stress leg, the sample. No estimate."""
    if part.get("why_not"):
        return f"untested ({part['why_not']})"
    claim, legs = (part.get("h1") or {}), h1._legs(part)
    stress = ("untested" if legs[1] is None else
              "lower headroom in the top VIX tercile" if legs[1] else
              "no lower headroom in the top VIX tercile")
    return (f"{'falsified' if legs[0] else 'not falsified'}; stress leg: {stress}; "
            f"{part.get('task_days')} task-days" + ("  (provisional)" if claim.get("provisional") else ""))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--unblind", action="store_true")
    parser.add_argument("--n-boot", type=int, default=analysis.N_BOOT)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    today = datetime.now(timezone.utc).date().isoformat()
    if args.unblind and today <= DATA_FREEZE:
        raise SystemExit(f"REFUSING to unblind on {today}: the registered final look is after "
                         f"the {DATA_FREEZE} freeze. The Week-5 fit has its own script.")
    blind = not args.unblind
    common = dict(blind=blind, seed=args.seed)

    primary = analysis.run(n_boot=args.n_boot, **common)
    panel, _ = analysis.apply_registered_exclusions(load_panel())
    if blind and panel.n_tasks:
        panel = analysis._permute_outcomes(panel, args.seed)
    derived = logprobs.derived_forecasts(panel.task_ids, panel.model_keys)
    result = {
        "blind": blind,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "primary": primary,
        "report": report.registered_report(panel, n_boot=args.n_boot,
                                           reliabilities=reliability_report(), derived=derived),
        "h1": h1.run(n_boot=args.n_boot, **common),
        # Deviation 30: H1 on each question type alone, everything else as registered.
        "h1_by_question_type": {kind: h1.run(n_boot=args.n_boot, question_kind=kind, **common)
                                for kind in ("event", "filing")},
        "h2": h2.run(n_boot=args.n_boot, **common),
        "h3": h3.run(n_boot=args.n_boot, **common),
        "h4": h4.run(n_boot=args.n_boot, **common),
        "h5": h5.run(n_boot=args.n_boot, **common),
        "h6": h6.run(**common),
        # Forecasts only, so identical blind or unblinded (deviation 23).
        "serving_route_bridge": bridge_report(),
        # Deviation 24: a member no host serves any more is not asked from its
        # retirement. The primary estimate, H3 and H6 again, on the task-days asked
        # before it, with the registered exclusions applied to that sub-panel -- so
        # the retired member is judged by 5.6 on the days it was asked.
        "before_retirement": {
            key: {"asked_before": day,
                  "primary": analysis.run(n_boot=args.n_boot, asked_before_day=day, **common),
                  "h3": h3.run(n_boot=args.n_boot, asked_before_day=day, **common),
                  "h6": h6.run(asked_before_day=day, **common)}
            for key, day in sorted(RETIREMENTS.items())
        },
        "not_run": NOT_RUN,
    }
    # Deviation 27: H3 and H6 are judged on the task-days asked before the first
    # retirement, where all three within-family pairs exist. Their primary-panel runs
    # above stay in the report and do not decide.
    first = min(RETIREMENTS, key=RETIREMENTS.get)
    before_first = result["before_retirement"][first]
    result["h3_h6_confirmatory"] = {"asked_before": RETIREMENTS[first],
                                    "h3": before_first["h3"], "h6": before_first["h6"]}
    result["h1_question_mix"] = h1.question_mix_reading(result["h1"],
                                                        result["h1_by_question_type"]["event"])
    result = _clean(result)
    print(("BLIND -- outcomes permuted; every number below is meaningless by design"
           if blind else "UNBLINDED"))
    print(f"task-days {primary.get('n_tasks')}  models {primary.get('n_models')}  "
          f"excluded {primary.get('models_excluded')}")
    for warning in primary.get("warnings", []):
        print(f"  ! {warning}")
    print(f"h1: {_h1_line(result['h1'])}")
    for kind, label in (("event", "Type A only"), ("filing", "Type B only")):
        print(f"h1 on {label} (reported, does not decide; deviation 30): "
              f"{_h1_line(result['h1_by_question_type'][kind])}")
    print(f"h1 question mix (deviation 30): {result['h1_question_mix']['reading']}")
    confirmatory = result["h3_h6_confirmatory"]
    for key, part in (("h2", result["h2"]), ("h3", confirmatory["h3"]),
                      ("h4", result["h4"]), ("h6", confirmatory["h6"])):
        print(f"{key}: {part.get('verdict')}"
              + ("  (provisional)" if part.get("provisional") else ""))
    for key in ("h3", "h6"):
        print(f"{key} on the primary panel (reported, does not decide; deviation 27): "
              f"{result[key].get('verdict')}")
    print("not run:", "; ".join(NOT_RUN))
    if args.out:
        args.out.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
        print(f"written {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
