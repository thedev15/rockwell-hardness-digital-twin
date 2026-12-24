# LinkedIn Day 2 episode (24 Dec 2026) — EQ-004

My digital twin refused to tell me the hardness. That was the point.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. For EEE 301/351, my lecturer Pipeloluwa Olayiwola assigned me EQ-004: a digital twin of a Rockwell hardness tester, the depth-based hardness cycle.

Day 1 was maths in a script. Nobody can learn a machine from that. So Day 2, I built the operator panel: controls for specimen hardness, preload, major load, sensor drift and noise — and live readouts for state, load, depth and datum, with the equipment itself on screen: frame, load train, diamond cone, specimen, anvil.

The tension: a real Rockwell tester shows no hardness number until the major load is removed and the depth settles under preload. If my twin showed HRC early, it would teach the wrong discipline. So it withholds the number until the readout hold — and I tested that it stays silent through the first five states.

Evidence: final readout 44.98 HRC against a 45 HRC synthetic reference (error −0.02), residual depth 0.1100 mm. And instead of 20 serial trials, I ran 200 in parallel: mean 45.05 HRC, std 0.42 HRC. A distribution, not a single lucky number.

Why it matters beyond my grade: across Africa, students queue for time on too few working instruments. A twin-first lab lets every student practise the full cycle — datum, dwell, readout discipline — before touching the real machine. That is capability we can build now, starting here in Nigeria.

Honest limit: the specimen is a clearly labelled synthetic benchmark, and the indenter travel in the visual is exaggerated ×70 so you can see it. Next episode: estimating sensor drift from the signal itself instead of assuming I know it.

Engineers who work with instruments: when you train a new operator, what do you make them watch — the load, the depth, or the clock?

Code, telemetry and trials are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 2 commit https://github.com/thedev15/rockwell-hardness-digital-twin/commit/16d531602b6fbcfc85b94d19f461a940eb37f60c · 200-trial data: results/operator_trials.csv · daily report: docs/reports/day-2026-12-24.md
