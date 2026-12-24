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
