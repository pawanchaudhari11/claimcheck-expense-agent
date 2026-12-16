# ClaimCheck: an expense-policy agent, and how reliable it really is

CSYE 7374 Agentic AI final project (individual) by Pawan Chaudhari. It extends my mini project.

ClaimCheck is a command-line AI agent that reviews **fictional** employee expense claims
against a small company travel policy. It **recommends** one of four decisions to a human
finance reviewer: `APPROVE`, `FLAG_FOR_REVIEW`, `REJECT` or `NEEDS_INFO`. It never approves
a payment itself.

The final project is about **reliability**. I tested the agent on 20 claims with repeated
runs and two models (160 graded runs), and tested one intervention: an evidence gate.

- Report: [`docs/ClaimCheck_Final_Report.pdf`](docs/ClaimCheck_Final_Report.pdf)
- Full results: [`results/summary.md`](results/summary.md)

## Main findings

| | gpt-oss-20b baseline | gpt-oss-20b enforced | gpt-oss-120b baseline | gpt-oss-120b enforced |
|---|---|---|---|---|
| Runs | 60 | 60 | 20 | 20 |
| Decision correct | 88% | 92% | 100% | 100% |
| Claim total correct | 92% | 100% | 100% | 100% |
| All violations listed (runs with any) | 50% | 53% | 83% | 83% |
| Runs with unsupported numbers | 22% | 13% | 50% | 45% |
| Cost per run | $0.0014 | $0.0017 | $0.0007 | $0.0009 |

1. **The evidence gate fixed what it checks, and nothing else.** Totals went from 92% to
   100% correct (exact McNemar p = 0.06). Decisions moved only from 88% to 92% (p = 0.63).
2. **The real cause of wrong decisions was skipped policy lookups.** On gpt-oss-20b, all 12
   wrong decisions came from runs that never read the policy section for one of the claim's
   expense categories. Runs that read every category were correct 35/35 times (Fisher
   p = 0.013). In one log the model reasons *"We need lodging limit? Not provided. Only meals
   limit... So rule 4: APPROVE"*: it treated limits it never read as limits that don't exist.
3. **The model misreports its own process.** It writes overages it computed in its head, once
   adding "as calculated by calculate" when no such calculation exists. Grading therefore
   uses logs and code-computed values only.
4. **Proposed next step (not yet run):** put the whole ~400-token policy in the prompt, so
   there is no lookup to skip. This simpler design is predicted to beat more enforcement.

## How it works

```
claim JSON ──► LLM (openai/gpt-oss-20b) ──decides next step──► one of the tools
                    ▲                                              │
                    └────────── tool result (JSON) ◄───────────────┘
           (loop repeats until the model calls submit_recommendation; max 15 turns)
```

| Tool / action | What it does |
|---|---|
| `lookup_policy` | Reads rules from `data/policy.json`: category limits, required receipt fields, decision rules |
| `calculate` | Safe arithmetic evaluator (AST based, no `eval`) for totals, daily sums and limit comparisons |
| `check_receipts` | Finds receipts missing required fields (date, merchant, amount, category) |
| `ask_employee` | Asks the human for missing details instead of guessing. With `-i` you answer it; otherwise it returns "no answer" |
| `submit_recommendation` | Final structured recommendation; this ends the run |

Policy decision rules, applied in order: missing receipt field → `NEEDS_INFO`;
non-reimbursable expense (alcohol, non-economy airfare) → `REJECT`; limit exceeded →
`FLAG_FOR_REVIEW`; otherwise → `APPROVE`.

**Two agent variants** (same prompt, same tools):

- `baseline`: the mini-project agent, unchanged.
- `enforced`: `submit_recommendation` is refused (at most twice, then let through) until:
  `check_receipts` was called, the `decision_rules` were read, the submitted `claim_total`
  equals a `calculate` result, and every date with two or more meal receipts was summed with
  `calculate`. The gate (`evidence.py`) reads only the claim and the log, never the answer key.

Every model response (reasoning, text, tool calls) and every tool result is written to
`logs/<CLAIM>_<provider>-<variant>_<timestamp>.jsonl`.

## Setup

Requires **Python 3.10+**. The agent uses only the standard library. `matplotlib` is
optional (charts in `analyze`); `fpdf2` is only needed to rebuild the report PDF.

API keys go in a `.env` file in this folder. `.env` is git-ignored, so keys are never committed:

```bash
GROQ_API_KEY=gsk_...            # https://console.groq.com  (free tier; default provider)
OPENROUTER_API_KEY=sk-or-...    # https://openrouter.ai/keys (pay as you go; used for the experiments)
# LLM_PROVIDER=openrouter       # optional: make OpenRouter the default
```

Both providers serve the same open-weight `openai/gpt-oss-20b` model through the same
chat-completions API. Pass `--provider openrouter` (or `groq`) and `--model <name>` to choose.

## Commands

