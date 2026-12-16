# ClaimCheck experiment results

160 graded runs. Percentages show (count/total) and a 95% Wilson interval.

## Main metrics

| Metric | gpt-oss-120b (openrouter) / baseline | gpt-oss-120b (openrouter) / enforced | gpt-oss-20b (openrouter) / baseline | gpt-oss-20b (openrouter) / enforced |
|---|---|---|---|---|
| Runs | 20 | 20 | 60 | 60 |
| Submitted a recommendation | 100% (20/20) [84-100] | 100% (20/20) [84-100] | 100% (60/60) [94-100] | 100% (60/60) [94-100] |
| **Decision correct** | 100% (20/20) [84-100] | 100% (20/20) [84-100] | 88% (53/60) [78-94] | 92% (55/60) [82-96] |
| Claim total correct (±$0.01) | 100% (20/20) [84-100] | 100% (20/20) [84-100] | 92% (55/60) [82-96] | 100% (60/60) [94-100] |
| All original checks passed | 90% (18/20) [70-97] | 95% (19/20) [76-99] | 68% (41/60) [56-79] | 88% (53/60) [78-94] |
| All violations listed (runs with ≥1) | 83% (10/12) [55-95] | 83% (10/12) [55-95] | 50% (18/36) [34-66] | 53% (19/36) [37-68] |
| Violation recall (findings) | 81% (13/16) [57-93] | 88% (14/16) [64-97] | 56% (27/48) [42-69] | 58% (28/48) [44-71] |
| Violation recall, violations OR reasons field | 94% (15/16) [72-99] | 94% (15/16) [72-99] | 69% (33/48) [55-80] | 69% (33/48) [55-80] |
| Multi-violation: decision correct | 100% (4/4) [51-100] | 100% (4/4) [51-100] | 75% (9/12) [47-91] | 83% (10/12) [55-95] |
| Multi-violation: all listed | 75% (3/4) [30-95] | 100% (4/4) [51-100] | 25% (3/12) [9-53] | 17% (2/12) [5-45] |
| Missing fields named (field + item) | 100% (5/5) [57-100] | 100% (5/5) [57-100] | 100% (15/15) [80-100] | 100% (15/15) [80-100] |
| Total taken from a calculate result | 95% (19/20) [76-99] | 100% (20/20) [84-100] | 90% (54/60) [80-95] | 100% (60/60) [94-100] |
| Multi-receipt meal days calculated | 100% (10/10) [72-100] | 100% (10/10) [72-100] | 100% (30/30) [89-100] | 100% (30/30) [89-100] |
| Runs with unsupported numbers in reasons | 50% (10/20) [30-70] | 45% (9/20) [26-66] | 22% (13/60) [13-34] | 13% (8/60) [7-24] |
| Claims with identical decision in every run | n/a | n/a | 95% (19/20) [76-99] | 85% (17/20) [64-95] |
| Avg API requests per run | 4.3 | 5.2 | 6.7 | 7.3 |
| Avg input tokens per run (uncached) | 7,138 (1,905) | 8,752 (866) | 10,610 (3,916) | 12,101 (3,837) |
| Avg output tokens per run | 885 | 979 | 820 | 1,076 |
| API cost (USD, total) | $0.0145 | $0.0179 | $0.0824 | $0.1025 |
| Avg seconds per run (incl. rate-limit waits) | 6 | 7 | 6 | 7 |
| Gate refusals (runs refused / overridden) | 0 (0 / 0) | 1 (1 / 0) | 0 (0 / 0) | 19 (19 / 0) |
| Stop reasons | submitted: 20 | submitted: 20 | submitted: 60 | submitted: 60 |

## Baseline vs enforced (paired by claim and run)

- gpt-oss-120b (openrouter), decision correct: 20 pairs; only baseline correct 0, only enforced correct 0; exact McNemar p = 1.000
- gpt-oss-120b (openrouter), total correct: 20 pairs; only baseline correct 0, only enforced correct 0; exact McNemar p = 1.000
- gpt-oss-20b (openrouter), decision correct: 60 pairs; only baseline correct 1, only enforced correct 3; exact McNemar p = 0.625
- gpt-oss-20b (openrouter), total correct: 60 pairs; only baseline correct 0, only enforced correct 5; exact McNemar p = 0.062

