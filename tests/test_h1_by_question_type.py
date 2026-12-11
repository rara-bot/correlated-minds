"""Deviation 30: H1 on each question type alone, and the reading fixed before the final look.

From 2026-10-22 most filing questions could not settle by the freeze, and every
stressed day falls after that, so the question mix differs across VIX terciles.
The pooled H1 still decides H1; these hold the sensitivity and its reading to what
the deviation registers.
"""
import pytest

from neff import h1


def _run(task_days, falsified, stress_estimable=True, lower_top=False):
    return {"task_days": task_days,
            "h1": {"claim": {"falsified": falsified}},
            "terciles": {"stress_vix_level": {"estimable": stress_estimable,
                                              "lower_headroom_in_top_tercile": lower_top}}}


class TestTheReading:
    def test_the_same_claim_and_stress_leg_is_robust(self):
        r = h1.question_mix_reading(_run(2000, False, lower_top=True), _run(1500, False, lower_top=True))
        assert r["agrees"] is True and r["reading"] == "robust to question mix"

    def test_a_different_claim_cannot_be_separated_from_the_mix(self):
        r = h1.question_mix_reading(_run(2000, False, lower_top=True), _run(1500, True))
        assert r["agrees"] is False and r["reading"].startswith("cannot be separated")

    def test_a_different_stress_leg_cannot_be_separated_from_the_mix(self):
        r = h1.question_mix_reading(_run(2000, True, lower_top=True), _run(1500, True, lower_top=False))
        assert r["agrees"] is False

    @pytest.mark.parametrize("type_a", [_run(0, True), _run(1500, True, stress_estimable=False),
                                        {"why_not": "no resolved task-days", "task_days": 0}])
    def test_a_type_a_run_that_cannot_test_the_stress_leg_checks_nothing(self, type_a):
        r = h1.question_mix_reading(_run(2000, True), type_a)
        assert r["agrees"] is None and r["reading"].startswith("untested on Type A")


@pytest.fixture(scope="module")
def runs():
    return {kind: h1.run(n_boot=10, question_kind=kind) for kind in (None, "event", "filing")}


class TestTheDriver:
    def test_the_two_types_split_the_pooled_panel(self, runs):
        assert runs["event"]["task_days"] + runs["filing"]["task_days"] == runs[None]["task_days"]
        assert runs["event"]["task_days"] and runs["filing"]["task_days"]

    def test_only_the_question_mix_changes_not_the_members(self, runs):
        """Restricted after the registered exclusions, so 5.6 is not re-judged."""
        for kind in ("event", "filing"):
            assert runs[kind]["models"] == runs[None]["models"]
            assert runs[kind]["question_kind"] == kind
        assert runs[None]["question_kind"] is None

    def test_every_run_is_blind_by_default(self, runs):
        assert all(r["blind"] for r in runs.values())
