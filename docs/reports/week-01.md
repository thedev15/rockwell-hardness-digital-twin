# Week 1 Lab Notebook — Rockwell Hardness Tester Digital Twin (EQ-004)
23–29 Dec 2026 · Precious Adebayo Akinloye (CSE/2023/016) · EEE 301/351

## Abstract
Working core built and verified on Day 1 (23 Dec 2026): MATLAB-compatible
model of one Rockwell C cycle (10 kgf preload → 150 kgf major load → dwell
→ recovery) with depth-sensor drift + noise and basic drift correction.
A 45 HRC synthetic reference specimen reads 45.05 HRC in GNU Octave
(error +0.05 HRC; Python mirror 44.98 HRC), residual depth 0.1099 mm.
Repeatability preview over 20 cycles: std 0.53 HRC (Octave) / 0.36 HRC
(Python). Noiseless 20/45/60 HRC specimens are recovered exactly.

## Objective
Depth-based hardness cycle twin per allocation EQ-004: state sequence for
preload, major load and recovery; simulated depth-sensor drift; hardness
reading versus reference depth; cycle repeatability.

## Theory / equations
Rockwell C: diamond cone, 10 kgf preload datum, 150 kgf total major load.
Residual depth h (mm) under preload after unloading gives
`HRC = 100 − h / 0.002`. Sensor: `depth_meas = depth_true + drift_rate·t + noise`.

## Method & system boundaries
Smoothstep load/depth ramps over an 18 s cycle at 0.05 s sampling.
Modelled: state sequence, datum, elastic recovery (0.040 mm), dwell creep
(0.002 mm), sensor drift (2×10⁻⁵ mm/s) + noise (σ = 0.0003 mm), calibrated
drift correction. Not modelled: frame compliance, indenter geometry beyond
the C-scale relation, temperature, strain-hardening, real material data.

## Acceptance criteria (stated before results)
1. Noiseless readout recovers reference HRC exactly.
2. With drift + noise, corrected readout within ±0.5 HRC of reference.
3. Load sequence reaches 150 kgf and returns to 10 kgf; states in order.
4. Repeatability std < 1.0 HRC over 20 cycles.

## Results
| Check | Criterion | Result |
|---|---|---|
| Noiseless 20/45/60 HRC | exact | exact (PASS) |
| Drift+noise readout (Octave) | 45 ± 0.5 HRC | 45.05 HRC (PASS) |
| Drift+noise readout (Python) | 45 ± 0.5 HRC | 44.98 HRC (PASS) |
| Load sequence | 10→150→10 kgf | PASS |
| Repeatability std, 20 cycles | < 1.0 HRC | 0.53 / 0.36 HRC (PASS) |

Telemetry: `results/telemetry_core.csv` (361 rows, timestamped).
Proof: `results/day1_proof_dashboard.png`, `results/cycle_plots.png`,
`results/hardness_vs_depth.png`.

## Discussion
Readout error (+0.05 / −0.02 HRC) is dominated by sensor noise averaged
over the datum/readout windows, as expected; drift is fully removed by the
calibrated correction, which is optimistic versus a real instrument where
drift must be estimated from the signal — that estimation is the next
stage. The specimen is a synthetic benchmark, so this validates the
measurement chain maths, not material behaviour.

## Conclusion
Core measurement chain verified against all four acceptance criteria.
Next: operator GUI, drift estimation, disturbance/fault scenarios.

## Next steps
1. Virtual operator GUI controls + live readouts.
2. Drift estimation from preload-hold signal.
3. Nominal/disturbance/fault scenario suite with fault flags.

## Appendix
- Daily reports: `docs/reports/day-2026-12-23.md`
- Code: `src/rockwell_cycle.m`, `src/run_core.m`, `src/test_rockwell.m`
- Telemetry: `results/telemetry_core.csv`
- Commits/LinkedIn proof: index added as daily automation runs.

