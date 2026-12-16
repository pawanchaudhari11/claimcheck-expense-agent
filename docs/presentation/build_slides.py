"""Build docs/presentation/ClaimCheck_Final_Presentation.pptx

    pip install python-pptx      # only needed to rebuild the slides
    python3 docs/presentation/build_slides.py
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "results" / "figures"
OUT = Path(__file__).with_name("ClaimCheck_Final_Presentation.pptx")

BLUE = RGBColor(0x1F, 0x4E, 0x8C)
DARK = RGBColor(0x22, 0x22, 0x22)
GREY = RGBColor(0x66, 0x66, 0x66)
RED = RGBColor(0xC0, 0x39, 0x2B)
GREEN = RGBColor(0x2E, 0x7D, 0x32)
LIGHT = RGBColor(0xEE, 0xF3, 0xFA)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def box(slide, x, y, w, h, fill=None, line=None):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
    return s


def text(slide, x, y, w, h, paras, size=20, color=DARK, bold=False, align=PP_ALIGN.LEFT):
    """paras: list of str or (str, dict) with keys size/color/bold/bullet."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, p in enumerate(paras):
        t, o = (p, {}) if isinstance(p, str) else p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = o.get("align", align)
        para.space_after = Pt(o.get("space", 8))
        run = para.add_run()
        run.text = ("•  " if o.get("bullet") else "") + t
        run.font.size = Pt(o.get("size", size))
        run.font.bold = o.get("bold", bold)
        run.font.color.rgb = o.get("color", color)
        run.font.name = "Arial"
    return tb


def slide(title, number):
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, 13.333, 1.05, fill=BLUE)
    text(s, 0.5, 0.18, 12.3, 0.8, [title], size=30, color=RGBColor(255, 255, 255), bold=True)
    text(s, 12.2, 7.0, 1.0, 0.4, [str(number)], size=11, color=GREY, align=PP_ALIGN.RIGHT)
    return s


def B(t, **o):
    o.setdefault("bullet", True)
    return (t, o)


# 1 ── title
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=BLUE)
text(s, 0.8, 2.0, 11.7, 1.2, ["ClaimCheck"], size=54, color=RGBColor(255, 255, 255), bold=True)
text(s, 0.8, 3.1, 11.7, 1.0, ["How reliable is an expense-policy agent?"], size=30,
     color=RGBColor(0xDD, 0xE7, 0xF5))
text(s, 0.8, 4.6, 11.7, 1.4, ["Pawan Chaudhari  ·  CSYE 7374 Agentic AI  ·  Final project",
                              "Extending my mini project: from 4 claims run once to 160 graded runs"],
     size=18, color=RGBColor(0xDD, 0xE7, 0xF5))

# 2 ── what it does
s = slide("What ClaimCheck does", 2)
text(s, 0.6, 1.4, 6.3, 5.5, [
    B("Reviews a fictional expense claim against a travel policy"),
    B("Recommends APPROVE, FLAG_FOR_REVIEW, REJECT or NEEDS_INFO to a human reviewer; never pays anything"),
    B("An LLM (gpt-oss-20b) picks every next step; there is no fixed script"),
    B("Every model response and tool result is logged"),
    B("Grading uses the logs and code-computed answers, never the model's word"),
], size=20)
box(s, 7.3, 1.45, 5.4, 5.2, fill=LIGHT)
text(s, 7.55, 1.6, 5.0, 5.0, [
    ("5 tools the model chooses from", {"bold": True, "color": BLUE, "size": 18}),
    ("lookup_policy  –  read limits and rules", {"size": 16}),
    ("calculate  –  exact arithmetic", {"size": 16}),
    ("check_receipts  –  find missing fields", {"size": 16}),
    ("ask_employee  –  ask instead of guessing", {"size": 16}),
    ("submit_recommendation  –  final answer", {"size": 16, "space": 18}),
    ("Decision rules, in order", {"bold": True, "color": BLUE, "size": 18}),
    ("1  missing field → NEEDS_INFO", {"size": 16}),
    ("2  alcohol / non-economy → REJECT", {"size": 16}),
    ("3  limit exceeded → FLAG_FOR_REVIEW", {"size": 16}),
    ("4  otherwise → APPROVE", {"size": 16}),
], size=16)

