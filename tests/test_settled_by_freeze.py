"""Deviation 30: a resolution recorded after the freeze does not reach the primary panel.

PREREGISTRATION.md 3.3: a question "Resolves on or before 11 Dec 2026, or it is
excluded from the primary analysis." The daily resolver keeps appending after the
freeze -- 299 filing questions are about quarters that end after it -- so without
this rule the primary panel would depend on the day the analysis is run.
"""
import json

import pytest

from neff.config import DATA_FREEZE, PRE_REGISTRATION_ARM, PRIMARY_ARM
from neff.panel import RESOLVED_BY, load_panel


def _write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


RECORDED = {
    "on_the_freeze": "2026-12-11T23:59:00+00:00",
    "after_the_freeze": "2026-12-12T00:01:00+00:00",
    "unreadable": None,
}


@pytest.fixture
def record(tmp_path):
    def build(arm=PRIMARY_ARM):
        tasks, obs, res = tmp_path / "t.jsonl", tmp_path / "o.jsonl", tmp_path / "r.jsonl"
        _write(tasks, [{"task_id": t, "state": {"asked_on": "2026-12-01"}} for t in RECORDED])
        _write(res, [{"task_id": t, "outcome": 1.0, **({"resolved_at": at} if at else {})}
                     for t, at in RECORDED.items()])
        _write(obs, [{"task_id": t, "model_key": k, "forecast": 0.6, "prompt_variant": 0,
                      "arm": arm, "provider": "x", "model_id_returned": "x",
                      "created_at": "2026-12-01T12:00:00Z"}
                     for t in RECORDED for k in ("claude_haiku", "gemini_flash", "llama")])
        return dict(obs_path=obs, resolutions_path=res, tasks_path=tasks)
    return build


def test_the_primary_cutoff_is_the_registered_freeze():
    assert DATA_FREEZE == "2026-12-11"
    assert RESOLVED_BY[PRIMARY_ARM] == DATA_FREEZE


def test_a_resolution_recorded_after_the_freeze_is_not_admitted(record):
    panel = load_panel(**record())
    assert sorted(panel.task_ids) == ["on_the_freeze", "unreadable"]


def test_its_task_is_unresolved_not_dropped_when_unresolved_tasks_are_wanted(record):
    panel = load_panel(require_resolved=False, **record())
    outcome = dict(zip(panel.task_ids, panel.outcomes))
    assert outcome["on_the_freeze"] == 1.0
    assert outcome["after_the_freeze"] != outcome["after_the_freeze"]  # NaN


def test_an_arm_that_registers_no_cutoff_reads_every_resolution(record):
    panel = load_panel(arm=PRE_REGISTRATION_ARM, **record(arm=PRE_REGISTRATION_ARM))
    assert sorted(panel.task_ids) == sorted(RECORDED)


def test_an_explicit_cutoff_replaces_the_registered_one(record):
    paths = record()
    assert sorted(load_panel(resolved_by="2026-12-12", **paths).task_ids) == sorted(RECORDED)
    assert sorted(load_panel(resolved_by="", **paths).task_ids) == sorted(RECORDED)
    assert load_panel(resolved_by="2026-12-10", **paths).task_ids == ["unreadable"]
