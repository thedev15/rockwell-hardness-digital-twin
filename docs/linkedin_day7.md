# LinkedIn Day 7 episode (29 Dec 2026) — EQ-004 milestone

Seven days ago this was an allocation row with my matric number on it. Today it is a working digital twin with a demo, a formal lab report, and one number I can defend: U = 0.41 HRC.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. For EEE 301/351, my lecturer Pipeloluwa Olayiwola — University Lecturer at OAU, PhD in Electronic Materials and Devices — assigned me EQ-004: a digital twin of a Rockwell hardness tester, the depth-based hardness cycle. This is the Day 7 milestone.

The demo (attached) runs the whole twin end to end in 18 seconds, rendered from recorded telemetry: Act 1, a nominal cycle — preload 10 kgf, major load 150 kgf, dwell, recovery — with the hardness number withheld until the readout hold, then 45.05 HRC against a 45 synthetic reference. Act 2, I inject a 1-micrometre slip mid-cycle: the twin flags it INVALID and refuses to report a number, because a flagged cycle re-tested is worth more than a wrong number averaged in. Act 3, the 110,000-cycle validation sweep across 20–70 HRC, where two-point calibration against reference blocks cuts worst bias from 0.79 to 0.007 HRC.

Today's real work was the uncertainty budget. Combining repeatability (0.113 HRC), nominal bias, cone error after calibration, and calibration-block certificate uncertainty in quadrature: combined standard uncertainty 0.21 HRC, expanded U(k=2) = 0.41 HRC — 28% of the ISO ±1.5 HRC bias limit. And the dominant term is not my sensor. It is the reference blocks' own certificate uncertainty. The reference limits the measurement, not the instrument — so a small lab's next accuracy spending belongs on better blocks, not a new machine. That is the pilot this twin demonstrates for labs across Africa, starting in Nigeria: defensible numbers as a workflow, before hardware.

Honest limits, as always: the benchmark is synthetic, the demo is rendered from telemetry rather than a MATLAB screen capture, and an uncertainty budget only covers effects you have thought of — yesterday's unmodelled recovery tail (−1.49 HRC) would dwarf my U. The full formal lab report is now in the repo.

I'm open to learning from engineers and researchers working on materials, instruments, semiconductors or digital twins. What dominates your uncertainty budget — the instrument, or the reference?

Code, demo, report and data are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 7 commit + demo/report links (filled after push).

Posted: https://www.linkedin.com/feed/update/urn:li:activity:7543754666988191744/ (video demo attached and processed, lecturer tagged on milestone, first comment with commit 0bdc278/report links). Checks 29 Dec: Day 6 369 impressions/8 reactions/3 comments — LECTURER Pipeloluwa Olayiwola commented "where did you get the data to test with" (~22h before check), already liked + replied to (synthetic benchmark explained) before this run; no further reply sent. Day 1 473/11/3, no new comments. Engagement: liked + specific comments on 3 posts (Daniel Borcherding, Antonio Di Buono, Ashish Kumar).