# 3 ── beyond the mini project
s = slide("Beyond the mini project: reliability, not features", 3)
text(s, 0.6, 1.35, 12.2, 1.2, [
    ("Mini project: 4/4 claims passed, one run each. That proves little, and one log showed the model "
     "claiming the calculator did a sum it had done itself.", {"size": 19, "color": GREY}),
], size=19)
text(s, 0.6, 2.55, 12.2, 1.0, [("Question: is it reliable, and does forcing tool-backed evidence help?",
                                {"bold": True, "color": BLUE, "size": 23})])
text(s, 0.6, 3.45, 12.2, 3.8, [
    B("Test set 4 → 20 claims: limits hit exactly, one cent under, 11-receipt trips, two violations at once, every missing field, a cross-date trap"),
    B("New “enforced” variant: refuses to submit until the total and daily meal sums come from the calculator, receipts were checked and rules were read"),
    B("New measures: every violation listed?  total from calculator?  numbers no tool produced?  same answer on repeats?"),
    B("Experiment: 20 claims × 2 variants × 3 runs on gpt-oss-20b, plus gpt-oss-120b  =  160 graded runs, $0.22"),
    B("Resumable runner, re-grading from logs, statistics, 8 → 31 offline tests"),
], size=18)

# 4 ── live demo
s = slide("Live demo", 4)
text(s, 0.6, 1.5, 12.2, 5.5, [
    ("1.  python3 main.py review CLM-020 --provider openrouter", {"bold": True, "size": 22, "color": BLUE}),
    ("Two taxi rides over the $60 limit. Watch which policy sections the model reads.", {"size": 18, "color": GREY, "space": 22}),
    ("2.  python3 main.py reference CLM-020", {"bold": True, "size": 22, "color": BLUE}),
    ("The rule-based checker, without the LLM: the correct answer is FLAG_FOR_REVIEW.", {"size": 18, "color": GREY, "space": 22}),
    ("3.  The log file", {"bold": True, "size": 22, "color": BLUE}),
    ("Reasoning → tool call → tool result → next decision, all recorded.", {"size": 18, "color": GREY}),
])

# 5 ── results table
s = slide("Results: 160 graded runs", 5)
rows = [["", "20b baseline", "20b enforced", "120b baseline", "120b enforced"],
        ["Decision correct", "88%", "92%", "100%", "100%"],
        ["Claim total correct", "92%", "100%", "100%", "100%"],
        ["All violations listed", "50%", "53%", "83%", "83%"],
        ["Runs with unsupported numbers", "22%", "13%", "50%", "45%"],
        ["Same decision on all 3 repeats", "19/20", "17/20", "–", "–"],
        ["Cost per run", "$0.0014", "$0.0017", "$0.0007", "$0.0009"]]
tbl = s.shapes.add_table(len(rows), 5, Inches(0.6), Inches(1.4), Inches(12.1), Inches(3.4)).table
for r, row in enumerate(rows):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.text = val
        p = cell.text_frame.paragraphs[0]
        p.font.size = Pt(18)
        p.font.name = "Arial"
        p.font.bold = r == 0 or c == 0
        p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
tbl.columns[0].width = Inches(4.1)
for c in range(1, 5):
    tbl.columns[c].width = Inches(2.0)
text(s, 0.6, 5.1, 12.2, 2.2, [
    B("The gate fixed what it checks: totals 92% → 100% (p = 0.06)"),
    B("But decisions barely moved: 88% → 92% (p = 0.63, not significant)"),
    B("All 20b errors were on 3 claims with one receipt over a per-item limit (CLM-007, 016, 020)"),
], size=19)