## Day 2 update (24 Dec 2026) — operator GUI + live readouts
Limit found: Day 1 was script-only (no operator controls, no visible
equipment behaviour) and repeatability rested on 20 serial trials.
Change: `src/operator_gui.m` (MATLAB/Octave uicontrol panel: specimen
HRC, preload, major load, drift, noise, seed; RUN CYCLE; animated
equipment schematic — frame, load train, diamond cone, specimen, anvil,
indenter travel ×70 labelled) driven by `src/operator_readout.m`, which
withholds HRC/residual until the readout hold, per ASTM E18 / ISO 6508
procedure (readout only after return to preload). Proof rendered headless
by `python/operator_dashboard.py` from the same telemetry maths (not a
MATLAB screenshot): `results/day2_operator_proof.png`,
`results/day2_operator_cycle.gif`.
Measured improvement: operator visibility 0 → 6 live readouts + equipment
visual; repeatability 20 serial → 200 parallel trials (10×, 0.33 s,
4 workers), distribution mean 45.05 HRC, std 0.42 HRC, range
44.14–45.99 HRC (`results/operator_trials.csv`). Final readout 44.98 HRC
(error −0.02 HRC vs 45 synthetic reference), residual 0.1100 mm.
Python operator cross-check PASS and GNU Octave 8.4 `test_rockwell.m` +
`test_operator.m` ALL TESTS PASSED (Octave final readout 45.05 HRC).
Failure mode to watch: an operator panel that shows a hardness number
early teaches the wrong discipline — withheld by design and tested.
Entrepreneurial: who would pay — a teaching/QC lab short on working
testers; smallest pilot — one class practising twin-first before machine
time; proof needed — repeatability distribution (now have it) plus
validation against a real reference block (not yet, synthetic only);
channel — daily LinkedIn episodes + open repo.
Next: drift estimation from preload-hold signal (Day 3).

## Day 3 update (25 Dec 2026) — drift estimation + disturbance scenarios
Limit found: Day 1/2 correction subtracted the known drift rate; a real
sensor's drift is unknown, and 1 µm depth error = 0.5 HRC (ASTM E18 /
ISO 6508 depth-accuracy target is 0.5 Rockwell units). Change:
`src/estimate_drift.m` joint least-squares over the full 18 s cycle
(residual, elastic recovery, creep, drift, offset estimated together;
`correction_mode='estimated'` now default in `rockwell_cycle.m`, plus
disturbance opts: quadratic thermal drift, vibration, step slip, true
elastic/creep mismatch). Acceptance criteria stated before results in
`docs/reports/day-2026-12-25.md` and `src/test_drift.m`.
Results (2,000 vectorised trials/scenario, 7 scenarios, 5 methods,
0.71 s; `results/drift_trials.csv`): unknown drift
U(−1×10⁻⁴, 2×10⁻⁴) mm/s — full-joint HRC RMSE 0.112 vs calibrated
0.627 vs uncorrected 0.684 (5.6× better than Day 1/2 method); drift
recovered RMSE 1.62×10⁻⁵ mm/s. Nominal drift: calibrated 0.040 still
beats full-joint 0.115 when the rate truly is known — estimation buys
robustness, not free accuracy. Naive preload-hold slope: RMSE 0.575,
worse than calibrated (slope noise ~8×10⁻⁵ mm/s > drift itself).
Failures kept: first joint fit fixed elastic/creep and a +30% elastic
mismatch biased HRC by −11.4; estimating them jointly fixed it
(mismatch RMSE now 0.111) at nominal cost 0.039 → 0.115. Step slip
1 µm: bias −0.468 HRC, fit RMS only ~1.2× noise σ — weak detector,
Day 4 needs residual-pattern fault flags. Octave 8.4 test_rockwell +
test_operator + test_drift ALL PASSED; proof
`results/day3_drift_proof.png`.
Entrepreneurial: who would pay — a QC/teaching lab whose tester drifts
between calibrations; outcome — trustworthy readings plus evidence of
when they stop being trustworthy; smallest pilot — flagged-drift cycles
checked against a reference block; proof needed — that correlation on
real hardware (synthetic only so far); channel — daily LinkedIn
episodes + open repo.
Next: fault scenarios + fault flags (Day 4).

