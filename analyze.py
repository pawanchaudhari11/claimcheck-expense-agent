"""Summarize experiment results: results/*.jsonl -> results/summary.md (+ figures).

  python3 main.py analyze                 all results files
  python3 main.py analyze results/x.jsonl one file

Each row is one graded agent run (see evaluate.grade). Groups are (model, variant).
Proportions get a 95% Wilson interval, because with 20-60 runs per group the
uncertainty is large and should be visible. Baseline vs enforced on the same model
is also compared run-by-run with an exact McNemar test (same claim, same run number).
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

RESULTS_DIR = Path(__file__).parent / "results"
FIG_DIR = RESULTS_DIR / "figures"
SHORT = {"APPROVE": "APP", "FLAG_FOR_REVIEW": "FLAG", "REJECT": "REJ",
         "NEEDS_INFO": "INFO", None: "none"}


def _pm(r: dict) -> str:
    """Group label: provider:model (old rows without a provider were Groq)."""
    return f"{r.get('provider') or 'groq'}:{r['model']}"


def _label(pm: str) -> str:
    prov, model = pm.split(":", 1)
    return f"{model.split('/')[-1]} ({prov})"


def load(paths: list[Path]) -> list[dict]:
    rows = []
    for p in paths:
        rows += [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    return rows


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def pct(k: int, n: int) -> str:
    if n == 0:
        return "n/a"
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.0f}% ({k}/{n}) [{100 * lo:.0f}-{100 * hi:.0f}]"


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from discordant pair counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def metrics(rs: list[dict]) -> dict:
    n = len(rs)
    multi = [r for r in rs if r["violations_expected"] >= 2]
    with_v = [r for r in rs if r["violations_expected"] >= 1]
    with_m = [r for r in rs if r["missing_expected"] >= 1]
    meal = [r for r in rs if r["evidence"]["multi_meal_days"] >= 1]
    by_claim = defaultdict(list)
    for r in rs:
        by_claim[r["claim_id"]].append(r["agent"])
    repeated = {c: d for c, d in by_claim.items() if len(d) >= 2}
    uncached = [(r["usage"].get("input") or 0) - (r["usage"].get("cached") or 0) for r in rs]
    return {
        "runs": n,
        "decision_correct": sum(r["checks"]["decision_matches_answer_key"] for r in rs),
        "total_correct": sum(r["checks"]["claim_total_matches_code"] for r in rs),
        "all_checks_passed": sum(r["passed"] for r in rs),
        "submitted": sum(r["checks"]["submitted_recommendation"] for r in rs),
        "runs_with_violations": len(with_v),
        "all_violations_listed": sum(r["all_violations_listed"] for r in with_v),
        "violation_recall": (sum(r["violations_listed"] for r in rs),
                             sum(r["violations_expected"] for r in rs)),
        "violation_recall_anywhere": (sum(r.get("violations_mentioned_anywhere", 0) for r in rs),
                                      sum(r["violations_expected"] for r in rs)),
        "multi_runs": len(multi),
        "multi_all_listed": sum(r["all_violations_listed"] for r in multi),
        "multi_decision_correct": sum(r["checks"]["decision_matches_answer_key"] for r in multi),
        "missing_recall": (sum(r["missing_listed"] for r in with_m),
                           sum(r["missing_expected"] for r in with_m)),
        "total_from_calculator": sum(bool(r["evidence"]["total_from_calculator"]) for r in rs),
        "meal_days": (sum(r["evidence"]["multi_meal_days_calculated"] for r in meal),
                      sum(r["evidence"]["multi_meal_days"] for r in meal)),
        "runs_with_unsupported_numbers": sum(bool(r["evidence"]["unsupported_numbers"]) for r in rs),
        "claims_repeated": len(repeated),
        "claims_consistent": sum(len(set(d)) == 1 for d in repeated.values()),
        "avg_requests": sum(r["requests"] for r in rs) / n if n else 0,
        "avg_input_tokens": sum((r["usage"].get("input") or 0) for r in rs) / n if n else 0,
        "avg_uncached_input": sum(uncached) / n if n else 0,
        "avg_output_tokens": sum((r["usage"].get("output") or 0) for r in rs) / n if n else 0,
        "total_cost": sum((r["usage"].get("cost") or 0) for r in rs),
        "avg_seconds": sum(r.get("seconds") or 0 for r in rs) / n if n else 0,
        "gate_refusals": sum(r.get("gate_refusals", 0) for r in rs),
        "runs_refused": sum(1 for r in rs if r.get("gate_refusals", 0)),
        "gate_overridden": sum(1 for r in rs if r.get("gate_overridden")),
        "stop_reasons": dict(sorted({s: sum(r["stop_reason"] == s for r in rs)
                                     for s in {r["stop_reason"] for r in rs}}.items())),
    }


def paired(rows: list[dict], model: str, field: str = "decision_matches_answer_key") -> dict | None:
    """Exact McNemar on runs paired by (claim, run) between baseline and enforced."""
    a = {(r["claim_id"], r["run"]): r["checks"][field] for r in rows
         if _pm(r) == model and r["variant"] == "baseline"}
    b = {(r["claim_id"], r["run"]): r["checks"][field] for r in rows
         if _pm(r) == model and r["variant"] == "enforced"}
    keys = sorted(set(a) & set(b))
    if not keys:
        return None
    only_base = sum(a[k] and not b[k] for k in keys)
    only_enf = sum(b[k] and not a[k] for k in keys)
    return {"pairs": len(keys), "baseline_only_correct": only_base,
            "enforced_only_correct": only_enf, "p_value": mcnemar_exact(only_base, only_enf)}


def build_markdown(rows: list[dict]) -> tuple[str, dict]:
    groups = defaultdict(list)
    for r in rows:
        groups[(_pm(r), r["variant"])].append(r)
    keys = sorted(groups, key=lambda k: (k[0], k[1] != "baseline"))
    M = {k: metrics(groups[k]) for k in keys}
    head = [f"{_label(m)} / {v}" for m, v in keys]

    L = ["# ClaimCheck experiment results", "",
         f"{len(rows)} graded runs. Percentages show (count/total) and a 95% Wilson interval.", "",
         "## Main metrics", "", "| Metric | " + " | ".join(head) + " |",
         "|---|" + "---|" * len(keys)]

    def line(label, f):
        L.append(f"| {label} | " + " | ".join(f(M[k]) for k in keys) + " |")

    line("Runs", lambda m: str(m["runs"]))
    line("Submitted a recommendation", lambda m: pct(m["submitted"], m["runs"]))
    line("**Decision correct**", lambda m: pct(m["decision_correct"], m["runs"]))
    line("Claim total correct (±$0.01)", lambda m: pct(m["total_correct"], m["runs"]))
    line("All original checks passed", lambda m: pct(m["all_checks_passed"], m["runs"]))
    line("All violations listed (runs with ≥1)", lambda m: pct(m["all_violations_listed"], m["runs_with_violations"]))
    line("Violation recall (findings)", lambda m: pct(*m["violation_recall"]))
    line("Violation recall, violations OR reasons field", lambda m: pct(*m["violation_recall_anywhere"]))
    line("Multi-violation: decision correct", lambda m: pct(m["multi_decision_correct"], m["multi_runs"]))
    line("Multi-violation: all listed", lambda m: pct(m["multi_all_listed"], m["multi_runs"]))
    line("Missing fields named (field + item)", lambda m: pct(*m["missing_recall"]))
    line("Total taken from a calculate result", lambda m: pct(m["total_from_calculator"], m["runs"]))
    line("Multi-receipt meal days calculated", lambda m: pct(*m["meal_days"]))
    line("Runs with unsupported numbers in reasons", lambda m: pct(m["runs_with_unsupported_numbers"], m["runs"]))
    line("Claims with identical decision in every run", lambda m: pct(m["claims_consistent"], m["claims_repeated"]))
    line("Avg API requests per run", lambda m: f"{m['avg_requests']:.1f}")
    line("Avg input tokens per run (uncached)", lambda m: f"{m['avg_input_tokens']:,.0f} ({m['avg_uncached_input']:,.0f})")
    line("Avg output tokens per run", lambda m: f"{m['avg_output_tokens']:,.0f}")
    line("API cost (USD, total)", lambda m: f"${m['total_cost']:.4f}" if m["total_cost"] else "-")
    line("Avg seconds per run (incl. rate-limit waits)", lambda m: f"{m['avg_seconds']:.0f}")
    line("Gate refusals (runs refused / overridden)", lambda m: f"{m['gate_refusals']} ({m['runs_refused']} / {m['gate_overridden']})")
    line("Stop reasons", lambda m: ", ".join(f"{k}: {v}" for k, v in m["stop_reasons"].items()))

    tests = {}
    L += ["", "## Baseline vs enforced (paired by claim and run)", ""]
    for model in sorted({k[0] for k in keys}):
        for fld, label in (("decision_matches_answer_key", "decision correct"),
                           ("claim_total_matches_code", "total correct")):
            t = paired(rows, model, fld)
            if t:
                tests[f"{model}:{fld}"] = t
                L.append(f"- {_label(model)}, {label}: {t['pairs']} pairs; only baseline correct "
                         f"{t['baseline_only_correct']}, only enforced correct {t['enforced_only_correct']}; "
                         f"exact McNemar p = {t['p_value']:.3f}")

    # Decision accuracy by policy coverage (did the model read the policy section of
    # every category on the claim?)
    L += ["", "## Decision accuracy by policy coverage", "",
          "Did the model read the policy section for every expense category on the claim "
          "(or the whole policy)?", "",
          "| Group | Read every category | Skipped ≥1 category |", "|---|---|---|"]
    for k in keys:
        rs = groups[k]
        full = [r for r in rs if not r["evidence"].get("policy_categories_unread")]
        part = [r for r in rs if r["evidence"].get("policy_categories_unread")]
        ok = lambda xs: sum(r["checks"]["decision_matches_answer_key"] for r in xs)  # noqa: E731
        L.append(f"| {_label(k[0])} / {k[1]} | {ok(full)}/{len(full)} correct | "
                 f"{ok(part)}/{len(part)} correct |")
    wrong = [r for r in rows if not r["checks"]["decision_matches_answer_key"]]
    if wrong:
        skipped = sum(bool(r["evidence"].get("policy_categories_unread")) for r in wrong)
        L.append(f"\nOf {len(wrong)} wrong decisions, {skipped} came from runs that skipped "
                 "at least one category's policy section.")

    # Per-tag accuracy
    tags = sorted({t for r in rows for t in r.get("tags", [])})
    L += ["", "## Decision accuracy by claim type", "", "| Tag | " + " | ".join(head) + " |",
          "|---|" + "---|" * len(keys)]
    for t in tags:
        cells = []
        for k in keys:
            rs = [r for r in groups[k] if t in r.get("tags", [])]
            ok = sum(r["checks"]["decision_matches_answer_key"] for r in rs)
            cells.append(f"{ok}/{len(rs)}" if rs else "-")
        L.append(f"| {t} | " + " | ".join(cells) + " |")

    # Per-claim decisions across runs
    claims = sorted({r["claim_id"] for r in rows})
    L += ["", "## Decisions per claim (one entry per run; ✗ = wrong decision, $ = wrong total)", "",
          "| Claim | Expected | " + " | ".join(head) + " |", "|---|---|" + "---|" * len(keys)]
    for c in claims:
        exp = next(r["expected"] for r in rows if r["claim_id"] == c)
        cells = []
        for k in keys:
            rs = sorted((r for r in groups[k] if r["claim_id"] == c), key=lambda r: r["run"])
            cells.append(" ".join(
                SHORT.get(r["agent"], r["agent"])
                + ("" if r["checks"]["decision_matches_answer_key"] else "✗")
                + ("" if r["checks"]["claim_total_matches_code"] else "$") for r in rs) or "-")
        L.append(f"| {c} | {SHORT[exp]} | " + " | ".join(cells) + " |")

    # Failure list
    L += ["", "## Every failed check", ""]
    fails = [r for r in rows if not r["passed"] or not r["all_violations_listed"]
             or r["evidence"]["unsupported_numbers"]]
    if not fails:
        L.append("None.")
    for r in sorted(fails, key=lambda r: (_pm(r), r["variant"], r["claim_id"], r["run"])):
        bad = [n for n, ok in r["checks"].items() if not ok]
        extra = []
        if not r["all_violations_listed"]:
            extra.append(f"violations listed {r['violations_listed']}/{r['violations_expected']}")
        if r["evidence"]["unsupported_numbers"]:
            extra.append(f"unsupported numbers {r['evidence']['unsupported_numbers']}")
        L.append(f"- {r['claim_id']} run {r['run']} ({_label(_pm(r))}/{r['variant']}): "
                 f"agent={r['agent']} expected={r['expected']}, total {r['agent_total']} vs "
                 f"{r['reference_total']}; failed: {', '.join(bad) or '-'}"
                 f"{'; ' + '; '.join(extra) if extra else ''}; stop={r['stop_reason']}; "
                 f"log `{Path(r['log']).name}`")
    return "\n".join(L) + "\n", {"groups": {f"{m}|{v}": M[(m, v)] for m, v in keys}, "tests": tests}


def figures(rows: list[dict]) -> list[Path]:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: skipping figures (tables are still written).")
        return []
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    for r in rows:
        groups[(_pm(r), r["variant"])].append(r)
    keys = sorted(groups, key=lambda k: (k[0], k[1] != "baseline"))
    labels = [f"{_label(m)}\n{v}" for m, v in keys]
    names = ["Decision\ncorrect", "Total\ncorrect", "All violations\nlisted",
             "Total from\ncalculator", "Meal days\ncalculated", "No unsupported\nnumbers"]

    def vals(rs):
        m = metrics(rs)
        md = m["meal_days"]
        return [(m["decision_correct"], m["runs"]), (m["total_correct"], m["runs"]),
                (m["all_violations_listed"], m["runs_with_violations"]),
                (m["total_from_calculator"], m["runs"]), md,
                (m["runs"] - m["runs_with_unsupported_numbers"], m["runs"])]

    colors = ["#2a6fbb", "#e07b39", "#5aa469", "#8e6bbf"]
    fig, ax = plt.subplots(figsize=(9, 3.6), dpi=200)
    w = 0.8 / len(keys)
    for i, k in enumerate(keys):
        v = vals(groups[k])
        ys = [100 * a / b if b else 0 for a, b in v]
        # max(0, ...): at 0% or 100% rounding can make an interval end cross the point
        err = [[max(0.0, 100 * (a / b - wilson(a, b)[0])) if b else 0 for a, b in v],
               [max(0.0, 100 * (wilson(a, b)[1] - a / b)) if b else 0 for a, b in v]]
        xs = [j + (i - (len(keys) - 1) / 2) * w for j in range(len(names))]
        ax.bar(xs, ys, w, label=labels[i].replace("\n", " / "), color=colors[i % 4],
               yerr=err, capsize=2, error_kw={"lw": 0.7})
    ax.set_xticks(range(len(names)), names, fontsize=7.5)
    ax.set_ylabel("% of runs", fontsize=8)
    ax.set_ylim(0, 105)
    ax.tick_params(axis="y", labelsize=7)
    ax.legend(fontsize=7, frameon=False, ncol=len(keys), loc="lower center",
              bbox_to_anchor=(0.5, 1.0))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    p1 = FIG_DIR / "metrics.png"
    fig.savefig(p1)
    plt.close(fig)

    # Per-claim correctness grid
    claims = sorted({r["claim_id"] for r in rows})
    fig, ax = plt.subplots(figsize=(9, 0.5 + 0.32 * len(keys)), dpi=200)
    grid = []
    for k in keys:
        row = []
        for c in claims:
            rs = [r for r in groups[k] if r["claim_id"] == c]
            row.append(sum(r["checks"]["decision_matches_answer_key"] for r in rs) / len(rs) if rs else float("nan"))
        grid.append(row)
    im = ax.imshow(grid, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(claims)), [c.replace("CLM-0", "") for c in claims], fontsize=7)
    ax.set_yticks(range(len(keys)), [l.replace("\n", " / ") for l in labels], fontsize=7)
    ax.set_xlabel("claim (CLM-0xx)", fontsize=7)
    cb = fig.colorbar(im, ax=ax, fraction=0.02, pad=0.01)
    cb.ax.tick_params(labelsize=6)
    cb.set_label("share of runs correct", fontsize=6)
    fig.tight_layout()
    p2 = FIG_DIR / "per_claim.png"
    fig.savefig(p2)
    plt.close(fig)
    # Coverage vs correctness
    fig, ax = plt.subplots(figsize=(6, 2.6), dpi=200)
    names3, ok3, bad3 = [], [], []
    for k in keys:
        for full in (True, False):
            rs = [r for r in groups[k] if bool(r["evidence"].get("policy_categories_unread")) != full]
            if not rs:
                continue
            names3.append(f"{_label(k[0]).split(' (')[0]} {k[1]}\n{'read all' if full else 'skipped some'}")
            ok3.append(sum(r["checks"]["decision_matches_answer_key"] for r in rs))
            bad3.append(len(rs) - ok3[-1])
    ys = range(len(names3))
    ax.barh(ys, ok3, color="#5aa469", label="correct decision")
    ax.barh(ys, bad3, left=ok3, color="#c0392b", label="wrong decision")
    for y, (o, b) in enumerate(zip(ok3, bad3)):
        if b:
            ax.text(o + b + 0.5, y, f"{b} wrong", va="center", fontsize=6)
    ax.set_yticks(list(ys), names3, fontsize=5.5)
    ax.invert_yaxis()
    ax.set_xlabel("runs", fontsize=7)
    ax.tick_params(axis="x", labelsize=6)
    ax.legend(fontsize=6, frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    ax.set_xlim(0, max(o + b for o, b in zip(ok3, bad3)) * 1.15)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    p3 = FIG_DIR / "coverage.png"
    fig.savefig(p3)
    plt.close(fig)
    return [p1, p2, p3]


def analyze(paths: list[Path] | None = None) -> int:
    # Default: every results file except smoke tests (kept in results/smoke/).
    paths = paths or sorted(p for p in RESULTS_DIR.glob("*.jsonl") if not p.name.startswith("smoke"))
    if not paths:
        print("No results yet. Run: python3 main.py experiment --dry-run")
        return 1
    rows = load(paths)
    md, summary = build_markdown(rows)
    (RESULTS_DIR / "summary.md").write_text(md)
    (RESULTS_DIR / "summary.json").write_text(json.dumps(summary, indent=2))
    figs = figures(rows)
    print(md)
    print(f"written: {RESULTS_DIR / 'summary.md'}, {RESULTS_DIR / 'summary.json'}"
          + "".join(f", {f}" for f in figs))
    return 0
