# Digital Twin of a Rockwell Hardness Tester — Depth-Based Hardness Cycle (EQ-004)

**Student:** Precious Adebayo Akinloye (CSE/2023/016), 300-level Computer
Engineering, Obafemi Awolowo University
**Course:** EEE 301/351 (Materials characterisation, equipment team EQ-004)
**Lecturer:** Pipeloluwa Olayiwola, University Lecturer, OAU (PhD Electronic
Materials and Devices; microelectronics/VLSI/nanoelectronics)
**Date:** 1 January 2027 (Day 10 submission-package update; daily reports 23 Dec 2026–1 Jan 2027)
**Code and data:** https://github.com/thedev15/rockwell-hardness-digital-twin

## Abstract (quantitative)

A MATLAB-compatible digital twin of the Rockwell C-scale (HRC) hardness
cycle was built and validated against a clearly labelled synthetic
benchmark. The twin implements the full state sequence (preload 10 kgf,
major load 150 kgf total, dwell/creep, recovery, readout hold), a depth
sensor model with linear drift and Gaussian noise (sigma = 0.3 um), joint
least-squares drift estimation, operator controls/readouts that withhold
HRC until the readout hold, fault flags (overload, stuck sensor, slip,
disturbance), ISO 6508-style repeatability statistics, and a 20–70 HRC
validation sweep with injected model mismatches. Headline results: nominal
45 HRC specimen read 45.05 HRC (Octave telemetry) / 44.98 HRC (Python
mirror); unknown-drift RMSE 0.112 HRC vs 0.684 HRC uncorrected (5.6x
better than calibrated-rate correction); 1 um slip, stuck sensor and
overload detected at 100% over 2,000 trials each; 5-indentation group
range at 45 HRC mean 0.262 HRC, p95 0.429 HRC vs ISO limit 1.1 HRC, group
pass rate 100%; 110,000-cycle sweep linearity slope 1.00001, max |bias|
0.003 HRC nominal, but a +1% cone-geometry depth error biases −0.79 HRC
at 20 HRC (53% of the ISO ±1.5 HRC bias budget) and an unmodelled 4 um
viscoelastic recovery tail biases −1.49 HRC at every level; two-point
bracketing calibration (25/65 HRC blocks) cuts worst bias 0.79 → 0.007
HRC. Combined standard uncertainty 0.21 HRC, expanded U(k=2) = 0.41 HRC
(28% of the ISO bias limit), dominated by calibration-block certificate
uncertainty. Days 8–10 added: an ILAC-G8 guard-banded range decision
(false acceptance at true 19.9 HRC 32.0% -> 2.3% over 920,000 sessions);
frame-compliance and temperature modelling (compliance bias +0.79 HRC at
0.1 um/kgf and thermal-transient bias +0.48 HRC at 0.5 K, both removed by
an extended estimator at a +41% sigma cost; frame hysteresis proven
unidentifiable in one cycle); and adaptive F-test estimator selection
that keeps nominal RMSE at 0.118 HRC (vs 0.162 always-extended) while
cutting thermal bias to +0.015 HRC, beating both fixed estimators on a
mixed population (RMSE 0.169 vs 0.398 / 0.175). Conditional expanded
uncertainty U(k=2) = 0.42 HRC nominal, 0.52 HRC with a 0.5 K thermal
transient present. All reference data are synthetic; no real MATLAB
licence or real reference blocks were used.

## 1. Introduction

Hardness testing is a gatekeeper measurement for materials used in
structures, tools, implants and semiconductor packaging: a wrong hardness
number passes bad material or rejects good material. A Rockwell tester is
simple in principle — indent, unload, measure residual depth — but its
accuracy rests on micrometre-level depth measurement, load control, and
discipline about when a reading is valid. This project twins that cycle in
software so the measurement chain can be studied, stressed and taught
without owning the machine: an African student or small laboratory can
learn, verify and even pre-calibrate the workflow before spending on
hardware. The individual work package is the depth-based hardness cycle:
state sequence, sensor drift simulation, hardness-versus-reference-depth
output, and cycle repeatability.

## 2. Theory / basic principles

