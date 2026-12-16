"""Check the agent's work against evidence, not against what the model claims.

For each claim we compare the agent's recommendation with:
  1. the hand-written answer key (data/answer_key.json), and
  2. a deterministic rule-based reference checker (below) that computes the
     correct decision, total and every violation straight from policy.json and
     the claim file, without the language model.
We also check the log: the required tools were really called, the claim_total
came from a calculate result, per-day meal sums were calculated, and the
written reasons contain no amounts that appear nowhere in the evidence.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from evidence import normalize, summarize
from tools import DATA_DIR, load_claim, load_policy

ANSWER_KEY_PATH = DATA_DIR / "answer_key.json"
PROJECT_DIR = DATA_DIR.parent


def rel_log(path) -> str:
    """Store log paths relative to the project, so results work on any machine."""
    p = Path(path).resolve()
    try:
        return str(p.relative_to(PROJECT_DIR))
    except ValueError:
        return str(p)


def resolve_log(s: str) -> Path:
    p = Path(s)
    return p if p.is_absolute() else PROJECT_DIR / p


def load_answer_key() -> dict:
    with ANSWER_KEY_PATH.open() as f:
        return json.load(f)


def reference_review(claim_id: str) -> dict:
    """Rule-based ground truth, independent of the language model.

    `findings` lists every problem with enough detail (item, merchant, amount,
    date) to check whether the agent mentioned it.
    """
    policy, claim = load_policy(), load_claim(claim_id)
    cats = policy["categories"]
    required = policy["receipts"]["required_fields"]
    items = [(li["item_id"], li.get("receipt") or {}) for li in claim["line_items"]]

    # Claim total = sum of the amounts that are present (a missing amount counts as 0).
    total = round(sum(r.get("amount") or 0 for _, r in items), 2)
    findings: list[dict] = []

    def add(kind, text, item=None, r=None, **kw):
        findings.append({"kind": kind, "text": text, "item_id": item,
                         "merchant": (r or {}).get("merchant"),
                         "amount": (r or {}).get("amount"),
                         "category": (r or {}).get("category"), **kw})

    for iid, r in items:
        for f in required:
            if r.get(f) in (None, ""):
                add("missing", f"item {iid}: {f}", iid, r, field=f)

    meals_by_day: dict[str, float] = defaultdict(float)
    for iid, r in items:
        cat, amt = r.get("category"), r.get("amount") or 0
        if cat == "meals":
            if r.get("alcohol") and not cats["meals"]["alcohol_reimbursable"]:
                add("prohibited", f"item {iid}: alcohol", iid, r, rule="alcohol")
            if r.get("date"):
                meals_by_day[r["date"]] += amt
        elif cat == "lodging" and amt > cats["lodging"]["nightly_limit"]:
            add("limit", f"item {iid}: lodging {amt} > {cats['lodging']['nightly_limit']}", iid, r,
                limit=cats["lodging"]["nightly_limit"])
        elif cat == "ground_transport" and amt > cats["ground_transport"]["per_trip_limit"]:
            add("limit", f"item {iid}: ground {amt} > {cats['ground_transport']['per_trip_limit']}", iid, r,
                limit=cats["ground_transport"]["per_trip_limit"])
        elif cat == "airfare":
            if r.get("class", "economy") != cats["airfare"]["allowed_class"]:
                add("prohibited", f"item {iid}: {r.get('class')} class airfare", iid, r,
                    rule="class", travel_class=r.get("class"))
            elif amt > cats["airfare"]["per_trip_limit"]:
                add("limit", f"item {iid}: airfare {amt} > {cats['airfare']['per_trip_limit']}", iid, r,
                    limit=cats["airfare"]["per_trip_limit"])
    for day, amt in sorted(meals_by_day.items()):
        amt = round(amt, 2)
        if amt > cats["meals"]["daily_limit"]:
            add("limit", f"meals on {day}: {amt} > {cats['meals']['daily_limit']}",
                date=day, day_total=amt, category="meals", limit=cats["meals"]["daily_limit"])

    missing = [f["text"] for f in findings if f["kind"] == "missing"]
    prohibited = [f["text"] for f in findings if f["kind"] == "prohibited"]
    violations = [f["text"] for f in findings if f["kind"] == "limit"]
    if missing:
        decision = "NEEDS_INFO"
    elif prohibited:
        decision = "REJECT"
    elif violations:
        decision = "FLAG_FOR_REVIEW"
    else:
        decision = "APPROVE"
    return {"claim_id": claim_id, "decision": decision, "claim_total": total, "missing": missing,
            "prohibited": prohibited, "violations": violations, "findings": findings,
            "meals_by_day": {d: round(a, 2) for d, a in meals_by_day.items()}}


# --------------------------------------------------------------------------- #
# Did the agent mention each problem the reference found?
# --------------------------------------------------------------------------- #
def _amount_forms(x: float) -> set[str]:
    forms = {f"{x:.2f}", f"{x:,.2f}"}
    if round(x, 1) == round(x, 2):
        forms.add(f"{x:.1f}")
    if float(x).is_integer():
        forms.add(f"{int(x)}")
    return forms


def _mentions_amount(text: str, x: float) -> bool:
    return any(re.search(rf"(?<![\d.]){re.escape(f)}(?![\d]|\.\d)", text) for f in _amount_forms(x))


def _mentions_item(text: str, item_id) -> bool:
    return item_id is not None and bool(
        re.search(rf"\b(?:item(?:[_ ]?id)?|#)\s*#?\s*{re.escape(str(item_id))}\b", text, re.I))


_CATEGORY_WORDS = {
    "meals": r"meal|food|dining",
    "lodging": r"lodging|hotel|nightly|room",
    "ground_transport": r"ground|taxi|cab|ride|uber|lyft|transport",
    "airfare": r"airfare|flight|air ?fare|plane",
}


def finding_mentioned(f: dict, text: str, unique_in_category: bool = True) -> bool:
    """Does the agent's text identify this reference finding?

    Accepted identifiers: the merchant, the item number, the receipt amount, the
    amount over the limit, the date and day total (daily meal limit), the rule word
    for prohibited items (alcohol / travel class), or - only when the claim has no
    other finding of the same category - the category word (e.g. "lodging limit
    exceeded by ...").
    """
    text = normalize(text)
    low = text.lower()
    if f.get("date"):                                   # daily meal total
        if f["date"] in text or _mentions_amount(text, f["day_total"]):
            return True
        if f.get("limit") is not None and _mentions_amount(text, round(f["day_total"] - f["limit"], 2)):
            return True
        return unique_in_category and bool(re.search(_CATEGORY_WORDS["meals"], low))
    if f.get("merchant") and f["merchant"].lower() in low:
        return True
    if _mentions_item(text, f.get("item_id")):
        return True
    amt = f.get("amount")
    if isinstance(amt, (int, float)) and _mentions_amount(text, amt):
        return True
    if f.get("limit") is not None and isinstance(amt, (int, float)) \
            and _mentions_amount(text, round(amt - f["limit"], 2)):
        return True
    if f.get("rule") == "alcohol" and "alcohol" in low:
        return True
    if f.get("rule") == "class" and re.search(rf"{f.get('travel_class') or 'class'}|economy|class", low):
        return True
    cat = f.get("category")
    return (f["kind"] == "limit" and unique_in_category and cat in _CATEGORY_WORDS
            and bool(re.search(_CATEGORY_WORDS[cat], low)))


def violation_coverage(rec: dict, ref: dict,
                       fields: tuple[str, ...] = ("policy_violations",)) -> tuple[int, int]:
    """(listed, total) over the reference's REJECT and FLAG findings, searched in the
    agent's policy_violations (default) or in the given fields."""
    targets = [f for f in ref["findings"] if f["kind"] in ("prohibited", "limit")]
    text = " | ".join(s for k in fields for s in (rec.get(k) or []))
    hits = 0
    for f in targets:
        same_cat = sum(1 for g in targets if g.get("category") == f.get("category")
                       and g["kind"] == "limit" and f["kind"] == "limit")
        hits += finding_mentioned(f, text, unique_in_category=same_cat <= 1)
    return hits, len(targets)


def missing_coverage(rec: dict, ref: dict) -> tuple[int, int]:
    """(listed, total) over missing receipt fields, searched in missing_information:
    the field name must appear, and the item must be identifiable (item number,
    merchant, amount, or date)."""
    targets = [f for f in ref["findings"] if f["kind"] == "missing"]
    text = normalize(" | ".join(rec.get("missing_information") or []))
    low = text.lower()
    claim = load_claim(ref["claim_id"]) if "claim_id" in ref else None

    def hit(f):
        date = None
        if claim:
            r = next((li["receipt"] for li in claim["line_items"] if li["item_id"] == f["item_id"]), {})
            date = r.get("date")
        item_named = (_mentions_item(text, f["item_id"])
                      or (f.get("merchant") and f["merchant"].lower() in low)
                      or (isinstance(f.get("amount"), (int, float)) and _mentions_amount(text, f["amount"]))
                      or (date is not None and date in text))
        return f["field"] in low and bool(item_named)
    return sum(hit(f) for f in targets), len(targets)


def grade(result, answer_key: dict) -> dict:
    """Grade one ReviewResult. Returns named pass/fail checks plus extra metrics."""
    expected = answer_key[result.claim_id]
    ref = reference_review(result.claim_id)
    rec = result.recommendation or {}
    called = {c["tool"] for c in result.tool_calls}

    checks = {
        "submitted_recommendation": result.recommendation is not None,
        "answer_key_matches_reference": expected["expected_decision"] == ref["decision"]
                                        and abs(expected["expected_claim_total"] - ref["claim_total"]) < 0.01,
        "decision_matches_answer_key": rec.get("decision") == expected["expected_decision"],
        "claim_total_matches_code": rec.get("claim_total") is not None
                                    and abs(rec["claim_total"] - ref["claim_total"]) < 0.01,
        "required_tools_called": all(t in called for t in expected["required_tools"]),
    }
    if expected["expected_decision"] == "NEEDS_INFO":
        checks["listed_missing_info"] = bool(rec.get("missing_information"))
    if expected["expected_decision"] in ("FLAG_FOR_REVIEW", "REJECT"):
        checks["listed_violation"] = bool(rec.get("policy_violations"))

    v_hit, v_all = violation_coverage(rec, ref)
    v_any, _ = violation_coverage(rec, ref, ("policy_violations", "reasons"))
    m_hit, m_all = missing_coverage(rec, ref)
    claim = load_claim(result.claim_id)
    ev = summarize(claim, result.tool_calls, result.recommendation)

    return {"claim_id": result.claim_id,
            "description": expected["description"],
            "tags": expected.get("tags", []),
            "variant": getattr(result, "variant", "baseline"),
            "model": getattr(result, "model", ""),
            "provider": getattr(result, "provider", "") or "groq",
            "expected": expected["expected_decision"],
            "reference": ref["decision"],
            "agent": rec.get("decision"),
            "agent_total": rec.get("claim_total"),
            "reference_total": ref["claim_total"],
            "tools_called_in_order": [c["tool"] for c in result.tool_calls],
            "checks": checks,
            "passed": all(checks.values()),
            "violations_listed": v_hit, "violations_expected": v_all,
            "all_violations_listed": v_hit == v_all,
            "violations_mentioned_anywhere": v_any,
            "missing_listed": m_hit, "missing_expected": m_all,
            "evidence": ev,
            "stop_reason": result.stop_reason,
            "turns": result.turns,
            "requests": getattr(result, "requests", 0),
            "usage": getattr(result, "usage", {}),
            "gate_refusals": getattr(result, "gate_refusals", 0),
            "gate_overridden": getattr(result, "gate_overridden", False),
            "seconds": getattr(result, "seconds", 0.0),
            "agent_violations_text": rec.get("policy_violations"),
            "log": rel_log(result.log_path)}


def print_report(rows: list[dict]) -> None:
    print("\n" + "=" * 78)
    print("TEST REPORT (agent vs. answer key vs. rule-based reference)")
    print("=" * 78)
    for r in rows:
        print(f"\n{r['claim_id']} [{r['variant']}]  {'PASS' if r['passed'] else 'FAIL'}"
              f"  - {r['description']}")
        print(f"  expected={r['expected']}  reference={r['reference']}  agent={r['agent']}")
        print(f"  total: agent={r['agent_total']}  computed-by-code={r['reference_total']}")
        print(f"  tools called: {' -> '.join(r['tools_called_in_order'])}")
        for name, ok in r["checks"].items():
            print(f"    [{'x' if ok else ' '}] {name}")
        ev = r["evidence"]
        print(f"  violations listed {r['violations_listed']}/{r['violations_expected']}"
              f"  | total from calculator: {ev['total_from_calculator']}"
              f"  | meal days calculated {ev['multi_meal_days_calculated']}/{ev['multi_meal_days']}"
              f"  | unsupported numbers: {ev['unsupported_numbers'] or 'none'}")
        if r["gate_refusals"]:
            print(f"  evidence gate refusals: {r['gate_refusals']}"
                  f"{' (overridden)' if r['gate_overridden'] else ''}")
        print(f"  log: {r['log']}")
    n = sum(r["passed"] for r in rows)
    print(f"\n{n}/{len(rows)} claims passed.")


def save_report(rows: list[dict], path: Path) -> None:
    path.write_text(json.dumps(rows, indent=2))
