"""Evidence checks: is the agent's recommendation backed by tool results?

These functions read only the claim file and the agent's logged tool calls. They do
NOT use the answer key or the rule-based reference, so the "enforced" agent variant
can use them as a gate without being told the correct answer.

Used in two places:
  * agent.py   (enforced variant) refuses submit_recommendation while gaps remain
  * evaluate.py  measures the same things for every run, for both variants

A separate check, unsupported_numbers(), looks for amounts in the agent's written
reasons that do not appear in any input or tool output (a sign the model did
arithmetic "in its head"). The gate does not use it, so it is an untargeted
outcome in the baseline-vs-enforced comparison.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict

from tools import load_policy

TOL = 0.01


_DASHES = str.maketrans({c: "-" for c in "\u2010\u2011\u2012\u2013\u2014\u2212"})


def normalize(text: str) -> str:
    """Models sometimes write dates with Unicode hyphens (2026\u201112\u201116);
    map them to '-' so dates are recognised and stripped."""
    return text.translate(_DASHES).replace("\u00a0", " ")


def _num_tokens(text: str) -> list[float]:
    """All numbers in a string, as floats ($ and thousands separators removed)."""
    return [float(m.replace(",", "")) for m in re.findall(r"\d[\d,]*\.?\d*", text)
            if m.replace(",", "").replace(".", "").isdigit()]


def calculate_results(tool_calls: list[dict]) -> list[float]:
    """Numeric results of every successful calculate call."""
    out = []
    for c in tool_calls:
        if c["tool"] == "calculate" and not c["is_error"]:
            r = c["output"].get("result")
            if isinstance(r, (int, float)) and not isinstance(r, bool):
                out.append(float(r))
    return out


def multi_meal_days(claim: dict) -> dict[str, list[float]]:
    """Dates with two or more dated, priced meal receipts -> their amounts."""
    days: dict[str, list[float]] = defaultdict(list)
    for li in claim["line_items"]:
        r = li.get("receipt") or {}
        if r.get("category") == "meals" and r.get("date") and isinstance(r.get("amount"), (int, float)):
            days[r["date"]].append(float(r["amount"]))
    return {d: a for d, a in sorted(days.items()) if len(a) >= 2}


def meal_day_covered(amounts: list[float], tool_calls: list[dict]) -> bool:
    """True if some successful calculate call adds up this day's meal receipts:
    either its expression contains every amount, or its result equals the day sum."""
    day_sum = round(sum(amounts), 2)
    for c in tool_calls:
        if c["tool"] != "calculate" or c["is_error"]:
            continue
        nums = _num_tokens(c["input"].get("expression", ""))
        remaining = list(nums)
        ok = True
        for a in amounts:
            hit = next((n for n in remaining if abs(n - a) < TOL), None)
            if hit is None:
                ok = False
                break
            remaining.remove(hit)
        r = c["output"].get("result")
        if ok or (isinstance(r, (int, float)) and not isinstance(r, bool)
                  and abs(float(r) - day_sum) < TOL):
            return True
    return False


def evidence_gaps(claim: dict, tool_calls: list[dict], submission: dict) -> list[str]:
    """Process requirements the enforced variant checks before accepting a submission.
    Returns human-readable gaps (empty list = evidence is complete)."""
    gaps = []
    ok = [c for c in tool_calls if not c["is_error"]]
    if not any(c["tool"] == "check_receipts" for c in ok):
        gaps.append("check_receipts has not been called for this claim.")
    if not any(c["tool"] == "lookup_policy" and c["input"].get("section") in ("decision_rules", "all")
               for c in ok):
        gaps.append("The policy's decision_rules have not been read with lookup_policy.")
    total = submission.get("claim_total")
    if not isinstance(total, (int, float)) or not any(
            abs(float(total) - r) < TOL for r in calculate_results(tool_calls)):
        gaps.append(f"claim_total {total} is not the result of any calculate call in this "
                    "review. Add up every line-item amount with calculate and submit that result.")
    for day, amounts in multi_meal_days(claim).items():
        if not meal_day_covered(amounts, tool_calls):
            gaps.append(f"No calculate call adds up the {len(amounts)} meal receipts dated {day}. "
                        "The meal limit applies to the sum per calendar date.")
    return gaps


# --------------------------------------------------------------------------- #
# Unsupported numbers in the agent's written explanation
# --------------------------------------------------------------------------- #
_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_ITEM_REF = re.compile(r"\b(?:items?(?:_id)?|#|rule|order|line)\s*#?\s*\d+(?:\s*(?:,|and|&|-)\s*#?\d+)*",
                       re.IGNORECASE)


def _collect_numbers(obj, acc: set) -> None:
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        acc.add(round(float(obj), 2))
    elif isinstance(obj, str):
        for n in _num_tokens(_DATE.sub(" ", normalize(obj))):
            acc.add(round(n, 2))
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_numbers(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            _collect_numbers(v, acc)


def evidence_numbers(claim: dict, tool_calls: list[dict]) -> set[float]:
    """Every number that appears in the claim, the policy or any tool output."""
    acc: set[float] = set()
    _collect_numbers(claim, acc)
    _collect_numbers(load_policy(), acc)
    for c in tool_calls:
        if c["tool"] != "submit_recommendation":
            _collect_numbers(c["output"], acc)
    return acc


def unsupported_numbers(claim: dict, tool_calls: list[dict], submission: dict | None) -> list[float]:
    """Amounts in reasons / policy_violations that appear in no input or tool output.

    Dates, item references ("item 3", "items 3, 4 and 5") and whole numbers up to 12
    (counts such as "3 receipts" or "2 nights") are ignored.
    """
    if not submission:
        return []
    seen = evidence_numbers(claim, tool_calls)
    text = normalize(" ".join(str(s) for k in ("reasons", "policy_violations")
                              for s in submission.get(k, [])))
    text = _ITEM_REF.sub(" ", _DATE.sub(" ", text))
    text = re.sub(r"\b\d{1,2}(?:st|nd|rd|th)\b", " ", text)        # "14th", "2nd"
    bad = []
    for m in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        n = float(m.replace(",", ""))
        if "." not in m and n <= 12:
            continue
        if not any(abs(n - s) < TOL for s in seen):
            bad.append(n)
    return sorted(set(bad))


def policy_coverage(claim: dict, tool_calls: list[dict]) -> tuple[list[str], list[str]]:
    """(categories on the claim, those whose policy section was never read).
    Reading section 'all' covers every category."""
    cats = sorted({(li.get("receipt") or {}).get("category") for li in claim["line_items"]} - {None})
    read = {c["input"].get("section") for c in tool_calls
            if c["tool"] == "lookup_policy" and not c["is_error"]}
    if "all" in read:
        return cats, []
    return cats, [c for c in cats if c not in read]


def summarize(claim: dict, tool_calls: list[dict], submission: dict | None) -> dict:
    """Evidence metrics for one run (used by evaluate.grade)."""
    sub = submission or {}
    total = sub.get("claim_total")
    days = multi_meal_days(claim)
    covered = [d for d, a in days.items() if meal_day_covered(a, tool_calls)]
    _, unread = policy_coverage(claim, tool_calls)
    return {
        "policy_categories_unread": unread,
        "calculate_calls": sum(1 for c in tool_calls if c["tool"] == "calculate"),
        "total_from_calculator": isinstance(total, (int, float)) and any(
            abs(float(total) - r) < TOL for r in calculate_results(tool_calls)),
        "multi_meal_days": len(days),
        "multi_meal_days_calculated": len(covered),
        "unsupported_numbers": unsupported_numbers(claim, tool_calls, submission),
    }


if __name__ == "__main__":   # quick manual check
    from tools import load_claim
    print(json.dumps(multi_meal_days(load_claim("CLM-014"))))
