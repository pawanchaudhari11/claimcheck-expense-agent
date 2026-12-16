"""Repeated-run experiment: claims x variants x runs on one model.

Every finished run is appended to results/<name>.jsonl right away, so an
interrupted experiment (Ctrl-C, a daily quota, a network error) can be resumed by
running the same command again: runs already in the file are skipped.

Use --dry-run first to see how many API requests and tokens the plan needs.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from tools import load_claim

RESULTS_DIR = Path(__file__).parent / "results"

# Calibration from the mini-project logs (Nov 2026, gpt-oss-20b, 4 claims):
# about 7.5 requests per run and ~1,735 input tokens per request for a 5.5-item claim.
EST_REQUESTS = {"baseline": 7.5, "enforced": 9.0}
EST_OUTPUT_PER_REQUEST = 120
OPENROUTER_PRICE = (0.03, 0.13)   # USD per million tokens (in, out) for gpt-oss-20b on OpenRouter, Dec 2026


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", name)


def results_path(name: str) -> Path:
    return RESULTS_DIR / f"{_safe(name)}.jsonl"


def load_rows(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def plan(claims: list[str], variants: list[str], runs: int) -> list[tuple[int, str, str]]:
    """Run order: run 1 of every claim and variant first, then run 2, ... so a
    partial experiment is still balanced across claims and variants."""
    return [(r, c, v) for r in range(1, runs + 1) for c in claims for v in variants]


def estimate(todo: list[tuple[int, str, str]], done_rows: list[dict] | None = None) -> dict:
    """Rough request/token estimate. Uses measured averages from earlier rows of the
    same results file when there are any, otherwise the mini-project calibration."""
    measured: dict[str, tuple[float, float]] = {}
    for v in {t[2] for t in todo}:
        rows = [r for r in (done_rows or []) if r["variant"] == v and r.get("requests")]
        if rows:
            measured[v] = (sum(r["requests"] for r in rows) / len(rows),
                           sum((r["usage"].get("input") or 0) for r in rows) / len(rows))
    req = tok_in = 0.0
    for _, cid, v in todo:
        items = len(load_claim(cid)["line_items"])
        if v in measured:
            r, ti = measured[v]
        else:
            r = EST_REQUESTS[v]
            ti = r * (1350 + 70 * items)
        req += r
        tok_in += ti
    tok_out = req * EST_OUTPUT_PER_REQUEST
    return {"runs": len(todo), "requests": round(req), "input_tokens": round(tok_in),
            "output_tokens": round(tok_out), "total_tokens": round(tok_in + tok_out),
            "source": "measured" if measured else "mini-project calibration"}


def print_estimate(est: dict, model: str, provider: str = "groq") -> None:
    print(f"\nPlan on {model}: {est['runs']} agent runs")
    print(f"  ~{est['requests']} API requests, ~{est['total_tokens']:,} tokens "
          f"(~{est['input_tokens']:,} in + ~{est['output_tokens']:,} out; "
          f"estimate from {est['source']})")
    if provider == "openrouter":
        cost = (est["input_tokens"] * OPENROUTER_PRICE[0] + est["output_tokens"] * OPENROUTER_PRICE[1]) / 1e6
        print(f"  OpenRouter bills per token: roughly ${cost:.2f} at ~${OPENROUTER_PRICE[0]}/M in, "
              f"${OPENROUTER_PRICE[1]}/M out\n  (assumed gpt-oss-20b price; the real cost of each "
              "request is logged and printed as it runs).")
        return
    print("  Groq counts requests per day (RPD) and tokens per minute/day (TPM/TPD) per model;"
          "\n  cached prompt tokens do not count toward the limits, so real token use is lower."
          "\n  Check your own limits at https://console.groq.com/settings/limits")


def run_experiment(name: str, claims: list[str], variants: list[str], runs: int,
                   model: str | None, max_requests: int | None = None,
                   dry_run: bool = False, verbose: bool = False, llm_factory=None,
                   provider: str | None = None) -> int:
    """llm_factory (tests only) returns a fake client for each run."""
    from agent import review_claim
    from evaluate import grade, load_answer_key
    from llm import DEFAULT_PROVIDER, default_model

    provider = provider or DEFAULT_PROVIDER
    model = model or default_model(provider)
    path = results_path(name)
    rows = load_rows(path)
    done = {(r["run"], r["claim_id"], r["variant"]) for r in rows
            if r.get("stop_reason") not in ("quota_exhausted", "llm_error")}
    todo = [t for t in plan(claims, variants, runs) if t not in done]
    print(f"results file: {path}  ({len(done)} runs already done, {len(todo)} to go)")
    print_estimate(estimate(todo, rows), f"{provider}:{model}", provider)
    if dry_run or not todo:
        return 0

    key = load_answer_key()
    RESULTS_DIR.mkdir(exist_ok=True)
    used_requests, used_cost, started = 0, 0.0, time.time()
    for i, (run, cid, variant) in enumerate(todo, 1):
        if max_requests is not None and used_requests >= max_requests:
            print(f"\nStopping: request budget of {max_requests} used. "
                  "Run the same command again to continue.")
            return 3
        print(f"[{i}/{len(todo)}] run {run}  {cid}  {variant} ...", end=" ", flush=True)
        result = review_claim(cid, model=model, interactive=False, verbose=verbose,
                              variant=variant, provider=provider,
                              llm=llm_factory(cid) if llm_factory else None)
        used_requests += result.requests
        used_cost += result.usage.get("cost") or 0.0
        if result.stop_reason in ("quota_exhausted", "llm_error"):
            print(f"stopped ({result.stop_reason}); see {result.log_path}")
            print(f"\n{used_requests} requests used this session. Progress is saved; "
                  "run the same command later to resume.")
            return 3
        row = grade(result, key)
        row.update(run=run, experiment=name)
        with path.open("a") as f:
            f.write(json.dumps(row, default=str) + "\n")
        cost = result.usage.get("cost") or 0.0
        print(f"{row['agent']}  ({'ok' if row['checks']['decision_matches_answer_key'] else 'WRONG'}"
              f", total {'ok' if row['checks']['claim_total_matches_code'] else 'WRONG'}"
              f", {result.requests} req, {result.seconds:.0f}s"
              + (f", ${cost:.4f}" if cost else "") + ")")
    mins = (time.time() - started) / 60
    spent = f", ${used_cost:.4f} spent" if used_cost else ""
    print(f"\nDone: {len(todo)} runs, {used_requests} requests, {mins:.1f} min{spent}. "
          f"Results: {path}\nNext: python3 main.py analyze")
    return 0


# --------------------------------------------------------------------------- #
# Re-grading from logs (no API calls)
# --------------------------------------------------------------------------- #
def result_from_log(log_path: Path):
    """Rebuild a ReviewResult from a run's JSONL log, so grading can be repeated
    (e.g. after a grader fix) without calling the model again."""
    from agent import ReviewResult
    events = [json.loads(l) for l in Path(log_path).read_text().splitlines() if l.strip()]
    start = next(e for e in events if e["event"] == "start")
    end = next(e for e in reversed(events) if e["event"] == "end")
    calls = [{k: e[k] for k in ("turn", "tool", "input", "output", "is_error")}
             for e in events if e["event"] == "tool_call"]
    return ReviewResult(
        start["claim_id"], end.get("recommendation"), calls, Path(log_path),
        end["stop_reason"], end["turns"], variant=start.get("variant", "baseline"),
        model=start.get("model", ""), requests=end.get("requests", 0),
        usage=end.get("usage") or {}, gate_refusals=end.get("gate_refusals", 0),
        gate_overridden=end.get("gate_overridden", False), seconds=end.get("seconds", 0.0),
        provider=start.get("api", ""))


def regrade(paths: list[Path]) -> int:
    """Re-grade every row of the given results files from its log. The first time,
    the original file is copied to results/original_grading/ for comparison."""
    import shutil
    from evaluate import grade, load_answer_key, resolve_log
    key = load_answer_key()
    backup_dir = RESULTS_DIR / "original_grading"
    for path in paths:
        rows = load_rows(path)
        backup = backup_dir / path.name
        if not backup.exists():
            backup_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup)
        new_rows, changed = [], 0
        for r in rows:
            g = grade(result_from_log(resolve_log(r["log"])), key)
            g.update(run=r["run"], experiment=r.get("experiment"))
            changed += any(g.get(k) != r.get(k) for k in
                           ("passed", "violations_listed", "missing_listed", "evidence"))
            new_rows.append(g)
        path.write_text("".join(json.dumps(g, default=str) + "\n" for g in new_rows))
        print(f"{path.name}: {len(new_rows)} runs re-graded, {changed} changed "
              f"(original kept in {backup})")
    return 0