```bash
# Offline (no API key needed)
python3 main.py list                       # the 20 sample claims
python3 main.py reference CLM-020          # rule-based correct answer, no LLM
python3 -m unittest discover -s tests -v   # 31 offline tests

# One claim with the agent (about 7 requests, under $0.01 on OpenRouter)
python3 main.py review CLM-020 --provider openrouter
python3 main.py review CLM-011 --provider openrouter --variant enforced
python3 main.py review CLM-003 --provider openrouter -i     # you answer the agent's question

# Grade all 20 claims once
python3 main.py test --provider openrouter -q

# The experiment (resumable: re-run the same command to continue after any stop)
python3 main.py experiment --provider openrouter --runs 3 --dry-run   # cost estimate, no requests
python3 main.py experiment --provider openrouter --runs 3             # gpt-oss-20b, 120 runs, ~$0.19
python3 main.py experiment --provider openrouter --model openai/gpt-oss-120b --runs 1   # 40 runs, ~$0.03

# Analysis (no API calls)
python3 main.py analyze      # results/summary.md, summary.json, figures/*.png
python3 main.py regrade      # re-grade saved runs from their logs after a grader change
python3 main.py show CLM-020_openrouter-baseline_20261215-225605.jsonl   # readable trace of a saved run
```

On the Groq free tier (100 requests/day per model as of December 2026), add
`--max-requests 95` to `experiment`. The run stops before the limit and resumes the next day.

## How results are verified

Nothing is accepted because the model says so. For each run, `evaluate.py` checks:

1. The **decision** matches `data/answer_key.json`, and the answer key agrees with an
   independent **rule-based checker** (`reference_review`) that works from `policy.json` alone.
2. The **claim total** matches the total computed by code (±$0.01).
3. The **required tools** were actually called (from the logged tool calls).
4. **Every violation** the reference found is named in `policy_violations` (and, as a second
   measure, anywhere in violations or reasons). **Missing fields** are named with their item.
5. **Evidence**: the total came from a `calculate` result; multi-receipt meal days were summed
   by `calculate`; the policy section for every category on the claim was read; and the
   **unsupported numbers** check finds amounts in the reasons that appear in no input or tool
   output (dates, item numbers and small counts are ignored).

`analyze.py` adds 95% Wilson intervals, exact McNemar tests (baseline vs enforced, paired by
claim and run), consistency across repeats, accuracy by claim type and by policy coverage, and cost.

The grader itself was audited against real agent output. Its first version undercounted
listed violations (15% vs the real 56%). The fixed matchers are tested on real wording in
`tests/test_final.py`, and the original grading is kept in `results/original_grading/`.

## Test claims

| Claim | Scenario | Expected |
|---|---|---|
| CLM-001 | All receipts complete, all limits respected | APPROVE |
| CLM-002 | 3 meal receipts on one day total $103 > $75, though each is under | FLAG_FOR_REVIEW |
| CLM-003 | Hotel receipt has no date | NEEDS_INFO |
| CLM-004 | Business-class flight ($640, under the $800 limit) | REJECT |
| CLM-005 | Every amount exactly AT its limit ($75 meals, $200 hotel, $60 taxi) | APPROVE |
| CLM-006 | Second hotel night $235 > $200 | FLAG_FOR_REVIEW |
| CLM-007 | One Lyft ride $72.40 > $60 | FLAG_FOR_REVIEW |
| CLM-008 | Dinner with alcohol ($58, under the meal limit) | REJECT |
| CLM-009 | Taxi receipt has no merchant | NEEDS_INFO |
| CLM-010 | Meal receipt has no amount | NEEDS_INFO |
| CLM-011 | Two violations: hotel $215 and meals $88.10 on one day | FLAG_FOR_REVIEW |
| CLM-012 | First-class flight AND a taxi $65 > $60 | REJECT |
| CLM-013 | Missing meal date AND hotel $250 > $200 | NEEDS_INFO |
| CLM-014 | 4-day trip, 11 items; one day's meals total $79.85 | FLAG_FOR_REVIEW |
| CLM-015 | 4-day trip, 11 items, all within limits; one day $74.99 | APPROVE |
| CLM-016 | Economy flight $845 > $800 | FLAG_FOR_REVIEW |
| CLM-017 | Meals of $60 and $70 on different dates (trap: don't add across dates) | APPROVE |
| CLM-018 | Receipt has no category | NEEDS_INFO |
| CLM-019 | Alcohol AND meals $82 on one day | REJECT |
| CLM-020 | Two taxi rides over the limit ($61 and $88.25) | FLAG_FOR_REVIEW |

## Project layout

```
main.py             command-line interface
agent.py            agent loop, system prompt, evidence gate, tool-argument validation, JSONL logs
llm.py              chat-completions client (Groq or OpenRouter), .env loader, rate-limit handling
tools.py            tool implementations + JSON schemas sent to the model
evidence.py         evidence checks shared by the gate and the grader
evaluate.py         grading: answer key + rule-based reference + log checks
experiment.py       resumable repeated-run experiment, cost estimate, re-grading from logs
analyze.py          tables, statistics and figures from results/*.jsonl
data/               policy.json, 20 fictional claims, answer_key.json
tests/              31 offline tests (tools, reference, gate, matchers, resume), with a fake model
results/            experiment results (one JSON row per graded run), summary.md, figures/
logs/               full trace of every run (model reasoning, tool calls, tool results)
docs/               final report (PDF + build script), presentation slides and script
```

## Notes and limitations

- The model runs at temperature 0, but decisions still changed between repeats on 1–3 of 20 claims.
- OpenRouter routes requests to several hosts (Groq, PrimeIntellect, Darkbloom and others).
  The host of every request is logged, but hosts were not pinned.
- The Groq free tier dropped from 1,000 to 100 requests/day per model during the project, so
  the experiments ran on OpenRouter. The total cost was $0.22 for about 1,050 requests.
- The 20 claims are synthetic and written by me; 3 repeats on one model, 1 on the other.
- All people, companies and receipts are fictional.
