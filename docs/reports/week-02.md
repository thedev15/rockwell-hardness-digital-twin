# Week 2 Lab Notebook — Rockwell Hardness Tester Digital Twin (EQ-004)
30 Dec 2026 – · Precious Adebayo Akinloye (CSE/2023/016) · EEE 301/351

## Day 8 update (30 Dec 2026) — guard-banded range decision
Limit found: Day 6 binary 20–70 HRC flag is a coin flip at the edge;
Day 7 budget (u = 0.2068 HRC, systematic certificate term 0.1733
dominant over repeatability 0.1129) makes simple acceptance
false-accept ~32% of true-19.9 HRC specimens. Best practice checked:
ILAC-G8 / JCGM 106 guarded acceptance, ISO/IEC 17025 documented
decision rules. Change: three-zone decision in
`src/validate_reading.m` (CONFIRMED_IN / BORDERLINE_RETEST /
CONFIRMED_OUT), guard w = 1.645·u, borderline -> mean-of-5 retest
with u² = u_sys² + σ_rep²/n. Evidence: 920,000 sessions
(40,000 × 23 levels, 0.22 s, `results/guardband_trials.csv`):
false accept 19.9 HRC 31.99% -> 2.30%, 70.1 HRC 31.45% -> 2.26%;
true 20.0 simple in-rate 50.11%, guarded confirmed-in 7.08% with
86.02% honestly borderline; 45 HRC retest 0.0%, confirmed-in 100%;
guard width 0.340 -> 0.297 HRC averaging 1 -> 5 cycles (12.7%
shrink; certificate floor 0.285 HRC — averaging cannot beat the
reference block). All seven Octave test files PASSED (GNU Octave
8.4). Proof `results/day8_guardband_proof.png`.
Honest limits: producer-side cost real (true 20.5 confirms in 89.0%);
sequential retest inflates false-accept vs single-shot analytic
(~1.7% -> 2.30%); u_sys inherits Day 7 cert assumption; synthetic
benchmark only.
Entrepreneurial: who would pay — QC lab shipping against a hardness
spec where borderline batches leak money both ways; outcome —
documented guarded decision + retest path; smallest pilot — one spec
limit + one certified block vs current binary call; proof needed —
real block/specimen data; channel — LinkedIn episodes + open repo;
productisable — decision-rule layer over the twin.
Next: frame-compliance + temperature scenarios (Day 9).

## Day 9 update (31 Dec 2026) — frame compliance + temperature
Limit found: machine itself unmodelled (frame compliance, thermal
expansion — named since Week 1). First hypothesis failed its own
test: pure compliance does NOT cancel in the Day 3 joint fit
(+0.79 HRC at C = 0.1 um/kgf; 0-2 s preload-ramp leak), despite
datum/readout both at preload. Change: compliance/hysteresis/thermal
terms in `src/rockwell_cycle.m`; extended estimator `full_ext`
(datum-shape basis absorbs compliance exactly, thermal basis
1-exp(-t/6s)); hysteresis proven unidentifiable in one cycle
(cr = ce + hyst exactly). Evidence: 4,000 cycles x 12 scenarios x 2
estimators (`results/frame_thermal_trials.csv`): compliance bias
+0.15/+0.40/+0.79 -> ~0.00; thermal transient 0.5 K tau 6 +0.48 ->
-0.00, 1 K +0.97 -> -0.00, tau mismatch 3/12 s -> +0.11/-0.04;
linear ramp absorbed by both; combined RMSE 0.72 -> 0.24 HRC.
Sigma cost 0.114 -> 0.160 HRC (+41%): extended only wins when the
terms are present. Hysteresis remainder analytic -0.175 HRC (5%);
Day 3 at 10% hysteresis shows +0.05 by accidental cancellation —
dangerous near-zero. All eight Octave test files PASSED. Proof
`results/day9_frame_thermal_proof.png`.
Honest limits: compliance/hysteresis/thermal magnitudes are labelled
assumptions, not measured; tau mismatch leaves +0.11 HRC; hysteresis
needs block calibration or load variation; synthetic benchmark only.
Entrepreneurial: who would pay — QC lab without climate control whose
readings drift morning vs afternoon (cycle-varying thermal bias is
the one calibration cannot absorb); outcome — thermal-aware twin +
temperature logging; smallest pilot — one week of frame-temperature
logging beside readings; proof needed — real tester data; channel —
LinkedIn episodes + open repo; productisable — estimator upgrade +
environmental logging layer.
Next: submission-package polish, final report update with Days 8-9
and thermal uncertainty term (Day 10).

## Day 10 update (1 Jan 2027) — adaptive estimator selection + polish
Limit found: fixed estimator choice (Day 9 trade-off) forces guessing
machine state; always-extended sigma +41%, always-Day-3 thermal bias
+0.48 HRC. Best practice: nested-model selection (F/AIC/BIC). Change:
`estimate_drift` 'auto' (F-test alpha=0.01), `correction_mode
'estimated_auto'`, GUI estimator toggle (Auto default), final report
folded Days 8–10 with conditional uncertainty. Evidence: 4,000 cycles
x 11 scenarios x 5 methods (`results/adaptive_trials.csv`): BIC failed
criteria (thermal RMSE 0.228, mixed 0.183), AIC failed nominal (0.136,
14.6% false-select), F-test passed all — nominal RMSE 0.118
(false-select 0.9%), thermal bias +0.015/RMSE 0.196, compliance bias
~0.00, combined 0.239, mixed 0.169 vs fixed 0.398/0.175. U(k=2)
conditional: 0.42 nominal / 0.52 thermal-present (vs 1.05 uncorrected).
Proof `results/day10_adaptive_proof.png`.
Honest limits: 0.05–0.25 K transition RMSE 0.13–0.25 (no oracle);
hysteresis unidentifiable; magnitudes assumed; synthetic benchmark.
Entrepreneurial: who would pay — lab without climate control that
cannot recalibrate per batch; outcome — per-cycle machine-vs-specimen
decision with shown evidence (F); smallest pilot — one tester, one
week, Auto vs fixed vs reference block; proof needed — real block
data; channel — LinkedIn + open repo; productisable — adaptive
estimator layer.
Next: real reference-block session if possible; else GUI recording +
submission polish (Day 11).
