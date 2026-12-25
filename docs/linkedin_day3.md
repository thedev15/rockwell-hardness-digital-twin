# LinkedIn Day 3 episode (25 Dec 2026) — EQ-004

My twin was cheating. It corrected sensor drift by subtracting the exact drift rate — a number a real machine never tells you.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. For EEE 301/351, my lecturer Pipeloluwa Olayiwola assigned me EQ-004: a digital twin of a Rockwell hardness tester, the depth-based hardness cycle.

Day 3, I removed the cheat. The twin now has to estimate the drift from the signal itself. My first idea was the obvious one: measure the slope while the preload holds the depth still. It failed badly — 2 seconds of noisy signal cannot measure a drift that small, and the "correction" made readings worse (error RMSE 0.58 HRC).

So I used the whole 18-second cycle instead: one joint least-squares fit that estimates residual depth, elastic recovery, creep, drift and sensor offset together. Then I attacked it: unknown drift, thermal drift, vibration, a specimen 30% more elastic than the model, a sudden 1 µm slip. 2,000 trials per scenario.

Evidence: with unknown drift, error RMSE fell from 0.63 HRC (old method) to 0.11 HRC. One failure I kept in the record: my first fit trusted the specimen parameters, and a +30% elastic mismatch threw the reading off by 11 HRC. Estimating those too fixed it.

Why it matters beyond my grade: labs across Africa run instruments between calibrations with no budget to replace them. A twin that estimates its own drift — and shows evidence when readings stop being trustworthy — is capability we can build now, starting here in Nigeria. A small pilot with one QC lab would prove whether flagged-drift cycles match reference-block checks.

Honest limit: the specimen is a clearly labelled synthetic benchmark, and a sudden slip still partly hides from the fit. That is tomorrow's episode: fault flags.

Engineers who work with instruments: do you trust a reading more when the machine reports its own uncertainty, or does that just make operators nervous?

Code, trials and reports are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 3 commit https://github.com/thedev15/rockwell-hardness-digital-twin/commit/aa876cd956bb336b7b58ac599984dd9cb2b5fc00 · 14,000-trial data: results/drift_trials.csv · daily report: docs/reports/day-2026-12-25.md

Posted: https://www.linkedin.com/feed/update/urn:li:activity:7542305803056279552/
