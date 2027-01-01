# Rockwell Hardness Tester Digital Twin (EQ-004)

EEE 301/351 major project (Obafemi Awolowo University) — digital twin of a
**Rockwell hardness tester**, individual work package:
**depth-based hardness cycle** (equipment team EQ-004, Materials
characterization). Student: Precious Adebayo Akinloye (CSE/2023/016).

## What it models

One Rockwell C-scale test cycle as a state sequence:

1. **Preload** — 10 kgf applied with a diamond cone indenter; datum set.
2. **Major load** — load raised to 150 kgf total, held (dwell/creep).
3. **Recovery** — major load removed, back to preload; elastic depth
   recovers, residual (plastic) depth remains.
4. **Readout** — hardness from residual depth:
   `HRC = 100 - residual_depth_mm / 0.002`.

The depth sensor model includes **linear drift + Gaussian noise**, with a
joint least-squares drift estimation
(Day 3; calibrated-rate correction kept for comparison). Quantitative outputs: hardness reading versus
reference depth, and cycle repeatability over repeated runs.

## How to run

MATLAB (or GNU Octave — the code is MATLAB-compatible `.m`):

```matlab
cd src
run_core        % scripted cycle; opts struct at the top
operator_gui    % virtual operator panel: controls + live readouts
test_rockwell   % numeric checks
```

Python mirror (identical maths, used for cross-checks and proof plots):

```bash
python3 python/run_core.py
```

Outputs land in `results/`: timestamped telemetry CSV
(`telemetry_core.csv`), cycle plots, hardness-vs-depth plot, and the
Day 1 proof dashboard.

## Day 1 core result (23 Dec 2026)

- Reference specimen 45 HRC → readout **45.05 HRC** in GNU Octave
  (error +0.05 HRC) and **44.98 HRC** in the Python mirror, with sensor
  drift + noise active and corrected.
- Residual depth 0.1099 mm (Octave run in `results/telemetry_core.csv`).
- Repeatability preview over 20 cycles: std 0.53 HRC (Octave) /
  0.36 HRC (Python).
- Noiseless check: 20/45/60 HRC specimens recovered exactly
  (`src/test_rockwell.m`).

![Day 1 proof dashboard](results/day1_proof_dashboard.png)

## Assumptions and limitations

- Specimen behaviour is a **clearly labelled synthetic benchmark**: the
  residual depth is derived from the reference hardness by the standard
  Rockwell C relation. No real reference-block data is claimed.
- Elastic recovery (0.040 mm), preload datum depth (0.020 mm) and dwell
  creep (0.002 mm) are fixed model parameters, not measured values.
- Load/depth ramps use smoothstep profiles; indenter geometry beyond
  the C-scale relation and material strain-hardening are not yet
  modelled. Frame compliance + temperature are modelled from Day 9:
  pure compliance biases the Day 3 estimator (+0.79 HRC at
  0.1 um/kgf, preload-ramp leak) and is absorbed exactly by the
  extended estimator's datum-shape basis; frame hysteresis is
  unidentifiable in a single cycle (cr = ce + hyst) and remains as a
  constant offset only block calibration can absorb; an exponential
  thermal transient (0.5 K, tau 6 s) leaks +0.48 HRC past the linear
  drift fit and is removed by the extended thermal basis, at a sigma
  cost 0.114 -> 0.160 HRC. Compliance/thermal magnitudes are labelled
  assumptions, not measured machine values.
- Every cycle is screened for faults (Day 4): overload vs ±1% force
  tolerance, stuck sensor, slip by residual-pattern matched filter.
  Flagged cycles are invalid and the reading withheld. Weak corners:
  0.5 µm slip detection 74%, 1 µm slip during recovery 71%, nominal
  false-invalid 1.15%. Overload depth scaling and stuck-ADC models
  are synthetic.
- Repeatability (Day 5) is graded ISO 6508-style on synthetic blocks:
  5-group range + bias pass 100% at 25/45/62 HRC, but bias ≈ 0 is
  partly by construction (estimator matches generator, std set by
  assumed 0.3 µm noise) — statistics validated, not physical accuracy.
  Group range grows with group size (0.26/0.42/0.57 HRC at n=5/20/100);
  ranges are only comparable at equal n.
- Drift is estimated from the signal by joint least squares (Day 3);
  if the drift rate were known exactly, calibrated correction would
  still be slightly more accurate (RMSE 0.040 vs 0.115 HRC nominal).
  A 1 µm step slip is only partly detected (bias −0.47 HRC).
- Validation sweep (Day 6) is synthetic with chosen mismatch
  magnitudes (cone +1% depth, sensor gain +0.5%, 4 µm viscoelastic
  tail): it proves the error structure — parameterised effects are
  absorbed, proportional errors grow at the soft end, a constant
  unmodelled offset (−1.49 HRC tail) is invisible to repeatability
  — not physical accuracy. Calibration transfers certified-block
  error (up to 0.38 HRC residual for ±0.3 HRC block errors).
