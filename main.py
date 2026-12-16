"""Command-line entry point for the Expense Reimbursement Policy Checker Agent.

  python main.py list                     list available claims
  python main.py review CLM-001           review one claim
  python main.py review CLM-003 -i        let the agent ask you for missing details
  python main.py test                     run all claims and grade against the answer key
  python main.py reference CLM-002        rule-based expected result (no LLM)
  python main.py experiment --dry-run     show the API cost of the repeated-run experiment
  python main.py experiment               run it (resumable; results in results/)
  python main.py analyze                  tables + figures from results/*.jsonl
  python main.py regrade                  re-grade saved runs from their logs (no API)
  python main.py show <log>               print a saved run log as a readable trace

Add  --variant enforced  to review/test to use the evidence-gated agent.

Uses Groq by default (GROQ_API_KEY in .env) or OpenRouter with --provider openrouter
(OPENROUTER_API_KEY in .env). Add  --model <name>  to pick a model.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from llm import DEFAULT_PROVIDER, PROVIDERS, LLMError, default_model
from tools import CLAIMS_DIR


def _claim_ids() -> list[str]:
    return sorted(p.stem for p in CLAIMS_DIR.glob("*.json"))


def cmd_list(_args) -> int:
    for cid in _claim_ids():
        claim = json.loads((CLAIMS_DIR / f"{cid}.json").read_text())
        print(f"{cid}  {claim['employee']:<26} {claim['purpose']}  "
              f"({len(claim['line_items'])} items)")
    return 0


def cmd_review(args) -> int:
    from agent import review_claim
    result = review_claim(args.claim_id, model=args.model, interactive=args.interactive,
                          variant=args.variant, provider=args.provider)
    return 0 if result.recommendation else 1


def cmd_test(args) -> int:
    from agent import LOG_DIR, review_claim
    from evaluate import grade, load_answer_key, print_report, save_report
    key = load_answer_key()
    rows = []
    for cid in args.claims or list(key):
        result = review_claim(cid, model=args.model, interactive=False,
                              verbose=not args.quiet, variant=args.variant,
                              provider=args.provider)
        rows.append(grade(result, key))
        if result.stop_reason == "quota_exhausted":
            break
    print_report(rows)
    out = LOG_DIR / f"test_report_{args.provider}_{args.variant}_{datetime.now():%Y%m%d-%H%M%S}.json"
    save_report(rows, out)
    print(f"report saved: {out}")
    return 0 if all(r["passed"] for r in rows) else 1


def cmd_experiment(args) -> int:
    from experiment import run_experiment
    claims = args.claims or _claim_ids()
    model = args.model or default_model(args.provider)
    name = args.name or f"{args.provider}_{model.split('/')[-1]}_{'+'.join(args.variants)}"
    return run_experiment(name, claims, args.variants, args.runs, model,
                          max_requests=args.max_requests, dry_run=args.dry_run,
                          verbose=args.verbose, provider=args.provider)


def cmd_analyze(args) -> int:
    from pathlib import Path
    from analyze import analyze
    return analyze([Path(p) for p in args.files] or None)


def cmd_regrade(args) -> int:
    from pathlib import Path
    from experiment import RESULTS_DIR, regrade
    paths = [Path(p) for p in args.files] or sorted(
        p for p in RESULTS_DIR.glob("*.jsonl") if not p.name.startswith("smoke"))
    return regrade(paths)


def cmd_show(args) -> int:
    """Print a saved run log as a readable trace (for demos and failure analysis)."""
    import textwrap
    from pathlib import Path
    path = Path(args.log)
    if not path.is_file():
        path = Path(__file__).parent / "logs" / args.log
    for line in path.read_text().splitlines():
        e = json.loads(line)
        kind = e["event"]
        if kind == "start":
            print(f"=== {e['claim_id']}  model={e['model']}  variant={e.get('variant', 'baseline')} ===")
        elif kind == "model_response":
            if e.get("reasoning"):
                print(f"\n[turn {e['turn']}] reasoning: " + textwrap.shorten(e["reasoning"], args.width))
        elif kind == "tool_call":
            out = json.dumps(e["output"])
            print(f"[turn {e['turn']}]   -> {e['tool']}({json.dumps(e['input'])})"
                  f"\n            <- {textwrap.shorten(out, args.width)}")
        elif kind in ("gate_refusal", "gate_override", "nudge", "llm_error"):
            print(f"[turn {e.get('turn')}] {kind.upper()}: {e.get('gaps') or e.get('message') or e.get('error')}")
        elif kind == "end":
            rec = e.get("recommendation") or {}
            print(f"\n=== END ({e['stop_reason']}): {rec.get('decision')}  total={rec.get('claim_total')}"
                  f"  requests={e.get('requests')} ===")
            for r in rec.get("reasons", []):
                print(f"  - {r}")
            for v in rec.get("policy_violations", []):
                print(f"  ! {v}")
    return 0


def cmd_reference(args) -> int:
    from evaluate import reference_review
    print(json.dumps(reference_review(args.claim_id), indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="expense-agent",
                                description="Expense Reimbursement Policy Checker Agent")
    sub = p.add_subparsers(dest="command", required=True)

    def add_llm_opts(sp, variant=True):
        sp.add_argument("--provider", choices=list(PROVIDERS), default=DEFAULT_PROVIDER,
                        help=f"API provider (default: {DEFAULT_PROVIDER}; "
                             "set LLM_PROVIDER in .env to change)")
        sp.add_argument("--model", default=None,
                        help="model name (default: openai/gpt-oss-20b)")
        if variant:
            sp.add_argument("--variant", choices=["baseline", "enforced"], default="baseline",
                            help="baseline = mini-project agent; enforced = evidence gate "
                                 "on submit_recommendation")

    sub.add_parser("list", help="list sample claims").set_defaults(func=cmd_list)

    r = sub.add_parser("review", help="review one claim with the agent")
    r.add_argument("claim_id", choices=_claim_ids())
    r.add_argument("-i", "--interactive", action="store_true",
                   help="let the agent ask you (the employee) for missing details")
    add_llm_opts(r)
    r.set_defaults(func=cmd_review)

    t = sub.add_parser("test", help="run claims and grade against the answer key")
    t.add_argument("claims", nargs="*", help="claim IDs (default: all in answer key)")
    t.add_argument("-q", "--quiet", action="store_true", help="only print the report")
    add_llm_opts(t)
    t.set_defaults(func=cmd_test)

    e = sub.add_parser("experiment", help="repeated runs over claims x variants (resumable)")
    e.add_argument("claims", nargs="*", help="claim IDs (default: all claims)")
    e.add_argument("--variants", nargs="+", choices=["baseline", "enforced"],
                   default=["baseline", "enforced"])
    e.add_argument("--runs", type=int, default=1, help="runs per claim and variant")
    e.add_argument("--name", help="results file name (default: <model>_<variants>)")
    e.add_argument("--max-requests", type=int, default=None,
                   help="stop (resumably) after about this many API requests")
    e.add_argument("--dry-run", action="store_true", help="only print the cost estimate")
    e.add_argument("-v", "--verbose", action="store_true", help="print every turn")
    add_llm_opts(e, variant=False)
    e.set_defaults(func=cmd_experiment)

    a = sub.add_parser("analyze", help="summarize results/*.jsonl into tables and figures")
    a.add_argument("files", nargs="*", help="results files (default: all in results/)")
    a.set_defaults(func=cmd_analyze)

    g = sub.add_parser("regrade", help="re-grade saved runs from their logs (no API calls)")
    g.add_argument("files", nargs="*", help="results files (default: all in results/)")
    g.set_defaults(func=cmd_regrade)

    sh = sub.add_parser("show", help="print a saved run log as a readable trace")
    sh.add_argument("log", help="log file path or name in logs/")
    sh.add_argument("--width", type=int, default=300, help="max characters per line")
    sh.set_defaults(func=cmd_show)

    ref = sub.add_parser("reference", help="rule-based expected result (no LLM)")
    ref.add_argument("claim_id", choices=_claim_ids())
    ref.set_defaults(func=cmd_reference)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except LLMError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
