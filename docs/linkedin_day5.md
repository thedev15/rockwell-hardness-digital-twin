# LinkedIn Day 5 episode (27 Dec 2026) — EQ-004

One hardness reading proves almost nothing. Today I graded my twin the way real machines are graded — and found two ways repeatability numbers quietly lie.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. For EEE 301/351, my lecturer Pipeloluwa Olayiwola assigned me EQ-004: a digital twin of a Rockwell hardness tester, the depth-based hardness cycle.

Real verification (ISO 6508 / ASTM E18) does not trust single readings: five indentations on a reference block, repeatability is the range of the five, bias is the mean minus the certified value. So I ran 10,000 cycles on each of three synthetic blocks — 25, 45 and 62 HRC, the three ranges the standard uses — with unknown sensor drift on every cycle.

Evidence: at 45 HRC, bias −0.0007 HRC, standard deviation 0.113 HRC, mean five-reading range 0.26 HRC against the ISO limit of 1.1. Every group passed at all three hardness levels. Then I poisoned the population: 10% of cycles faulty — sensor slips, overloads, a frozen sensor. Reporting everything gave RMSE 6.51 HRC. Reporting only cycles that passed yesterday's fault flags: 0.113 HRC. The flags are not decoration; they are the difference between a defensible report and a confident wrong one.

Honest limits, because they matter: bias near zero is partly built in — my synthetic specimen obeys the exact depth relation, so this validates the statistics, not a physical machine. And two traps are now measured: the range grows with group size (0.26 at n=5, 0.57 at n=100, same readings — a range without its n is meaningless), and a 20-cycle repeatability estimate can be ±25% off, which is exactly the preview I reported on Day 1.

Why it matters beyond my grade: a lab in Africa does not just need hardness numbers, it needs readings it can defend to a customer. Range + bias, reported the standard's way, with rejected cycles counted and explained, is that evidence — and we can build that discipline into software now, starting here in Nigeria. A pilot is one reference block and five indentations.

Tomorrow: a validation sweep across the full hardness range, to see where the twin's error budget grows.

Engineers who verify instruments: do you report the range, the standard deviation, or both — and have you ever been misled by one of them?

Code, trials and reports are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 5 commit https://github.com/thedev15/rockwell-hardness-digital-twin/commit/d5ee496e36fb00d5c3ee6b3fdb361abe34f7c29a · 50,000-cycle data: results/repeatability_trials.csv · daily report: docs/reports/day-2026-12-27.md · proof: results/day5_repeatability_proof.png

Posted: https://www.linkedin.com/feed/update/urn:li:activity:7543028875153285120/ (proof attached, first comment with commit/data links; lecturer named, not tagged. Note: LinkedIn collapsed blank lines between paragraphs; wording exact.)
