"""Build the final-project PDF report: docs/ClaimCheck_Final_Report.pdf

    pip install fpdf2          # only needed to rebuild the report
    python3 docs/build_report.py --repo https://github.com/<you>/<repo> --video <link>

All numbers come from results/summary.md (python3 main.py analyze). The figures
are read from results/figures/.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
OUT = ROOT / "docs" / "ClaimCheck_Final_Report.pdf"
FONT_DIR = Path("/System/Library/Fonts/Supplemental")

BLUE = (31, 78, 140)
GREY = (90, 90, 90)


class Report(FPDF):
    def __init__(self):
        super().__init__(format="Letter")
        self.set_margins(17, 14, 17)
        self.set_auto_page_break(True, 14)
        if (FONT_DIR / "Arial.ttf").exists():
            self.add_font("Body", "", str(FONT_DIR / "Arial.ttf"))
            self.add_font("Body", "B", str(FONT_DIR / "Arial Bold.ttf"))
            self.add_font("Body", "I", str(FONT_DIR / "Arial Italic.ttf"))
            self.fam = "Body"
        else:                                   # fallback: core font, ASCII only
            self.fam = "Helvetica"

    def footer(self):
        self.set_y(-10)
        self.set_font(self.fam, "", 7.5)
        self.set_text_color(*GREY)
        self.cell(0, 4, f"ClaimCheck final report  |  page {self.page_no()}", align="C")
        self.set_text_color(0, 0, 0)

    # ---- building blocks -------------------------------------------------
    def h1(self, text):
        self.set_font(self.fam, "B", 11)
        self.set_text_color(*BLUE)
        self.ln(1.5)
        self.cell(0, 6, text, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)

    def para(self, text, size=9.2, style=""):
        self.set_font(self.fam, style, size)
        self.multi_cell(0, 4.3, text, markdown=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def bullets(self, items, size=9.2):
        self.set_font(self.fam, "", size)
        for it in items:
            x = self.get_x()
            self.cell(4, 4.3, "•")
            self.multi_cell(0, 4.3, it, markdown=True, new_x="LMARGIN", new_y="NEXT")
            self.set_x(x)
        self.ln(1)

    def table(self, header, rows, widths, size=7.8, bold_first=True):
        self.set_font(self.fam, "", size)
        with super().table(col_widths=widths, text_align="CENTER", line_height=3.9,
                           first_row_as_headings=True, borders_layout="SINGLE_TOP_LINE",
                           cell_fill_color=(240, 244, 250), cell_fill_mode="ROWS") as t:
            r = t.row()
            for h in header:
                r.cell(h)
            for row in rows:
                r = t.row()
                for i, c in enumerate(row):
                    r.cell(c, align="LEFT" if (i == 0 and bold_first) else "CENTER")
        self.ln(1.5)

    def figure(self, path, w, caption):
        x = (self.w - w) / 2
        self.image(str(path), x=x, w=w)
        self.set_font(self.fam, "I", 7.8)
        self.set_text_color(*GREY)
        self.multi_cell(0, 3.6, caption, align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(1.5)


def build(repo: str, video: str) -> Path:
    pdf = Report()
    pdf.set_author("Pawan Chaudhari")
    pdf.set_title("ClaimCheck: How Reliable Is an Expense-Policy Agent?")
    pdf.set_subject("CSYE 7374 Agentic AI final project report")
    pdf.add_page()

    # ---- title block ----
    pdf.set_font(pdf.fam, "B", 15)
    pdf.set_text_color(*BLUE)
    pdf.cell(0, 8, "ClaimCheck: How Reliable Is an Expense-Policy Agent?", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font(pdf.fam, "", 9.5)
    pdf.cell(0, 5, "CSYE 7374 Agentic AI  |  Final project (individual)  |  Pawan Chaudhari  |  December 2026",
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(pdf.fam, "B", 9.5)
    pdf.cell(0, 5, f"GitHub repository: {repo}", new_x="LMARGIN", new_y="NEXT", link=repo if repo.startswith("http") else "")
    pdf.cell(0, 5, f"Recorded presentation: {video}", new_x="LMARGIN", new_y="NEXT", link=video if video.startswith("http") else "")
    pdf.ln(1)
    pdf.set_draw_color(*BLUE)
    pdf.line(17, pdf.get_y(), pdf.w - 17, pdf.get_y())
    pdf.ln(2)

    pdf.para("**Summary.** I extended my mini-project agent from 4 test claims run once to 20 claims run "
             "repeatedly (160 graded runs, two models), and tested one intervention: an evidence gate that "
             "refuses a recommendation until it is backed by tool results. The gate made every claim total "
             "correct (92% to 100%) but did not significantly improve decisions (88% to 92%, p = 0.63). The "
             "logs showed why: every wrong decision (12 of 12) happened in a run where the model skipped "
             "reading the policy for one of the claim's expense categories, a failure the gate did not check. "
             "The cause I had assumed from the mini project (mental arithmetic) was real, but it was not what "
             "made decisions wrong.")

    # ---- 1 ----
    pdf.h1("1. What the agent is designed to do")
    pdf.para("ClaimCheck reviews a fictional employee expense claim against a small travel policy and "
             "**recommends** one decision to a human finance reviewer: APPROVE, FLAG_FOR_REVIEW, REJECT or "
             "NEEDS_INFO. It never approves a payment itself. A language model (gpt-oss-20b, temperature 0) "
             "runs a tool loop and chooses every next step from five tools: lookup_policy, calculate (a safe "
             "arithmetic evaluator), check_receipts, ask_employee and submit_recommendation. The policy's "
             "decision rules apply in order: a missing receipt field gives NEEDS_INFO, a non-reimbursable item "
             "(alcohol, non-economy airfare) gives REJECT, an exceeded limit gives FLAG_FOR_REVIEW, otherwise "
             "APPROVE. Every model response and tool result is written to a JSONL log, and grading uses those "
             "logs and code-computed values, never the model's own description of what it did.")

    # ---- 2 ----
    pdf.h1("2. What I added beyond the mini project")
    pdf.para("The mini project passed 4/4 claims, one run each. That is weak evidence, and one of its logs "
             "showed the model saying a sum \"came from the calculator\" when it had done the sum itself. So the "
             "final project is about **reliability, not features**: no new tools were added.")
    pdf.bullets([
        "**Test set, 4 to 20 claims.** It now covers amounts exactly at a limit and one cent under, 4-day "
        "trips with 11 receipts, alcohol, first and business class, each kind of missing field, claims with "
        "two violations, and a trap (two large meals on different dates). Each expected decision was worked "
        "out by hand and must agree with an independent rule-based checker (enforced by a test).",
        "**Evidence-gated variant (\"enforced\").** Same prompt and tools, but submit_recommendation is refused "
        "(at most twice) until check_receipts has run, the decision rules were read, the claim total equals "
        "a calculate result, and every multi-receipt meal day was summed with calculate. The gate reads only "
        "the claim and the log, never the answer key.",
        "**New measurements.** Violation completeness (is every problem the reference found named?), "
        "missing-field naming, total taken from the calculator, meal-day coverage, __unsupported numbers__ "
        "(amounts in the written reasons that appear in no input or tool output), agreement across repeated "
        "runs, policy coverage, and cost.",
        "**Infrastructure.** A resumable experiment runner, re-grading from saved logs, Wilson confidence "
        "intervals and exact McNemar tests, an OpenRouter provider option, and 31 offline tests (up from 8).",
    ])

    # ---- 3 ----
    pdf.h1("3. How I evaluated it")
    pdf.para("**Design.** gpt-oss-20b (the mini-project model): 20 claims x 2 variants x 3 runs = 120 runs. "
             "gpt-oss-120b as a second model: 20 x 2 x 1 = 40 runs. Baseline and enforced runs are paired by "
             "claim and run number. Groq's free tier had dropped to 100 requests/day per model, so the runs "
             "used the same open-weight models through OpenRouter: about 1,050 requests, $0.22 in total. "
             "**Ground truth** is the answer key, cross-checked by the rule-based reference. A run is graded on "
             "its decision, its total (to the cent), the checks above, and the tools it actually called.")
    pdf.table(
        ["Metric (95% Wilson interval)", "20b baseline", "20b enforced", "120b baseline", "120b enforced"],
        [["Runs", "60", "60", "20", "20"],
         ["Decision correct", "88% [78-94]", "92% [82-96]", "100% [84-100]", "100% [84-100]"],
         ["Claim total correct", "92% [82-96]", "100% [94-100]", "100%", "100%"],
         ["Total taken from a calculate result", "90%", "100%", "95%", "100%"],
         ["All violations listed (runs with any)", "50% (18/36)", "53% (19/36)", "83% (10/12)", "83% (10/12)"],
         ["Violation named in violations OR reasons", "69%", "69%", "94%", "94%"],
         ["Missing field and item named", "100%", "100%", "100%", "100%"],
         ["Runs with unsupported numbers", "22%", "13%", "50%", "45%"],
         ["Same decision in all 3 runs (claims)", "19/20", "17/20", "n/a", "n/a"],
         ["Avg requests / cost per run", "6.7 / $0.0014", "7.3 / $0.0017", "4.3 / $0.0007", "5.2 / $0.0009"]],
        widths=(58, 28, 28, 28, 28))
    pdf.figure(FIG / "metrics.png", 160, "Figure 1. Main metrics by model and variant (error bars: 95% Wilson "
               "intervals). Source: results/summary.md.")

    # ---- 4 ----
    pdf.h1("4. Results")
    pdf.bullets([
        "**The original 4 claims still pass** (12/12 correct decisions on gpt-oss-20b), but the new claims "
        "expose errors: decision accuracy is 88%. All 7 baseline errors are on three claims where a single "
        "receipt is over a per-item limit: CLM-016 (economy flight $845 > $800, wrong 3/3), CLM-020 (taxis "
        "$61 and $88.25 > $60, wrong 3/3) and CLM-007 (taxi $72.40, wrong 1/3). Boundary, multi-day, "
        "meal-sum, missing-field and prohibited-item claims were always right.",
        "**The gate fixed what it checks.** Totals went from 92% to 100% (5 runs fixed, 0 broken; exact "
        "McNemar p = 0.06), and runs with unsupported numbers fell from 22% to 13%. Decisions moved only from "
        "88% to 92% (3 fixed, 1 broken, p = 0.63, not significant). 19 of 60 enforced runs were refused once "
        "(decision rules not read: 11, receipts not checked: 9, total not from the calculator: 4). No run "
        "needed the override. Cost: +9% requests and about +24% spend per run.",
        "**Temperature 0 is not deterministic.** Decisions changed between repeats on 1/20 claims (baseline) "
        "and 3/20 (enforced). The OpenRouter traffic was also served by several hosts.",
        "**The larger model was always right but still did arithmetic in its head.** gpt-oss-120b made no "
        "decision errors, yet half its runs state amounts (overages such as \"exceeded by $35\", daily sums) that no tool computed.",
        "**Violations are under-listed.** Only about half of the 20b runs with violations named all of them "
        "(17-25% on two-violation claims). Part of this is my own tool description: policy_violations was "
        "described as \"each limit exceeded\", so the model often put prohibited items (alcohol, business "
        "class) under reasons instead. Counting the reasons field as well raises recall from 56% to 69%.",
    ])

    # ---- 5 ----
    pdf.h1("5. Root cause: skipped policy lookups, not arithmetic")
    pdf.para("I grouped every run by whether the model read the policy section for **every** expense "
             "category on the claim. On gpt-oss-20b, runs that read them all were correct 35/35 times. All 12 "
             "wrong decisions came from runs that skipped at least one category (73/85 correct; one-sided "
             "Fisher exact p = 0.013). gpt-oss-120b read every category in 38 of its 40 runs.")
    pdf.figure(FIG / "coverage.png", 128, "Figure 2. Decision correctness by policy coverage. Every wrong "
               "decision is in a run that skipped a category's policy section.")
    pdf.para("The log of CLM-020, run 1 (baseline) shows how this happens. At turn 3 the model planned to "
             "\"lookup policy for meals, lodging, ground_transport, airfare\", but it looked up only meals and "
             "the decision rules. Before submitting it reasoned: __\"We need lodging limit? Not provided. Only "
             "meals limit... So no limit exceeded. So rule 4: APPROVE.\"__ It treated limits it had **never "
             "read** as limits that did not exist, and approved two taxi rides over the limit. My gate checked "
             "arithmetic and process steps, not policy coverage, which is why it could not catch this. The "
             "result is correlational (the model chooses both what to read and what to decide), but the "
             "separation is complete and the logs show the mechanism directly.")

    # ---- 6 ----
    pdf.h1("6. Problems and reliability issues I encountered")
    pdf.bullets([
        "**Degenerate model output crashed the experiment.** In run 22 one host returned a claim ID of "
        "\"CLM-CLM-011\" followed by hundreds of garbage characters. The file lookup raised an OS error and "
        "stopped the whole batch. The mini-project tests only covered well-formed bad input. Fix: claim IDs "
        "are validated, any tool exception becomes an error message the model can recover from, and a "
        "regression test replays the input.",
        "**My grader had bugs, found by auditing it.** The first violation matcher only accepted the merchant "
        "name or the amount written as 72.40, so it reported 15% recall when the real figure was 56%. "
        "Dates written with non-standard Unicode hyphens and ordinals (\"14th\") were counted as invented "
        "numbers. I fixed the matchers using real agent wording as tests, re-graded all 160 runs from their "
        "logs without new API calls, and kept the original grading in results/original_grading/.",
        "**The model misreports its own process.** In CLM-006 it wrote \"The difference is $35.0 as "
        "calculated by calculate\", but no calculate call produced 35. Self-reports cannot be trusted as "
        "evidence.",
        "**Smaller issues.** Two runs in the same second shared a log file (found by a test, fixed). One test "
        "claim (an $88 train ticket) was ambiguous under the taxi/rideshare limit and was replaced before any "
        "runs. The provider's free quota dropped tenfold mid-project, so the runner was made resumable and "
        "budget-capped.",
    ])

    # ---- 7 ----
    pdf.h1("7. What I learned, and limitations that remain")
    pdf.bullets([
        "**4/4 on easy cases overstated reliability.** Harder cases and repeats revealed a 12% decision error "
        "rate on the main model, concentrated in one specific behaviour.",
        "**Enforcement fixes what it checks and nothing else.** The gate made totals perfect but did not "
        "transfer to the failure that mattered. I built the fix from a hypothesis before measuring; the logs, "
        "not my hypothesis, located the real cause.",
        "**A simpler design probably beats more enforcement.** The whole policy is about 400 tokens. Putting it "
        "in the prompt (or having lookup_policy always return all of it) removes the decision the model gets "
        "wrong. This is the proposed next step, and the prediction is testable: CLM-007, -016 and -020 should "
        "become correct at a lower cost per run. It was not run, so it remains unverified.",
        "**Tool descriptions are part of the specification**, and **the evaluator needs tests too**: two of my "
        "most misleading numbers came from my own schema wording and my own grader.",
    ])
    pdf.para("**Limitations.** The 20 claims are synthetic and written by me, so they may share my blind "
             "spots. There are only 3 repeats on one model and 1 on the other, so the intervals are wide. "
             "OpenRouter routes requests to different hosts, which I did not pin. The text matchers are "
             "heuristics tested on real outputs but may miss paraphrases. The policy-coverage finding is "
             "correlational, and the proposed fix is untested.")
    pdf.para("**Individual contribution.** This is an individual project: all design, code, test claims, "
             "experiments and analysis are my own work.", size=8.8)

    OUT.parent.mkdir(exist_ok=True)
    pdf.output(str(OUT))
    return OUT


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="https://github.com/<your-username>/<repo-name>  (add before submitting)")
    ap.add_argument("--video", default="uploaded with this submission  (or add a link)")
    a = ap.parse_args()
    out = build(a.repo, a.video)
    print(f"written: {out}")