Rockwell C scale (ISO 6508-1 / ASTM E18): a diamond cone indenter
(120 degree cone, 0.2 mm spherical tip) is seated under a preliminary
force of 10 kgf (98.07 N), which sets the depth datum and seats the
specimen. Additional force raises the total to 150 kgf (1471 N); after a
dwell, the additional force is removed and the depth is read under the
preliminary force. Hardness is defined from the residual (plastic) depth
increase h (mm) over the datum:

    HRC = 100 − h / 0.002

so one HRC point is exactly 0.002 mm (2 um) of residual depth. The scale
is applicable over 20–70 HRC. Two consequences drive this whole project:
(i) depth errors convert to hardness errors at a fixed rate — 1 um of
depth error is 0.5 HRC, at every level; (ii) proportional depth errors
(e.g. cone geometry) produce larger HRC bias at the soft end, where the
indent is deeper (h = 0.16 mm at 20 HRC vs 0.06 mm at 70 HRC).
Verification practice (ISO 6508-2/ASTM E18) uses certified reference
blocks bracketing the working range, with bias limit ±1.5 HRC and
repeatability range limit max(0.02·(100 − Hmean), 0.8) HRC for a group of
five indentations.

## 3. System architecture and boundaries

Layers, each added on its own day and tested before the next:
(1) cycle model `src/rockwell_cycle.m` — six-state sequence (preload ramp,
preload hold/datum, major-load ramp, dwell/creep, recovery, readout hold),
18 s cycle at 20 Hz, elastic recovery, creep, sensor drift + noise,
disturbance and fault injection options;
(2) operator layer `src/operator_gui.m` / `operator_readout.m` — virtual
controls and live readouts, equipment visual, HRC withheld until readout
hold (a reading shown early is a reading that will be quoted early);
(3) estimation `src/estimate_drift.m` — joint least-squares fit of residual
depth, elastic coefficient, creep, drift rate and offset from the whole
signal, replacing assumed drift rates;
(4) fault layer `src/detect_faults.m` — overload vs ±1% force tolerance,
stuck sensor (identical depth >= 0.5 s), slip step matched filter on the
fit residual, disturbance warning; flagged cycles are invalid and HRC is
withheld;
(5) statistics `src/repeatability_stats.m` — ISO-style 5-group range and
bias with limits and pass rates;
(6) validation `src/validation_sweep.m`, `src/validate_reading.m` — full
20–70 HRC sweep, range flags outside 20–70, optional two-point
calibration, and (Day 8) a three-zone guard-banded decision;
(7) machine physics (Day 9) — frame compliance, hysteresis and thermal
expansion in the cycle model, extended estimator with datum-shape and
thermal bases; (8) adaptive selection (Day 10) — nested-model F-test
(alpha = 0.01) chooses Day 3 vs extended per cycle, exposed as the
operator GUI estimator toggle (Auto / Day 3 / Extended). A Python mirror (`python/`) reproduces the identical maths
for vectorised Monte Carlo (up to 110,000 cycles in ~1.4 s) and proof
plots. Boundaries: specimen behaviour is a synthetic benchmark (chosen
residual depth per reference hardness); frame compliance, hysteresis,
temperature, indenter wear geometry and real material variability are
represented only as injected scenarios with labelled magnitudes, not
measured physics.

## 4. Experimental method and scenarios

Acceptance criteria were stated before results each day (daily reports
`docs/reports/day-2026-12-23.md` … `day-2027-01-01.md`). Stochastic
claims use multiple trials, never one run: 200 operator trials (Day 2);
2,000 trials x 7 drift/disturbance scenarios x 5 correction methods
(Day 3); 2,000 x 9 fault scenarios (Day 4); 10,000 cycles per population
at 25/45/62 HRC plus a 10%-contaminated population (Day 5); 11 levels x
5 scenarios x 2,000 = 110,000 cycles (Day 6); 920,000 guard-band
sessions (Day 8); 4,000 cycles x 12 frame/thermal scenarios x 2
estimators (Day 9); 4,000 x 11 scenarios x 5 selection methods plus a
weighted mixed population (Day 10). Scenarios: nominal;
disturbance (unknown drift, vibration, thermal drift, elastic mismatch,
step slip); fault (0.5/1/2 um slip at 10 s, 1 um slip at 14 s, stuck
sensor at 6 s, overload 165 kgf); model mismatch the estimator does not
contain (cone depth +1%, sensor gain +0.5%, viscoelastic tail 4 um with
tau = 3 s, elastic recovery +30%).