- Adaptive selection (Day 10) sits in a transition for small thermal
  transients (0.05–0.25 K): selection rate 2–27%, RMSE 0.13–0.25 HRC —
  better than either fixed choice on a mixed population, worse than an
  oracle that knew the machine state. BIC/AIC alternatives measured and
  rejected on pre-stated criteria.
- Developed/tested with GNU Octave + Python cross-check; the `.m` code is
  written to run unchanged in MATLAB. No real MATLAB licence was used.

## Report system (automated daily)

Three layers, templates in `docs/report-templates/`:
1. **Daily LinkedIn report** — hook, context, method/delta, evidence with
   numbers + proof image, honest limitation, next step, GitHub link,
   reader question, hashtags.
2. **Weekly lab notebook** (`docs/reports/week-XX.md`) — quantitative
   abstract, theory, method/boundaries, acceptance criteria stated before
   results, results with units/uncertainty, discussion, conclusion,
   appendix links. Daily metrics auto-filled from telemetry by
   `python/generate_report.py`.
3. **Final formal lab report** — title page, theory, architecture,
   scenarios, sample calculation, validation vs synthetic benchmark,
   limitations/safety, nomenclature, references, appendices.

Principles: grade the outcome/state not the claim, acceptance criteria
before results, multiple trials for stochastic claims, failure modes and
limitations stated plainly, everything quantified, delta since last
report, reproducible method + raw data links.

## Roadmap (daily stages)

1. ✅ Core cycle model, sensor drift/noise, telemetry, plots, tests
2. ✅ Virtual operator GUI controls and live readouts (Day 2, 24 Dec 2026: `src/operator_gui.m`, equipment schematic, HRC withheld until readout hold, 200 parallel trials mean 45.05 / std 0.42 HRC, proof `results/day2_operator_proof.png` + `results/day2_operator_cycle.gif`)
3. ✅ Drift estimation from signal + disturbance scenarios (Day 3, 25 Dec 2026: `src/estimate_drift.m` joint least-squares, unknown-drift HRC RMSE 0.112 vs 0.627 calibrated, 2,000 trials × 7 scenarios, proof `results/day3_drift_proof.png`)
4. ✅ Fault scenarios and fault flags (Day 4, 26 Dec 2026: `src/detect_faults.m` overload/stuck/slip flags + disturbance warning, slip 1 µm detection 100% over 2,000 trials, nominal false-invalid 1.15%, proof `results/day4_fault_proof.png`)
5. ✅ Repeatability statistics over many cycles (Day 5, 27 Dec 2026: `src/repeatability_stats.m` ISO 6508-style 5-group range + bias, 10,000 cycles/block at 25/45/62 HRC, 45 HRC bias −0.0007 / std 0.113 / mean range 0.262 vs ISO limit 1.1 HRC, contaminated RMSE 6.51 → 0.113 HRC valid-only, proof `results/day5_repeatability_proof.png`)
6. ✅ Synthetic-benchmark validation sweep (Day 6, 28 Dec 2026: `src/validation_sweep.m` + `src/validate_reading.m` range flags/two-point calibration, 110,000 cycles over 20–70 HRC, nominal slope 1.00001, cone +1% bias −0.79 HRC at 20 HRC cut to 0.007 by bracketing-block calibration, proof `results/day6_validation_proof.png`)
7. ✅ Milestone demo + final formal lab report package (Day 7, 29 Dec 2026: `python/milestone_demo.py` 18 s three-act demo from recorded telemetry, `docs/final-report.md/.docx/.pdf`, uncertainty budget U(k=2)=0.41 HRC, proof `results/day7_demo_proof.png`)
8. ✅ Guard-banded range decision (Day 8, 30 Dec 2026: ILAC-G8 three-zone CONFIRMED_IN/BORDERLINE_RETEST/CONFIRMED_OUT in `src/validate_reading.m`, false accept at true 19.9 HRC 32.0% -> 2.3% over 920,000 sessions, proof `results/day8_guardband_proof.png`)
9. ✅ Frame compliance + temperature (Day 9, 31 Dec 2026: compliance/thermal bias +0.79/+0.48 HRC removed by extended estimator, hysteresis unidentifiable in one cycle, proof `results/day9_frame_thermal_proof.png`)
10. ✅ Adaptive estimator selection + submission polish (Day 10, 1 Jan 2027: F-test alpha=0.01 chooses Day 3 vs extended per cycle — nominal RMSE 0.118 vs 0.162 always-extended, thermal bias +0.015, mixed-population RMSE 0.169 beats both fixed; GUI estimator toggle Auto/Day 3/Extended; final report folded Days 8–10, conditional U(k=2) 0.42 nominal / 0.52 thermal-present; proof `results/day10_adaptive_proof.png`)