## Day 4 update (26 Dec 2026) — fault scenarios + fault flags
Limit found: the twin always returned a number, even for a faulty
cycle; Day 3's 1 µm slip biased HRC by −0.47 with fit RMS only
~1.2× noise σ (size cannot flag it), and stuck/overload were
untested. Change: `src/detect_faults.m` screens every cycle —
OVERLOAD (load vs ±1% direct-verification force tolerance), STUCK
(identical depth ≥ 0.5 s), SLIP (step matched filter on the Day 3
joint-fit residual, z > 4 plus χ² margin 10 over quadratic-thermal
and 0.5–5 Hz vibration alternatives so disturbances are not
mislabelled), DISTURBANCE warning (valid, noisier). Noise σ from
preload-hold MAD of diffs. Flagged ⇒ invalid, reading withheld.
Fault injection in `rockwell_cycle.m` (`fault_type/time/size`;
overload residual ∝ √(load ratio), labelled synthetic).
Acceptance criteria stated before results in
`docs/reports/day-2026-12-26.md` and `src/test_faults.m`.
Results (2,000 trials/scenario, 9 scenarios, 1.72 s vectorised;
`results/fault_trials.csv`): slip 1 µm @10 s detection 100% (size
RMSE 0.10 µm, time exact), slip 2 µm 100%, stuck @6 s 100%,
overload 165 kgf 100%; unflagged mean errors would have been
−0.47 / +49.81 / −2.69 HRC respectively. Nominal false-invalid
1.15%; vibration false-invalid 0% (warning 100%); thermal
false-invalid 2.55%. Weak corners kept: 0.5 µm slip 74.3%, 1 µm
slip @14 s (recovery) 71.0% — step shape collinear with recovery
model there. Proof `results/day4_fault_proof.png`.
Entrepreneurial: who would pay — a small QC/teaching lab that must
know which readings to throw away before they reach a customer;
outcome — a gatekeeper flag on every cycle; smallest pilot —
flagged vs unflagged cycles checked on a reference block (flagged
should fail, unflagged pass); proof needed — that correlation on
real hardware (synthetic only so far); channel — daily LinkedIn
episodes + open repo; productisable — flagging/audit layer.
Next: repeatability statistics over many cycles (Day 5), including
how flag rejection changes the reported distribution.

## Day 5 update (27 Dec 2026) — repeatability statistics, ISO style
Limit found: repeatability rested on a 20-cycle Day 1 preview (std
0.53 Octave / 0.36 Python — a 20-cycle std estimate is itself ±25%
noisy, measured today: 5–95% spread 0.083–0.143 HRC around the
10,000-cycle 0.113), and the twin had never been graded the way a
real machine is. Best practice: ISO 6508-2 / ASTM E18 indirect
verification — five indentations per reference block (three HRC
ranges ~10–30/35–55/60–70), repeatability r = Hmax−Hmin, bias =
mean − certified; reported ISO HRC limits bias ±1.5 HRC, range ≤
max(0.02·(100−Hmean), 0.8) HRC. Change: `src/repeatability_stats.m`
(group range mean/median/p95, bias, std, RMSE, SE of group mean,
pass rate; no toolbox dependency), `src/test_repeatability.m`,
`python/repeatability_scenarios.py` (50,000 cycles, ~2 s vectorised).
Octave debt cleared first: all five test files ALL PASSED, so Day 4
fault flags are now Octave-executed too.
Results (10,000 cycles/block, unknown drift per cycle, valid only):
25 HRC bias +0.001, 45 HRC bias −0.0007 (std 0.113, mean 5-group
range 0.262, p95 0.429 vs ISO limit 1.1), 62 HRC bias +0.0007;
group pass rate 100% at all three blocks (~1,980 groups each); SE of
a 5-reading mean 0.051 HRC. Contaminated population (10% injected
slip/overload/stuck): reporting everything RMSE 6.51 HRC, group
pass 77.4%; valid-only RMSE 0.113 HRC (58× better), pass 100%,
rejecting 10.7% of cycles (all injected faults flagged, 0.83% of
nominal falsely rejected). Proof `results/day5_repeatability_proof.png`.
Honest limits: bias ≈ 0 and 100% pass are partly by construction —
synthetic specimen obeys the exact depth relation, estimator matches
generator, std is set by assumed σ = 0.3 µm noise; real blocks add
material/frame/seating effects not modelled. Day 5 validates the
statistics/reporting discipline, not physical accuracy. Traps
quantified: mean group range 0.26/0.42/0.57 HRC at n = 5/20/100 on
identical readings (range without n is meaningless); valid-only
reporting must count and re-test rejected cycles, not drop them.
Entrepreneurial: who would pay — a QC/teaching lab that must defend
readings to customers/auditors; outcome — ISO-style range + bias
evidence with flagged cycles excluded and explained; smallest pilot
— one reference block, five indentations, range/bias in limits;
proof needed — same exercise on real hardware (synthetic only so
far); channel — daily LinkedIn episodes + open repo; productisable —
verification-report layer.
Next: synthetic-benchmark validation sweep across the HRC range (Day 6).