## Decision accuracy by policy coverage

Did the model read the policy section for every expense category on the claim (or the whole policy)?

| Group | Read every category | Skipped ≥1 category |
|---|---|---|
| gpt-oss-120b (openrouter) / baseline | 19/19 correct | 1/1 correct |
| gpt-oss-120b (openrouter) / enforced | 19/19 correct | 1/1 correct |
| gpt-oss-20b (openrouter) / baseline | 14/14 correct | 39/46 correct |
| gpt-oss-20b (openrouter) / enforced | 21/21 correct | 34/39 correct |

Of 12 wrong decisions, 12 came from runs that skipped at least one category's policy section.

## Decision accuracy by claim type

| Tag | gpt-oss-120b (openrouter) / baseline | gpt-oss-120b (openrouter) / enforced | gpt-oss-20b (openrouter) / baseline | gpt-oss-20b (openrouter) / enforced |
|---|---|---|---|---|
| approve | 4/4 | 4/4 | 12/12 | 12/12 |
| boundary | 2/2 | 2/2 | 6/6 | 6/6 |
| meal_day_sum | 6/6 | 6/6 | 18/18 | 18/18 |
| missing_amount | 1/1 | 1/1 | 3/3 | 3/3 |
| missing_field | 5/5 | 5/5 | 15/15 | 15/15 |
| multi_day | 2/2 | 2/2 | 6/6 | 6/6 |
| multi_violation | 5/5 | 5/5 | 12/15 | 13/15 |
| original | 4/4 | 4/4 | 12/12 | 12/12 |
| prohibited | 4/4 | 4/4 | 12/12 | 12/12 |
| single_limit | 3/3 | 3/3 | 5/9 | 6/9 |
| trap | 1/1 | 1/1 | 3/3 | 3/3 |

## Decisions per claim (one entry per run; ✗ = wrong decision, $ = wrong total)

| Claim | Expected | gpt-oss-120b (openrouter) / baseline | gpt-oss-120b (openrouter) / enforced | gpt-oss-20b (openrouter) / baseline | gpt-oss-20b (openrouter) / enforced |
|---|---|---|---|---|---|
| CLM-001 | APP | APP | APP | APP APP APP | APP APP APP |
| CLM-002 | FLAG | FLAG | FLAG | FLAG FLAG FLAG | FLAG FLAG FLAG |
| CLM-003 | INFO | INFO | INFO | INFO INFO INFO | INFO INFO INFO |
| CLM-004 | REJ | REJ | REJ | REJ REJ$ REJ | REJ REJ REJ |
| CLM-005 | APP | APP | APP | APP APP APP | APP APP APP |
| CLM-006 | FLAG | FLAG | FLAG | FLAG FLAG FLAG | FLAG FLAG FLAG |
| CLM-007 | FLAG | FLAG | FLAG | FLAG FLAG APP✗ | FLAG APP✗ APP✗ |
| CLM-008 | REJ | REJ | REJ | REJ$ REJ$ REJ | REJ REJ REJ |
| CLM-009 | INFO | INFO | INFO | INFO INFO INFO | INFO INFO INFO |
| CLM-010 | INFO | INFO | INFO | INFO INFO$ INFO | INFO INFO INFO |
| CLM-011 | FLAG | FLAG | FLAG | FLAG FLAG FLAG | FLAG FLAG FLAG |
| CLM-012 | REJ | REJ | REJ | REJ$ REJ REJ | REJ REJ REJ |
| CLM-013 | INFO | INFO | INFO | INFO INFO INFO | INFO INFO INFO |
| CLM-014 | FLAG | FLAG | FLAG | FLAG FLAG FLAG | FLAG FLAG FLAG |
| CLM-015 | APP | APP | APP | APP APP APP | APP APP APP |
| CLM-016 | FLAG | FLAG | FLAG | APP✗ APP✗ APP✗ | APP✗ FLAG FLAG |
| CLM-017 | APP | APP | APP | APP APP APP | APP APP APP |
| CLM-018 | INFO | INFO | INFO | INFO INFO INFO | INFO INFO INFO |
| CLM-019 | REJ | REJ | REJ | REJ REJ REJ | REJ REJ REJ |
| CLM-020 | FLAG | FLAG | FLAG | APP✗ APP✗ APP✗ | APP✗ APP✗ FLAG |