# 6 ── root cause
s = slide("Why it fails: skipped policy lookups", 6)
s.shapes.add_picture(str(FIG / "coverage.png"), Inches(0.4), Inches(1.3), width=Inches(7.2))
text(s, 7.8, 1.35, 5.2, 5.8, [
    ("Every one of the 12 wrong decisions came from a run that never read the policy for one of the claim's categories.",
     {"size": 19, "bold": True, "color": RED, "space": 14}),
    ("Read every category: 35/35 correct.  Skipped one: 73/85 (Fisher p = 0.013).", {"size": 17, "space": 16}),
    ("CLM-020 log, before approving two over-limit taxi rides:", {"size": 16, "color": GREY}),
    ("“We need lodging limit? Not provided. Only meals limit… So rule 4: APPROVE.”",
     {"size": 18, "bold": True, "color": BLUE, "space": 14}),
    ("Limits it never read were treated as limits that do not exist. My gate checked arithmetic, so it could not catch this.",
     {"size": 16}),
])

# 7 ── problems
s = slide("Problems and reliability issues I hit", 7)
text(s, 0.6, 1.4, 12.2, 5.8, [
    B("Garbage output crashed the experiment: one host sent a claim ID of “CLM-CLM-011” plus hundreds of junk characters. Fixed with input validation, tool errors returned to the model, and a regression test", size=19),
    B("My own grader was wrong: it reported 15% of violations listed when the truth was 56%. I audited it against real outputs, fixed it, and re-graded all 160 runs from logs (originals kept)", size=19),
    B("The model misreports its process: “The difference is $35.0 as calculated by calculate”, but no such calculation exists", size=19),
    B("My tool description caused under-reporting: “policy_violations = each limit exceeded”, so prohibited items went into reasons instead", size=19),
    B("Temperature 0 is not deterministic: answers changed between repeats on 1–3 of 20 claims", size=19),
    B("Free API quota dropped 10× mid-project, so the runner became resumable and budget-capped", size=19),
])

# 8 ── lessons
s = slide("What I learned, and what remains", 8)
text(s, 0.6, 1.4, 7.0, 5.8, [
    ("Lessons", {"bold": True, "color": BLUE, "size": 22}),
    B("4/4 on easy tests overstated reliability"),
    B("Enforcement fixes what it checks, and nothing else"),
    B("Measure before building the fix: the logs, not my hypothesis, found the cause"),
    B("Tool descriptions and graders need testing too"),
    ("Limitations", {"bold": True, "color": BLUE, "size": 22}),
    B("20 synthetic claims written by me; few repeats"),
    B("Hosts not pinned; text matchers are heuristics"),
    B("The coverage finding is correlational"),
], size=18)
box(s, 7.9, 1.5, 4.9, 4.6, fill=LIGHT)
text(s, 8.15, 1.65, 4.5, 4.4, [
    ("Next step (not yet run)", {"bold": True, "color": GREEN, "size": 21}),
    ("A simpler design: put the whole ~400-token policy in the prompt, so there is no lookup to skip.", {"size": 18, "space": 14}),
    ("Prediction: CLM-007, 016 and 020 become correct, at a lower cost per run.", {"size": 18}),
])

# 9 ── close
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, fill=BLUE)
text(s, 0.8, 2.3, 11.7, 1.2, ["Thank you"], size=48, color=RGBColor(255, 255, 255), bold=True)
text(s, 0.8, 3.5, 11.7, 2.0, [
    "A small agent, tested hard: the evidence says where it fails and why.",
    "Code, data, logs and report: see the GitHub link in the report.",
], size=20, color=RGBColor(0xDD, 0xE7, 0xF5))

import datetime as _dt
cp = prs.core_properties
cp.author = cp.last_modified_by = "Pawan Chaudhari"
cp.title = "ClaimCheck: How reliable is an expense-policy agent?"
cp.subject = "CSYE 7374 Agentic AI final project"
cp.comments = ""
cp.created = cp.modified = _dt.datetime.now()
cp.revision = 1
prs.save(OUT)
print(f"written: {OUT}")
