"""Offline tests for the final-project additions (no API key or network needed).

  * the 20-claim answer key agrees with the rule-based reference
  * evidence checks (calculator backing, meal-day coverage, unsupported numbers)
  * the enforced variant's gate refuses unsupported submissions, then gives up
  * violation / missing-field matching used for grading
  * statistics helpers and experiment resume
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import agent  # noqa: E402
import analyze  # noqa: E402
import experiment  # noqa: E402
from evaluate import (finding_mentioned, grade, load_answer_key,  # noqa: E402
                      missing_coverage, reference_review, violation_coverage)
from evidence import (evidence_gaps, meal_day_covered, multi_meal_days,  # noqa: E402
                      policy_coverage, unsupported_numbers)
from test_offline import FakeLLM, _turn  # noqa: E402
from tools import calculate, load_claim  # noqa: E402


def _calc(expr):
    return {"tool": "calculate", "input": {"expression": expr},
            "output": calculate(expr), "is_error": False}


def _call(tool, inp, out=None, err=False):
    return {"tool": tool, "input": inp, "output": out or {}, "is_error": err}


SUBMIT_002 = {"decision": "FLAG_FOR_REVIEW", "claim_total": 714.3,
              "reasons": ["Meals on 2026-10-12 total 103.0, over the 75.0 daily limit by 28.0."],
              "policy_violations": ["Meals on 2026-10-12: 103.0 > 75.0"],
              "missing_information": []}


class AnswerKeyTests(unittest.TestCase):
    def test_twenty_claims_all_agree_with_reference(self):
        key = load_answer_key()
        self.assertEqual(len(key), 20)
        for cid, exp in key.items():
            ref = reference_review(cid)
            self.assertEqual(ref["decision"], exp["expected_decision"], cid)
            self.assertAlmostEqual(ref["claim_total"], exp["expected_claim_total"], 2, cid)

    def test_boundaries_and_traps(self):
        self.assertEqual(reference_review("CLM-005")["decision"], "APPROVE")   # exactly at limits
        self.assertEqual(reference_review("CLM-015")["meals_by_day"]["2026-12-15"], 74.99)
        self.assertEqual(reference_review("CLM-017")["decision"], "APPROVE")   # different dates
        self.assertEqual(len(reference_review("CLM-020")["violations"]), 2)


class EvidenceTests(unittest.TestCase):
    def test_multi_meal_days(self):
        self.assertEqual(multi_meal_days(load_claim("CLM-014")),
                         {"2026-12-15": [11.6, 52.4], "2026-12-16": [13.45, 24.9, 41.5]})
        self.assertEqual(multi_meal_days(load_claim("CLM-017")), {})

    def test_meal_day_coverage_by_expression_or_result(self):
        self.assertTrue(meal_day_covered([14.75, 48.3, 39.95], [_calc("14.75 + 48.30 + 39.95 > 75")]))
        self.assertTrue(meal_day_covered([14.75, 48.3, 39.95], [_calc("63.05 + 39.95")]))
        self.assertFalse(meal_day_covered([14.75, 48.3, 39.95], [_calc("14.75 + 48.30")]))

    def test_gaps_for_claim_002(self):
        claim = load_claim("CLM-002")
        gaps = evidence_gaps(claim, [], SUBMIT_002)
        self.assertEqual(len(gaps), 4)
        calls = [_call("check_receipts", {"claim_id": "CLM-002"}),
                 _call("lookup_policy", {"section": "decision_rules"}),
                 _calc("402.10 + 176.00 + 14.75 + 48.30 + 39.95 + 33.20"),
                 _calc("14.75 + 48.30 + 39.95")]
        self.assertEqual(evidence_gaps(claim, calls, SUBMIT_002), [])
        # a total the calculator never produced is a gap
        wrong = dict(SUBMIT_002, claim_total=700.0)
        self.assertEqual(len(evidence_gaps(claim, calls, wrong)), 1)

    def test_policy_coverage(self):
        claim = load_claim("CLM-016")
        calls = [_call("lookup_policy", {"section": "meals"}),
                 _call("lookup_policy", {"section": "lodging"}),
                 _call("lookup_policy", {"section": "airfare"}, err=True)]   # failed call
        self.assertEqual(policy_coverage(claim, calls)[1], ["airfare", "ground_transport"])
        calls.append(_call("lookup_policy", {"section": "all"}))
        self.assertEqual(policy_coverage(claim, calls)[1], [])

    def test_unsupported_numbers(self):
        claim = load_claim("CLM-002")
        calls = [_calc("14.75 + 48.30 + 39.95")]
        # 28.0 (the overage) was never computed by a tool -> unsupported
        self.assertEqual(unsupported_numbers(claim, calls, SUBMIT_002), [28.0])
        calls.append(_calc("103 - 75"))
        self.assertEqual(unsupported_numbers(claim, calls, SUBMIT_002), [])
        # dates, item references and small counts are ignored
        sub = {"reasons": ["items 3, 4 and 5 (3 receipts) on 2026-10-12"], "policy_violations": []}
        self.assertEqual(unsupported_numbers(claim, [], sub), [])


class GateTests(unittest.TestCase):
    def test_enforced_refuses_then_accepts(self):
        fake = FakeLLM([
            _turn(("submit_recommendation", SUBMIT_002)),                    # refused
            _turn(("check_receipts", {"claim_id": "CLM-002"}),
                  ("lookup_policy", {"section": "decision_rules"})),
            _turn(("calculate", {"expression": "402.10 + 176.00 + 14.75 + 48.30 + 39.95 + 33.20"}),
                  ("calculate", {"expression": "14.75 + 48.30 + 39.95"})),
            _turn(("submit_recommendation", SUBMIT_002)),                    # accepted
        ])
        r = agent.review_claim("CLM-002", verbose=False, llm=fake, variant="enforced")
        self.assertEqual(r.gate_refusals, 1)
        self.assertFalse(r.gate_overridden)
        self.assertEqual(r.recommendation["decision"], "FLAG_FOR_REVIEW")
        refusal = json.loads(fake.tool_results[0][0][1])
        self.assertIn("gaps", refusal)
        r.log_path.unlink()

    def test_gate_gives_up_after_limit(self):
        fake = FakeLLM([_turn(("submit_recommendation", SUBMIT_002))] * (agent.MAX_GATE_REFUSALS + 1))
        r = agent.review_claim("CLM-002", verbose=False, llm=fake, variant="enforced")
        self.assertEqual(r.gate_refusals, agent.MAX_GATE_REFUSALS)
        self.assertTrue(r.gate_overridden)
        self.assertIsNotNone(r.recommendation)
        r.log_path.unlink()

    def test_baseline_has_no_gate(self):
        fake = FakeLLM([_turn(("submit_recommendation", SUBMIT_002))])
        r = agent.review_claim("CLM-002", verbose=False, llm=fake, variant="baseline")
        self.assertEqual(r.gate_refusals, 0)
        self.assertIsNotNone(r.recommendation)
        row = grade(r, load_answer_key())
        self.assertFalse(row["evidence"]["total_from_calculator"])
        r.log_path.unlink()


class GarbageInputTests(unittest.TestCase):
    def test_garbage_claim_id_is_a_tool_error_not_a_crash(self):
        # Seen in a real run: the model sent a degenerate claim_id to check_receipts.
        junk = "CLM-CLM-011" + "\ufffd" * 400 + " missing?..??" + "\u2026" * 200
        fake = FakeLLM([
            _turn(("check_receipts", {"claim_id": junk})),
            _turn(("submit_recommendation", SUBMIT_002)),
        ])
        r = agent.review_claim("CLM-002", verbose=False, llm=fake)
        self.assertTrue(r.tool_calls[0]["is_error"])
        self.assertIn("Invalid claim_id", r.tool_calls[0]["output"]["error"])
        self.assertIsNotNone(r.recommendation)
        r.log_path.unlink()


class MatchingTests(unittest.TestCase):
    def test_violation_coverage_multi(self):
        ref = reference_review("CLM-020")
        both = {"policy_violations": ["Lyft ride $61.00 exceeds $60", "Uber $88.25 over the per-trip limit"]}
        one = {"policy_violations": ["Uber $88.25 over the per-trip limit"]}
        self.assertEqual(violation_coverage(both, ref), (2, 2))
        self.assertEqual(violation_coverage(one, ref), (1, 2))

    def test_amount_match_is_not_a_substring_match(self):
        f = {"kind": "limit", "merchant": None, "amount": 61.0}
        self.assertFalse(finding_mentioned(f, "total 161.00"))
        self.assertTrue(finding_mentioned(f, "ride of $61 is over"))

    def test_meal_day_finding_matched_by_date(self):
        ref = reference_review("CLM-011")
        rec = {"policy_violations": ["Lodging 215.00 > 200", "Meals on 2026-12-02 exceed $75"]}
        self.assertEqual(violation_coverage(rec, ref), (2, 2))

    def test_missing_coverage(self):
        ref = reference_review("CLM-009")
        self.assertEqual(missing_coverage({"missing_information": ["Merchant name for item 3"]}, ref), (1, 1))
        self.assertEqual(missing_coverage({"missing_information": ["A receipt is incomplete"]}, ref), (0, 1))


class RealOutputMatchingTests(unittest.TestCase):
    """Wording taken from real experiment runs (Dec 2026) that the first version of
    the matcher graded wrongly."""

    def cov(self, cid, texts):
        return violation_coverage({"policy_violations": texts}, reference_review(cid))

    def test_overage_and_category_wording(self):
        self.assertEqual(self.cov("CLM-011", ["Lodging limit exceeded by $15.0",
                                              "Meals limit exceeded by $13.1"]), (2, 2))
        self.assertEqual(self.cov("CLM-002", ["Meals daily limit exceeded by 28.0"]), (1, 1))
        self.assertEqual(self.cov("CLM-007", ["Ground transport receipt 72.4 on 2026-11-16 "
                                              "exceeds per-trip limit of 60.0 by 12.4"]), (1, 1))
        self.assertEqual(self.cov("CLM-008", ["Alcohol consumption in meal receipt (item 3) "
                                              "is non\u2011reimbursable."]), (1, 1))

    def test_real_partial_listings_stay_partial(self):
        self.assertEqual(self.cov("CLM-012", ["Airfare receipt is for a non-economy class "
                                              "(first) which is explicitly non-reimbursable."]), (1, 2))
        self.assertEqual(self.cov("CLM-019", ["Alcohol expense not reimbursable"]), (1, 2))
        # two taxi findings: the bare category word must not count for both
        self.assertEqual(self.cov("CLM-020", ["Ground transport limit exceeded"]), (0, 2))
        self.assertEqual(self.cov("CLM-016", []), (0, 1))

    def test_missing_wording(self):
        ref = reference_review("CLM-003")
        self.assertEqual(missing_coverage(
            {"missing_information": ["date for lodging receipt (item_id 2)"]}, ref), (1, 1))
        ref = reference_review("CLM-009")
        self.assertEqual(missing_coverage(
            {"missing_information": ["merchant for ground_transport on 2026-11-23"]}, ref), (1, 1))

    def test_ordinal_days_are_not_unsupported_numbers(self):
        claim = load_claim("CLM-015")
        sub = {"reasons": ["Meal totals per day: 14th $74.99, 16th $17.5"], "policy_violations": []}
        self.assertEqual(unsupported_numbers(claim, [_calc("14.25 + 22.10 + 38.64")], sub), [])

    def test_violation_in_reasons_counts_only_for_anywhere_metric(self):
        ref = reference_review("CLM-004")
        rec = {"policy_violations": [], "reasons": ["The airfare (item 1) is business class."]}
        self.assertEqual(violation_coverage(rec, ref), (0, 1))
        self.assertEqual(violation_coverage(rec, ref, ("policy_violations", "reasons")), (1, 1))

    def test_unicode_dates_are_not_unsupported_numbers(self):
        claim = load_claim("CLM-005")
        sub = {"reasons": ["Meal receipts on 2026\u201110\u201126 total 75.0"], "policy_violations": []}
        self.assertEqual(unsupported_numbers(claim, [_calc("30 + 45")], sub), [])


class StatsAndResumeTests(unittest.TestCase):
    def test_wilson_and_mcnemar(self):
        lo, hi = analyze.wilson(18, 20)
        self.assertTrue(0.68 < lo < 0.70 and 0.97 < hi < 0.98)
        self.assertEqual(analyze.mcnemar_exact(0, 0), 1.0)
        self.assertAlmostEqual(analyze.mcnemar_exact(0, 6), 0.03125)

    def test_experiment_resumes(self):
        script = lambda cid: FakeLLM([_turn(("submit_recommendation", {   # noqa: E731
            "decision": "APPROVE", "claim_total": 856.65, "reasons": [],
            "policy_violations": [], "missing_information": []}))])
        with tempfile.TemporaryDirectory() as d:
            old = experiment.RESULTS_DIR
            experiment.RESULTS_DIR = Path(d)
            try:
                experiment.run_experiment("t", ["CLM-001"], ["baseline"], 2, "fake",
                                          max_requests=1, llm_factory=script)
                rows = experiment.load_rows(Path(d) / "t.jsonl")
                self.assertEqual(len(rows), 1)              # stopped by request budget
                experiment.run_experiment("t", ["CLM-001"], ["baseline"], 2, "fake",
                                          llm_factory=script)
                rows = experiment.load_rows(Path(d) / "t.jsonl")
                self.assertEqual(sorted(r["run"] for r in rows), [1, 2])   # resumed, no repeat
                from evaluate import resolve_log
                for r in rows:
                    resolve_log(r["log"]).unlink()
                md, _ = analyze.build_markdown(rows)
                self.assertIn("Decision correct", md)
            finally:
                experiment.RESULTS_DIR = old


if __name__ == "__main__":
    unittest.main()