## 5. Sample calculation

Reference specimen 45 HRC: true residual depth h = (100 − 45) x 0.002 =
0.1100 mm. Recorded telemetry (`results/telemetry_core.csv`, 361 rows,
18.0 s): drift-corrected residual depth 0.1099 mm, so
HRC = 100 − 0.1099/0.002 = 45.05 HRC, error +0.05 HRC (Python mirror
44.98 HRC, error −0.02 HRC). A 1 um uncorrected slip during dwell would
add 0.001 mm to h, i.e. −0.5 HRC bias (measured −0.47 HRC, Day 4).

## 6. Results

| Day | Stage | Headline evidence |
|---|---|---|
| 1 | Core cycle model | 45 → 45.05 HRC (Octave), 44.98 (Python); residual 0.1099 mm; noiseless 20/45/60 recovered exactly |
| 2 | Operator GUI/readouts | HRC withheld until readout hold; 200 trials mean 45.05, std 0.42 HRC (pre-drift-estimation) |
| 3 | Drift estimation | Unknown-drift RMSE 0.112 HRC (joint fit) vs 0.627 calibrated vs 0.684 none; naive preload slope 0.575 (fails); drift-rate RMSE 1.6e-5 mm/s |
| 4 | Fault flags | Slip 1/2 um, stuck, overload: 100% detection (2,000 each); nominal false-invalid 1.15%; weak corners 0.5 um slip 74.3%, 1 um @14 s 71.0% |
| 5 | Repeatability | Bias <= 0.001 HRC at 25/45/62; std 0.113 HRC @45; 5-group range mean 0.262, p95 0.429 vs limit 1.1; contaminated RMSE 6.51 → 0.113 valid-only |
| 6 | Validation sweep | Slope 1.00001, max \|bias\| 0.003 nominal; cone +1%: −0.79 @20 → −0.30 @70; tail 4 um: −1.49 all levels; two-point cal: 0.79 → 0.007; out-of-range flags 100% @10/80 |
| 7 | Milestone demo + uncertainty | 18 s three-act demo from recorded telemetry; U(k=2) = 0.41 HRC |
| 8 | Guard-banded decision | False accept @19.9 HRC 32.0% -> 2.3%; true 20.0 borderline 86.0%; guard 0.340 -> 0.297 HRC (mean-of-5), certificate floor 0.285 |
| 9 | Frame + temperature | Compliance +0.79 / thermal +0.48 HRC bias -> ~0.00 extended; hysteresis -0.175 analytic, unidentifiable; sigma 0.114 -> 0.160 |
| 10 | Adaptive selection | F-test: nominal RMSE 0.118 (false-select 0.9%), thermal bias +0.015, mixed RMSE 0.169 beats both fixed (0.398/0.175); BIC/AIC failed criteria |

Uncertainty budget (standard uncertainties, HRC): repeatability 0.1129
(single cycle, Day 5); nominal bias 0.0017 (max |bias| 0.003, rectangular);
calibration-block certificate 0.1732 (±0.3 HRC, rectangular — the dominant
term); cone error after calibration 0.0039. Combined u = 0.207 HRC,
U(k=2) = 0.41 HRC, 28% of the ISO ±1.5 HRC bias limit. Refreshed Day 10
with the thermal term and adaptive selection, the budget is conditional:
U(k=2) = 0.42 HRC nominal adaptive (repeatability 0.118), 0.47 HRC if the
extended estimator is forced always, and 0.52 HRC with a 0.5 K thermal
transient present under adaptive selection (repeatability+residual
0.196) — versus 1.05 HRC if that transient leaked past the Day 3
estimator uncorrected. Note the budget excludes unmodelled physics
(e.g. the viscoelastic tail, −1.49 HRC if present and uncorrected, and
frame hysteresis −0.175 HRC at the Day 9 scenario): an uncertainty
budget only covers the effects you have thought of.

## 7. Validation vs synthetic benchmark