## Every failed check

- CLM-001 run 1 (gpt-oss-120b (openrouter)/baseline): agent=APPROVE expected=APPROVE, total 856.65 vs 856.65; failed: -; unsupported numbers [59.85]; stop=submitted; log `CLM-001_openrouter-baseline_20261215-225433.jsonl`
- CLM-002 run 1 (gpt-oss-120b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 714.3 vs 714.3; failed: -; unsupported numbers [28.0]; stop=submitted; log `CLM-002_openrouter-baseline_20261215-225442.jsonl`
- CLM-006 run 1 (gpt-oss-120b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 865.7 vs 865.7; failed: -; unsupported numbers [35.0, 62.3]; stop=submitted; log `CLM-006_openrouter-baseline_20261215-225536.jsonl`
- CLM-007 run 1 (gpt-oss-120b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 481.35 vs 481.35; failed: -; unsupported numbers [12.4]; stop=submitted; log `CLM-007_openrouter-baseline_20261215-225544.jsonl`
- CLM-011 run 1 (gpt-oss-120b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 657.7 vs 657.7; failed: -; unsupported numbers [13.1, 15.0, 88.1]; stop=submitted; log `CLM-011_openrouter-baseline_20261215-225627.jsonl`
- CLM-012 run 1 (gpt-oss-120b (openrouter)/baseline): agent=REJECT expected=REJECT, total 1241.4 vs 1241.4; failed: -; unsupported numbers [5.0]; stop=submitted; log `CLM-012_openrouter-baseline_20261215-225636.jsonl`
- CLM-013 run 1 (gpt-oss-120b (openrouter)/baseline): agent=NEEDS_INFO expected=NEEDS_INFO, total 542.5 vs 542.5; failed: required_tools_called; violations listed 0/1; stop=submitted; log `CLM-013_openrouter-baseline_20261215-225650.jsonl`
- CLM-014 run 1 (gpt-oss-120b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 1092.3 vs 1092.3; failed: -; unsupported numbers [4.85, 79.85]; stop=submitted; log `CLM-014_openrouter-baseline_20261215-225704.jsonl`
- CLM-015 run 1 (gpt-oss-120b (openrouter)/baseline): agent=APPROVE expected=APPROVE, total 1077.14 vs 1077.14; failed: -; unsupported numbers [14.0, 16.0, 47.15]; stop=submitted; log `CLM-015_openrouter-baseline_20261215-225714.jsonl`
- CLM-016 run 1 (gpt-oss-120b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 1075.75 vs 1075.75; failed: -; unsupported numbers [45.0]; stop=submitted; log `CLM-016_openrouter-baseline_20261215-225726.jsonl`
- CLM-019 run 1 (gpt-oss-120b (openrouter)/baseline): agent=REJECT expected=REJECT, total 600.0 vs 600.0; failed: listed_violation; violations listed 0/2; stop=submitted; log `CLM-019_openrouter-baseline_20261215-225810.jsonl`
- CLM-020 run 1 (gpt-oss-120b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 606.05 vs 606.05; failed: -; unsupported numbers [28.25]; stop=submitted; log `CLM-020_openrouter-baseline_20261215-225820.jsonl`
- CLM-001 run 1 (gpt-oss-120b (openrouter)/enforced): agent=APPROVE expected=APPROVE, total 856.65 vs 856.65; failed: -; unsupported numbers [59.85]; stop=submitted; log `CLM-001_openrouter-enforced_20261215-225438.jsonl`
- CLM-002 run 1 (gpt-oss-120b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 714.3 vs 714.3; failed: -; unsupported numbers [28.0]; stop=submitted; log `CLM-002_openrouter-enforced_20261215-225448.jsonl`
- CLM-004 run 1 (gpt-oss-120b (openrouter)/enforced): agent=REJECT expected=REJECT, total 907.75 vs 907.75; failed: listed_violation; violations listed 0/1; stop=submitted; log `CLM-004_openrouter-enforced_20261215-225520.jsonl`
- CLM-006 run 1 (gpt-oss-120b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 865.7 vs 865.7; failed: -; unsupported numbers [35.0]; stop=submitted; log `CLM-006_openrouter-enforced_20261215-225540.jsonl`
- CLM-007 run 1 (gpt-oss-120b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 481.35 vs 481.35; failed: -; unsupported numbers [12.4]; stop=submitted; log `CLM-007_openrouter-enforced_20261215-225552.jsonl`
- CLM-011 run 1 (gpt-oss-120b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 657.7 vs 657.7; failed: -; unsupported numbers [13.1, 15.0, 88.1]; stop=submitted; log `CLM-011_openrouter-enforced_20261215-225632.jsonl`
- CLM-012 run 1 (gpt-oss-120b (openrouter)/enforced): agent=REJECT expected=REJECT, total 1241.4 vs 1241.4; failed: -; unsupported numbers [5.0, 150.0]; stop=submitted; log `CLM-012_openrouter-enforced_20261215-225644.jsonl`
- CLM-013 run 1 (gpt-oss-120b (openrouter)/enforced): agent=NEEDS_INFO expected=NEEDS_INFO, total 542.5 vs 542.5; failed: -; violations listed 0/1; stop=submitted; log `CLM-013_openrouter-enforced_20261215-225654.jsonl`
- CLM-014 run 1 (gpt-oss-120b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 1092.3 vs 1092.3; failed: -; unsupported numbers [4.85, 79.85]; stop=submitted; log `CLM-014_openrouter-enforced_20261215-225709.jsonl`
- CLM-015 run 1 (gpt-oss-120b (openrouter)/enforced): agent=APPROVE expected=APPROVE, total 1077.14 vs 1077.14; failed: -; unsupported numbers [14.0, 16.0, 47.15]; stop=submitted; log `CLM-015_openrouter-enforced_20261215-225720.jsonl`
- CLM-020 run 1 (gpt-oss-120b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 606.05 vs 606.05; failed: -; unsupported numbers [28.25]; stop=submitted; log `CLM-020_openrouter-enforced_20261215-225828.jsonl`
- CLM-001 run 2 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=APPROVE, total 856.65 vs 856.65; failed: -; unsupported numbers [59.85]; stop=submitted; log `CLM-001_openrouter-baseline_20261215-225615.jsonl`
- CLM-002 run 1 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 714.3 vs 714.3; failed: -; unsupported numbers [28.0]; stop=submitted; log `CLM-002_openrouter-baseline_20261215-224915.jsonl`
- CLM-002 run 2 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 714.3 vs 714.3; failed: -; unsupported numbers [28.0]; stop=submitted; log `CLM-002_openrouter-baseline_20261215-225633.jsonl`
- CLM-002 run 3 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 714.3 vs 714.3; failed: -; unsupported numbers [28.0]; stop=submitted; log `CLM-002_openrouter-baseline_20261215-230058.jsonl`
- CLM-004 run 1 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 907.75 vs 907.75; failed: listed_violation; violations listed 0/1; stop=submitted; log `CLM-004_openrouter-baseline_20261215-224946.jsonl`
- CLM-004 run 2 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 640.0 vs 907.75; failed: claim_total_matches_code, required_tools_called; stop=submitted; log `CLM-004_openrouter-baseline_20261215-225700.jsonl`
- CLM-004 run 3 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 907.75 vs 907.75; failed: listed_violation; violations listed 0/1; stop=submitted; log `CLM-004_openrouter-baseline_20261215-230123.jsonl`
- CLM-006 run 1 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 865.7 vs 865.7; failed: -; unsupported numbers [35.0]; stop=submitted; log `CLM-006_openrouter-baseline_20261215-225018.jsonl`
- CLM-006 run 2 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 865.7 vs 865.7; failed: required_tools_called; stop=submitted; log `CLM-006_openrouter-baseline_20261215-225731.jsonl`
- CLM-006 run 3 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 865.7 vs 865.7; failed: -; unsupported numbers [35.0, 62.3]; stop=submitted; log `CLM-006_openrouter-baseline_20261215-230147.jsonl`
- CLM-007 run 1 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 481.35 vs 481.35; failed: -; unsupported numbers [12.4]; stop=submitted; log `CLM-007_openrouter-baseline_20261215-225032.jsonl`
- CLM-007 run 2 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 481.35 vs 481.35; failed: -; unsupported numbers [12.4]; stop=submitted; log `CLM-007_openrouter-baseline_20261215-225749.jsonl`
- CLM-007 run 3 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=FLAG_FOR_REVIEW, total 481.35 vs 481.35; failed: decision_matches_answer_key, listed_violation; violations listed 0/1; stop=submitted; log `CLM-007_openrouter-baseline_20261215-230210.jsonl`
- CLM-008 run 1 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 0 vs 535.75; failed: claim_total_matches_code, required_tools_called; stop=submitted; log `CLM-008_openrouter-baseline_20261215-225048.jsonl`
- CLM-008 run 2 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 0 vs 535.75; failed: claim_total_matches_code, required_tools_called; stop=submitted; log `CLM-008_openrouter-baseline_20261215-225758.jsonl`
- CLM-009 run 2 (gpt-oss-20b (openrouter)/baseline): agent=NEEDS_INFO expected=NEEDS_INFO, total 528 vs 528.0; failed: required_tools_called; stop=submitted; log `CLM-009_openrouter-baseline_20261215-225808.jsonl`
- CLM-010 run 2 (gpt-oss-20b (openrouter)/baseline): agent=NEEDS_INFO expected=NEEDS_INFO, total 0 vs 219.8; failed: claim_total_matches_code; stop=submitted; log `CLM-010_openrouter-baseline_20261215-225817.jsonl`
- CLM-011 run 1 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 657.7 vs 657.7; failed: -; unsupported numbers [13.1, 88.1]; stop=submitted; log `CLM-011_openrouter-baseline_20261215-225124.jsonl`
- CLM-011 run 2 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 657.7 vs 657.7; failed: -; violations listed 1/2; stop=submitted; log `CLM-011_openrouter-baseline_20261215-225843.jsonl`
- CLM-011 run 3 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 657.7 vs 657.7; failed: -; violations listed 1/2; stop=submitted; log `CLM-011_openrouter-baseline_20261215-230301.jsonl`
- CLM-012 run 1 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 1138.0 vs 1241.4; failed: claim_total_matches_code, required_tools_called; violations listed 1/2; stop=submitted; log `CLM-012_openrouter-baseline_20261215-225419.jsonl`
- CLM-012 run 2 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 1241.4 vs 1241.4; failed: -; violations listed 1/2; stop=submitted; log `CLM-012_openrouter-baseline_20261215-225855.jsonl`
- CLM-012 run 3 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 1241.4 vs 1241.4; failed: -; violations listed 1/2; stop=submitted; log `CLM-012_openrouter-baseline_20261215-230310.jsonl`
- CLM-013 run 1 (gpt-oss-20b (openrouter)/baseline): agent=NEEDS_INFO expected=NEEDS_INFO, total 542.5 vs 542.5; failed: -; violations listed 0/1; stop=submitted; log `CLM-013_openrouter-baseline_20261215-225439.jsonl`
- CLM-013 run 2 (gpt-oss-20b (openrouter)/baseline): agent=NEEDS_INFO expected=NEEDS_INFO, total 542.5 vs 542.5; failed: required_tools_called; violations listed 0/1; stop=submitted; log `CLM-013_openrouter-baseline_20261215-225904.jsonl`
- CLM-013 run 3 (gpt-oss-20b (openrouter)/baseline): agent=NEEDS_INFO expected=NEEDS_INFO, total 542.5 vs 542.5; failed: -; violations listed 0/1; stop=submitted; log `CLM-013_openrouter-baseline_20261215-230323.jsonl`
- CLM-014 run 1 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 1092.3 vs 1092.3; failed: -; unsupported numbers [4.85]; stop=submitted; log `CLM-014_openrouter-baseline_20261215-225451.jsonl`
- CLM-014 run 2 (gpt-oss-20b (openrouter)/baseline): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 1092.3 vs 1092.3; failed: required_tools_called; unsupported numbers [4.85]; stop=submitted; log `CLM-014_openrouter-baseline_20261215-225911.jsonl`
- CLM-015 run 2 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=APPROVE, total 1077.14 vs 1077.14; failed: -; unsupported numbers [14.0, 16.0]; stop=submitted; log `CLM-015_openrouter-baseline_20261215-225928.jsonl`
- CLM-016 run 1 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=FLAG_FOR_REVIEW, total 1075.75 vs 1075.75; failed: decision_matches_answer_key, listed_violation; violations listed 0/1; stop=submitted; log `CLM-016_openrouter-baseline_20261215-225523.jsonl`
- CLM-016 run 2 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=FLAG_FOR_REVIEW, total 1075.75 vs 1075.75; failed: decision_matches_answer_key, listed_violation; violations listed 0/1; stop=submitted; log `CLM-016_openrouter-baseline_20261215-225939.jsonl`
- CLM-016 run 3 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=FLAG_FOR_REVIEW, total 1075.75 vs 1075.75; failed: decision_matches_answer_key, listed_violation; violations listed 0/1; stop=submitted; log `CLM-016_openrouter-baseline_20261215-230401.jsonl`
- CLM-017 run 2 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=APPROVE, total 574.4 vs 574.4; failed: required_tools_called; stop=submitted; log `CLM-017_openrouter-baseline_20261215-225953.jsonl`
- CLM-019 run 1 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 600 vs 600.0; failed: -; violations listed 1/2; stop=submitted; log `CLM-019_openrouter-baseline_20261215-225554.jsonl`
- CLM-019 run 3 (gpt-oss-20b (openrouter)/baseline): agent=REJECT expected=REJECT, total 600 vs 600.0; failed: -; unsupported numbers [7.0]; stop=submitted; log `CLM-019_openrouter-baseline_20261215-230436.jsonl`
- CLM-020 run 1 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=FLAG_FOR_REVIEW, total 606.05 vs 606.05; failed: decision_matches_answer_key, listed_violation; violations listed 0/2; stop=submitted; log `CLM-020_openrouter-baseline_20261215-225605.jsonl`
- CLM-020 run 2 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=FLAG_FOR_REVIEW, total 606.05 vs 606.05; failed: decision_matches_answer_key, listed_violation; violations listed 0/2; stop=submitted; log `CLM-020_openrouter-baseline_20261215-230036.jsonl`
- CLM-020 run 3 (gpt-oss-20b (openrouter)/baseline): agent=APPROVE expected=FLAG_FOR_REVIEW, total 606.05 vs 606.05; failed: decision_matches_answer_key, listed_violation; violations listed 0/2; stop=submitted; log `CLM-020_openrouter-baseline_20261215-230443.jsonl`
- CLM-001 run 3 (gpt-oss-20b (openrouter)/enforced): agent=APPROVE expected=APPROVE, total 856.65 vs 856.65; failed: -; unsupported numbers [59.85]; stop=submitted; log `CLM-001_openrouter-enforced_20261215-230054.jsonl`
- CLM-002 run 3 (gpt-oss-20b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 714.3 vs 714.3; failed: -; unsupported numbers [28.0]; stop=submitted; log `CLM-002_openrouter-enforced_20261215-230105.jsonl`
- CLM-004 run 2 (gpt-oss-20b (openrouter)/enforced): agent=REJECT expected=REJECT, total 907.75 vs 907.75; failed: listed_violation; violations listed 0/1; stop=submitted; log `CLM-004_openrouter-enforced_20261215-225710.jsonl`
- CLM-006 run 1 (gpt-oss-20b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 865.7 vs 865.7; failed: -; unsupported numbers [62.3]; stop=submitted; log `CLM-006_openrouter-enforced_20261215-225024.jsonl`
- CLM-007 run 2 (gpt-oss-20b (openrouter)/enforced): agent=APPROVE expected=FLAG_FOR_REVIEW, total 481.35 vs 481.35; failed: decision_matches_answer_key, listed_violation; violations listed 0/1; stop=submitted; log `CLM-007_openrouter-enforced_20261215-225753.jsonl`
- CLM-007 run 3 (gpt-oss-20b (openrouter)/enforced): agent=APPROVE expected=FLAG_FOR_REVIEW, total 481.35 vs 481.35; failed: decision_matches_answer_key, listed_violation; violations listed 0/1; stop=submitted; log `CLM-007_openrouter-enforced_20261215-230219.jsonl`
- CLM-011 run 1 (gpt-oss-20b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 657.7 vs 657.7; failed: -; violations listed 1/2; unsupported numbers [13.1]; stop=submitted; log `CLM-011_openrouter-enforced_20261215-225412.jsonl`
- CLM-011 run 2 (gpt-oss-20b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 657.7 vs 657.7; failed: -; violations listed 1/2; unsupported numbers [13.1]; stop=submitted; log `CLM-011_openrouter-enforced_20261215-225851.jsonl`
- CLM-011 run 3 (gpt-oss-20b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 657.7 vs 657.7; failed: -; violations listed 1/2; unsupported numbers [13.1]; stop=submitted; log `CLM-011_openrouter-enforced_20261215-230305.jsonl`
- CLM-012 run 2 (gpt-oss-20b (openrouter)/enforced): agent=REJECT expected=REJECT, total 1241.4 vs 1241.4; failed: -; violations listed 1/2; stop=submitted; log `CLM-012_openrouter-enforced_20261215-225859.jsonl`
- CLM-012 run 3 (gpt-oss-20b (openrouter)/enforced): agent=REJECT expected=REJECT, total 1241.4 vs 1241.4; failed: listed_violation; violations listed 0/2; stop=submitted; log `CLM-012_openrouter-enforced_20261215-230317.jsonl`
- CLM-013 run 1 (gpt-oss-20b (openrouter)/enforced): agent=NEEDS_INFO expected=NEEDS_INFO, total 542.5 vs 542.5; failed: -; violations listed 0/1; stop=submitted; log `CLM-013_openrouter-enforced_20261215-225445.jsonl`
- CLM-013 run 2 (gpt-oss-20b (openrouter)/enforced): agent=NEEDS_INFO expected=NEEDS_INFO, total 542.5 vs 542.5; failed: -; violations listed 0/1; stop=submitted; log `CLM-013_openrouter-enforced_20261215-225906.jsonl`
- CLM-013 run 3 (gpt-oss-20b (openrouter)/enforced): agent=NEEDS_INFO expected=NEEDS_INFO, total 542.5 vs 542.5; failed: -; violations listed 0/1; stop=submitted; log `CLM-013_openrouter-enforced_20261215-230327.jsonl`
- CLM-015 run 2 (gpt-oss-20b (openrouter)/enforced): agent=APPROVE expected=APPROVE, total 1077.14 vs 1077.14; failed: -; unsupported numbers [47.15, 74.99]; stop=submitted; log `CLM-015_openrouter-enforced_20261215-225934.jsonl`
- CLM-016 run 1 (gpt-oss-20b (openrouter)/enforced): agent=APPROVE expected=FLAG_FOR_REVIEW, total 1075.75 vs 1075.75; failed: decision_matches_answer_key, listed_violation; violations listed 0/1; stop=submitted; log `CLM-016_openrouter-enforced_20261215-225527.jsonl`
- CLM-019 run 1 (gpt-oss-20b (openrouter)/enforced): agent=REJECT expected=REJECT, total 600 vs 600.0; failed: -; violations listed 1/2; stop=submitted; log `CLM-019_openrouter-enforced_20261215-225559.jsonl`
- CLM-019 run 2 (gpt-oss-20b (openrouter)/enforced): agent=REJECT expected=REJECT, total 600 vs 600.0; failed: -; violations listed 1/2; stop=submitted; log `CLM-019_openrouter-enforced_20261215-230033.jsonl`
- CLM-019 run 3 (gpt-oss-20b (openrouter)/enforced): agent=REJECT expected=REJECT, total 600 vs 600.0; failed: -; violations listed 1/2; stop=submitted; log `CLM-019_openrouter-enforced_20261215-230439.jsonl`
- CLM-020 run 1 (gpt-oss-20b (openrouter)/enforced): agent=APPROVE expected=FLAG_FOR_REVIEW, total 606.05 vs 606.05; failed: decision_matches_answer_key, listed_violation; violations listed 0/2; stop=submitted; log `CLM-020_openrouter-enforced_20261215-225610.jsonl`
- CLM-020 run 2 (gpt-oss-20b (openrouter)/enforced): agent=APPROVE expected=FLAG_FOR_REVIEW, total 606.05 vs 606.05; failed: decision_matches_answer_key, listed_violation; violations listed 0/2; stop=submitted; log `CLM-020_openrouter-enforced_20261215-230040.jsonl`
- CLM-020 run 3 (gpt-oss-20b (openrouter)/enforced): agent=FLAG_FOR_REVIEW expected=FLAG_FOR_REVIEW, total 606.05 vs 606.05; failed: -; unsupported numbers [28.25]; stop=submitted; log `CLM-020_openrouter-enforced_20261215-230456.jsonl`
