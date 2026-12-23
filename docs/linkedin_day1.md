# Day 1 LinkedIn report — Rockwell digital twin (23 Dec 2026)
# Layer 1 format: hook -> context -> method/delta -> evidence -> limitation
# -> next step -> GitHub link -> question -> hashtags. Proof image attached:
# results/day1_proof_dashboard.png

45 HRC reference specimen. 44.98 HRC readout. Day 1 core of my digital twin works.

I'm building a digital twin of a Rockwell hardness tester for EEE 301/351 (EQ-004, depth-based hardness cycle) — the machine that presses a diamond cone into metal and reads hardness from how deep it sinks.

Today I built the working core in MATLAB-compatible code: the full state sequence, 10 kgf preload → 150 kgf major load → dwell → recovery, with a depth-sensor model that includes drift and noise, plus drift correction.

Evidence: residual depth 0.1100 mm, readout within 0.05 HRC of the 45 HRC reference across Octave and Python runs, repeatability std 0.36–0.53 HRC over 20 cycles, and noiseless 20/45/60 HRC specimens recovered exactly. Timestamped telemetry and plots are in the repo.

Honest limitation: the specimen is a clearly labelled synthetic benchmark, and drift correction currently uses the calibrated rate — estimating drift from the signal itself is a later stage.

Next: virtual operator controls with live readouts.

Code + telemetry (public, updated daily): https://github.com/thedev15/rockwell-hardness-digital-twin

For those who have built instrument twins: how do you estimate sensor drift when you can't trust the calibration?

#EEE301 #DigitalTwin #MaterialsScience #Engineering