The benchmark is synthetic and labelled as such everywhere; validation
therefore proves the measurement chain and its error structure, not
physical accuracy against real blocks. Within that boundary: linearity
slope 1.00001 (criterion 1.000 ± 0.002), intercept −0.0006 HRC, std flat
0.112–0.119 HRC across levels (depth noise / fixed 0.002 mm is
level-independent), analytic bias predictions matched within 0.006 HRC
for cone error. The estimator absorbs what it parameterises (elastic
+30% harmless, max |bias| 0.006) and is blind to what it does not
(viscoelastic tail). Calibration transfers block error: certificate
errors +0.3/−0.3 HRC leave up to 0.38 HRC residual bias. Boundary
specimens at exactly 20/70 HRC flag out-of-range ~50% under noise, so the
flag means "outside applicable range", never "bad specimen"; the Day 8
guard band now handles pass/fail near edges (false accept 32.0% -> 2.3%).
Frame/thermal validation (Days 9–10) is likewise structural: compliance
is absorbed exactly by construction of the datum-shape basis, hysteresis
is proven unidentifiable (cr = ce + hyst), and selection rates follow
the F-test transition (0.9% nominal, 94% at 0.5 K, 100% at 1 K).

## 8. Discussion

Three lessons generalise beyond hardness. First, repeatability is not
accuracy: the most dangerous error found (viscoelastic tail) is perfectly
repeatable and invisible to range statistics; only a reference (blocks,
sweep, mismatch injection) reveals it. Second, validity gating beats
averaging: excluding flagged fault cycles cut contaminated RMSE from
6.51 to 0.113 HRC, but flagged cycles must be counted and re-tested, not
silently dropped. Third, statistics need their n: the same readings give
mean range 0.26/0.42/0.57 HRC at n = 5/20/100, and a 20-cycle std
estimate spans 0.083–0.143 HRC (5–95%). Entrepreneurially: who would pay
is a small QC or teaching laboratory that must defend readings to
customers or auditors; the smallest pilot is two certified blocks
bracketing the working range, a sweep, calibration, and a re-sweep —
demonstrated here in software; proof still needed is the same exercise on
real hardware. Accuracy as a workflow, not only a purchase, is the
productisable layer. Fourth, better physics is not free and must earn
its parameters per cycle: always-extended pays +41% sigma for insurance,
BIC selection is too conservative at n = 361, AIC too loose, and an
F-test at alpha = 0.01 lands between them — model complexity is a
decision with a measurable price, not a default.

## 9. Limitations and safety

Synthetic benchmark only — no real reference blocks, no real tester, no
MATLAB licence (MATLAB-compatible code executed in GNU Octave 8.4; on 29 Dec 2026 all
six test files (core, operator, drift, faults, repeatability,
validation) were re-run in Octave and passed, clearing the verification
debt from days when the package mirror was unreachable). Mismatch magnitudes are
chosen scenarios, not measured. Nominal bias ≈ 0 is partly by
construction (matched model). Fault detection weakens for sub-micrometre
or late slips (74%/71%). Compliance (0.02–0.10 um/kgf), hysteresis and
thermal magnitudes are labelled assumptions; small thermal transients
(0.05–0.25 K) sit in the selection transition where adaptive RMSE
(0.13–0.25 HRC) cannot beat an oracle. No safety-critical use: this
twin must not be used to certify real material.

## 10. Conclusions and recommendations

The twin meets its stated acceptance criteria on the synthetic benchmark
across the full HRC range, with quantified repeatability (std 0.113 HRC),
fault gating (100% at 1 um slip), calibration defence (0.79 → 0.007 HRC)
guard-banded decisions (false accept 2.3%), frame/thermal correction
with adaptive selection (mixed-population RMSE 0.169 HRC) and
conditional expanded uncertainty 0.42–0.52 HRC. Next steps: obtain real
reference-block data (even a single block exercise on a departmental
tester) to replace synthetic truth and measure frame compliance /
thermal coefficient; record the operator GUI live in MATLAB/Octave for
the submission package; submit when the lecturer opens the slot.

## Nomenclature

