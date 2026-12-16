# ClaimCheck final presentation: script and demo guide

Target length **about 5 minutes** (the limit is 4–6). Slides:
`docs/presentation/ClaimCheck_Final_Presentation.pptx` (9 slides). The script is about 700
spoken words. Lines in [brackets] are cues; don't read them aloud.

---

## Before you record (5 minutes of setup)

1. Open a terminal in the project folder. Make the font large (Cmd +) and run `clear`.
2. Warm-up run, so the first call isn't slow on camera:
   `python3 main.py reference CLM-020`
3. Open the slides in Keynote or PowerPoint.
4. Record with QuickTime: File → New Screen Recording, with the microphone on.
5. **Never show `.env`** on screen.

The live run costs under one cent. If the API is slow or fails while recording, use the
backup in step 3 of the demo (a saved log); it shows the same thing.

---

## 0:00 – 0:30 · Slide 1 (title)

Hi, I'm Pawan. My final project is ClaimCheck, an AI agent that reviews employee expense
claims against a company travel policy. For the final project I didn't add features. I asked
a harder question: how reliable is this agent really, and can I make it more reliable?

## 0:30 – 1:00 · Slide 2 (what it does)

ClaimCheck reads a claim and recommends one of four decisions to a human reviewer: approve,
flag for review, reject, or needs info. It never pays anything itself. A language model,
gpt-oss-20b, decides every step. It picks from five tools: look up the policy, a calculator,
a receipt checker, ask the employee, and submit. Everything it does is logged, and I grade it
from those logs, not from what the model says it did.

## 1:00 – 1:40 · Slide 3 (beyond the mini project)

My mini project passed four out of four claims, once each. That proves very little. I had also
seen the model claim the calculator did a sum it had actually done in its head.

So I grew the test set to twenty claims: amounts exactly at a limit, trips with eleven
receipts, claims that break two rules, and every kind of missing field. I built an "enforced"
version that refuses to submit until its numbers come from the calculator. Then I ran 160
graded runs on two models. The total cost was 22 cents.

## 1:40 – 2:50 · Slide 4, then switch to the terminal (live demo)

[Switch to terminal.]

Here's claim 20: two taxi rides over the sixty-dollar limit.

[Run:] `python3 main.py review CLM-020 --provider openrouter`

You can see the model's reasoning, each tool call, and the result that comes back. Notice
which policy sections it looks up.

[When it finishes, say what happened:]
- *If it says APPROVE:* It approved it, and that's wrong. It never looked up the
  ground-transport limit.
- *If it says FLAG_FOR_REVIEW:* This time it got it right. But in my experiment the same model
  got this claim wrong in five of six runs. I'll show one.

[Run:] `python3 main.py reference CLM-020`

This is my rule-based checker, with no AI involved. The correct answer is flag for review,
with two violations.

[Run:] `python3 main.py show CLM-020_openrouter-baseline_20261215-225605.jsonl --width 400`

This is a saved run. At turn three the model plans to look up all four categories, but it
only reads meals. Then at turn six it says: "We need lodging limit? Not provided. Only meals
limit." So it approves.

## 2:50 – 3:30 · Slide 5 (results)

[Back to slides.]

Across 160 runs, the small model got 88 percent of decisions right. The enforced version made
every claim total correct, up from 92 percent. But decisions only moved from 88 to 92
percent, and that isn't statistically significant. All the errors were on three claims where
one receipt is over a per-item limit. The larger model got everything right.

## 3:30 – 4:10 · Slide 6 (root cause)

So why? I grouped every run by whether the model read the policy for every category on the
claim. When it did, it was right thirty-five out of thirty-five times. Every single wrong
decision came from a run that skipped a category. It treats a limit it never read as a limit
that doesn't exist. My gate checked arithmetic, so it couldn't catch this. I built the fix
before I measured the problem.

## 4:10 – 4:45 · Slide 7 (problems)

I also hit real reliability problems. One server sent back a garbage claim ID and crashed the
whole experiment. I fixed that and added a regression test. My own grader was wrong, too: it
said 15 percent of violations were listed when the real number was 56. I audited it and
re-graded everything from the logs. And the model sometimes says "as calculated by calculate"
for a number no tool ever produced.

## 4:45 – 5:15 · Slide 8 (lessons)

What I learned: four out of four on easy tests overstated reliability. Enforcement fixes
exactly what it checks and nothing else. And the logs, not my hypothesis, found the real
cause. The simpler fix is probably better: put the whole policy in the prompt, so there's
nothing to skip. That's my next experiment, and I haven't run it yet.

## 5:15 – 5:25 · Slide 9

Thanks for watching. The code, data, every log and the report are in the GitHub repo.

---

## Demo cheat sheet (copy and paste)

```bash
cd <path-to-this-repo>      # the project folder
clear
python3 main.py review CLM-020 --provider openrouter
python3 main.py reference CLM-020
python3 main.py show CLM-020_openrouter-baseline_20261215-225605.jsonl --width 400
```

Optional extras if you have time to spare (each about 15 seconds):

```bash
python3 main.py review CLM-003 --provider openrouter -i    # agent asks YOU for the missing hotel date
python3 -m unittest discover -s tests                      # 31 offline tests pass
open results/figures/coverage.png                          # the root-cause chart
```

## After recording

- Trim dead time in QuickTime (Edit → Trim). Don't cut out anything the agent actually did.
- If the file is too big to upload, put it on Google Drive or OneDrive set to "anyone with the
  link can view". Then rebuild the report with that link on page 1:
  `python3 docs/build_report.py --repo <github-url> --video <video-url>` (needs `pip install fpdf2`).