## Day 6 update (28 Dec 2026) — synthetic-benchmark validation sweep
Limit found: Days 1–5 graded three hardness levels with a matched
estimator model, so bias ≈ 0 was partly built in and a slope error
was invisible. Best practice: HRC applicable range 20–70
(ISO 6508-1/ASTM E18), verification with certified blocks bracketing
the working range, bias limit ±1.5 HRC; 1 HRC = 0.002 mm residual
depth, so proportional depth errors grow toward the soft end
(0.16 mm indent at 20 HRC vs 0.06 mm at 70). Change:
`python/validation_sweep.py` (110,000 cycles, 11 levels × 5
scenarios, 1.42 s vectorised), `src/validation_sweep.m`,
`src/test_validation.m`, new `src/validate_reading.m` (20–70 range
flags + optional two-point calibration), `residual_scale`/`tail_mm`
mismatch opts in `rockwell_cycle.m`. Octave unavailable today
(package mirror, as Day 4): .m files miss_hit lint-clean, Python
mirror executed, Octave re-run first task Day 7 — no Octave pass
claimed for Day 6.
Results: nominal slope 1.00001, intercept −0.0006 HRC, max |bias|
0.003 HRC, std flat 0.112–0.119 HRC across levels (depth noise /
fixed 0.002 mm is level-independent). Cone-geometry +1% depth:
bias −0.794 HRC at 20 → −0.302 at 70, within 0.006 of analytic
−0.01·(100−ref); 53% of ISO bias budget at the soft end. Sensor
gain +0.5%: −0.32 → −0.07 HRC. Unmodelled viscoelastic tail
(4 µm, τ=3 s): −1.49 HRC at every level — the whole bias budget,
invisible to repeatability because perfectly repeatable. Elastic
recovery +30%: max |bias| 0.006 HRC (joint fit estimates that
coefficient — estimator absorbs what it parameterises, blind to
what it does not). Two-point calibration (25/65 blocks) on the
cone-error machine: max |bias| 0.794 → 0.007 HRC (>100×); with
block cert errors +0.3/−0.3 HRC, residual up to 0.38 HRC —
calibration transfers block error. Out-of-range flag rate 100% at
10/80 HRC; boundary specimens at exactly 20/70 flag ~50% under
noise (guard band needed for edge decisions). Proof
`results/day6_validation_proof.png`.
Honest limits: mismatch magnitudes are chosen scenarios, not
measured; nominal bias ≈ 0 still partly by construction. Day 6
proves error structure, not physical accuracy.
Entrepreneurial: who would pay — a small QC/teaching lab whose
readings drift with indenter wear; outcome — sweep + bracketing
calibration workflow in software before buying hardware; smallest
pilot — two certified blocks, calibrate, re-sweep; proof needed —
same on a real tester (synthetic only so far); channel — daily
LinkedIn episodes + open repo; productisable — calibration/
validation layer.
Next: milestone screen recording + final formal lab report package
(Day 7), Octave re-run first.

## Day 7 update (29 Dec 2026) — milestone demo + final report package
Limit found: evidence scattered across six daily reports/metrics files,
no single submission-grade document, no watchable end-to-end demo;
Octave debt from Days 4/6 still open. Change: `python/milestone_demo.py`
renders an 18 s three-act demo from recorded telemetry (nominal cycle,
HRC withheld until readout hold, 45.05 HRC; 1 um slip at t=10 s flagged
INVALID; Day 6 validation sweep, calibration 0.79 -> 0.007 HRC),
honestly labelled rendered-from-telemetry. `docs/final-report.md/.docx/
.pdf` formal lab report synthesising Days 1-7. New measurable axis:
GUM-style uncertainty budget from measured metrics — u: repeatability
0.1129, nominal bias 0.0017, calibration-block certificate 0.1732
(dominant), cone-after-cal 0.0039 HRC; combined 0.2068, U(k=2)=0.41 HRC
= 27.6% of ISO +-1.5 bias limit. Lesson: the reference, not the sensor,
limits defensible accuracy; budget excludes unmodelled physics (Day 6
tail -1.49 HRC would dwarf U). Octave install attempted, still
unavailable at report time — no Octave pass claimed Day 7, re-run debt
carried to Day 8. Entrepreneurial: who would pay — QC/teaching lab
needing defensible readings; outcome — uncertainty statement naming
where accuracy spending belongs (better blocks, not new machine);
smallest pilot — two blocks + sweep + budget on one tester; proof
needed — real block data; channel — LinkedIn episodes + open repo;
productisable — verification/uncertainty reporting layer.
Next: Octave re-run first, guard-banded range flag, submission polish.

Octave update (29 Dec evening): GNU Octave 8.4.0 install completed and ALL SIX test files re-run and PASSED — test_rockwell, test_operator, test_drift, test_faults, test_repeatability, test_validation (Day 4/6 .m code now Octave-executed; validation cone bias -0.803 @20 HRC, two-point cal max|bias| 0.031 in Octave run). Octave debt cleared.