HRC Rockwell C hardness; h residual depth increase (mm); kgf kilogram-force;
u standard uncertainty; U expanded uncertainty (k=2); RMSE root-mean-square
error; ISO 6508 / ASTM E18 Rockwell hardness standards.

## References

ISO 6508-1/-2, Metallic materials — Rockwell hardness test; ASTM E18,
Standard Test Methods for Rockwell Hardness of Metallic Materials;
MICRO2NANO White Paper p. 6 (project source); daily reports and weekly lab
notebook in `docs/reports/`; telemetry and trial data in `results/`.

## Appendices

A. Telemetry: `results/telemetry_core.csv` (361 rows). B. Trial data:
`results/{operator,drift,fault,repeatability,validation,guardband,frame_thermal,adaptive}_trials.csv`,
metrics `results/day2_metrics.json` … `day10_metrics.json`. C. Proof:
`results/day1_proof_dashboard.png` … `day10_adaptive_proof.png`,
`results/day7_milestone_demo.mp4/.gif`. D. Daily LinkedIn episodes
23 Dec 2026–1 Jan 2027 (URLs in `docs/linkedin_day*.md`), first episode
https://www.linkedin.com/feed/update/urn:li:share:7541471620679491584/ .
E. Code: `src/*.m` (MATLAB-compatible), `python/*.py` (mirror).


## Addendum — Day 8 (30 Dec 2026): guard-banded range decision
The binary 20–70 HRC range flag of Section 7 is superseded by an
ILAC-G8-style three-zone guarded decision (`src/validate_reading.m`):
acceptance limits pulled inside the tolerance limits by guard band
w = 1.645·u (u from the Section 6 uncertainty budget), borderline
readings retested as a mean of 5 cycles. Over 920,000 synthetic
sessions, false acceptance of a true-19.9 HRC specimen fell from
32.0% (simple acceptance) to 2.3%; a true-20.0 specimen is honestly
reported borderline in 86.0% of sessions instead of a coin-flip
verdict. Averaging 1 -> 5 cycles shrinks w only 0.340 -> 0.297 HRC
because the calibration-block certificate term is systematic.
Full record: `docs/reports/day-2026-12-30.md`,
`results/guardband_trials.csv`.

## Addendum — Day 9 (31 Dec 2026): frame compliance + temperature
The machine itself was modelled: elastic frame compliance C*load(t),
hysteresis (fraction of the compliance swing not recovered), and thermal
expansion (ramp absorbed by drift; exponential transient curved). First
hypothesis failed its own test: pure compliance does not cancel in the
Day 3 joint fit (+0.79 HRC at C = 0.1 um/kgf; preload-ramp leak). The
extended estimator (datum-shape + thermal bases) removes compliance and
thermal bias to ~0.00 over 4,000 cycles/scenario (combined RMSE
0.72 -> 0.24 HRC) at sigma cost 0.114 -> 0.160 HRC. Hysteresis is
unidentifiable in one cycle (cr = ce + hyst exactly); its -0.175 HRC
remainder at 5% needs block calibration. Full record:
`docs/reports/day-2026-12-31.md`, `results/frame_thermal_trials.csv`.

## Addendum — Day 10 (1 Jan 2027): adaptive estimator selection
Fixed estimator choice was the remaining limit: always-extended pays
+41% sigma on nominal cycles; always-Day-3 leaks thermal bias. Nested
model selection was compared honestly over 4,000 cycles x 11 scenarios:
BIC failed (too conservative at n = 361; thermal RMSE 0.228, mixed
0.183), AIC failed nominal precision (RMSE 0.136, 14.6% false-select),
F-test alpha = 0.01 passed all pre-stated criteria (nominal RMSE 0.118,
false-select 0.9%; thermal 0.5 K bias +0.015, RMSE 0.196; compliance
0.10 bias ~0.00; combined RMSE 0.239; mixed population 0.169 vs fixed
0.398/0.175). Shipped as `estimate_drift` mode 'auto',
`correction_mode 'estimated_auto'`, and the operator GUI estimator
toggle (Auto default). Conditional U(k=2): 0.42 HRC nominal, 0.52 HRC
thermal-present. Full record: `docs/reports/day-2027-01-01.md`,
`results/adaptive_trials.csv`.
