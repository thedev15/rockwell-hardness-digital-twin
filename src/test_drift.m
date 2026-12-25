%TEST_DRIFT Acceptance checks for Day 3 drift estimation + disturbances.
% Run:  octave --no-gui src/test_drift.m    (or in MATLAB)
%
% Acceptance criteria (stated before results):
%  1. Noiseless, unknown drift 1.5e-4 mm/s: full estimator recovers
%     drift and HRC essentially exactly; calibrated (assuming 2e-5)
%     and uncorrected readouts are visibly wrong.
%  2. Nominal drift + noise (seed 42): estimated readout within
%     +/-0.5 HRC of 45 and drift estimate within 3e-5 mm/s of truth.
%  3. Naive preload-hold slope is worse than calibrated on the same
%     signal (its slope noise exceeds the drift it tries to measure).
%  4. Disturbances stay bounded: quadratic thermal drift, vibration,
%     elastic mismatch and a 0.001 mm step keep estimated HRC within
%     1 HRC. Honest limit measured Day 3: the flexible fit partly
%     absorbs a 1 um step (fit RMS only ~1.2x noise sigma), so RMS
%     alone is a weak step detector -- Day 4 fault flags need the
%     residual pattern (e.g. CUSUM), not just its size.

here = fileparts(mfilename('fullpath'));
addpath(here);

% 1. Noiseless unknown drift
o = struct('material_hrc',45,'drift_mm_per_s',1.5e-4,'noise_mm',0);
est = rockwell_cycle(setfield(o,'correction_mode','estimated'));
cal = rockwell_cycle(setfield(o,'correction_mode','calibrated'));
non = rockwell_cycle(setfield(o,'correction_mode','none'));
cal_hrc = cal.hrc;  % calibrated believes the nominal 2e-5 rate
assert(abs(est.hrc - 45) < 0.01);
assert(abs(est.drift_est_mm_per_s - 1.5e-4) < 1e-9);
assert(abs(cal_hrc - 45) > 0.5);   % assuming nominal rate fails here
assert(abs(non.hrc - 45) > 0.5);

% 2. Nominal drift + noise
out = rockwell_cycle(struct('material_hrc',45,'seed',42));
fprintf('nominal+noise: %.3f HRC, drift est %.3e (true 2.0e-5), ', ...
        out.hrc, out.drift_est_mm_per_s);
fprintf('fit RMS %.2e mm\n', out.fit_resid_rms_mm);
assert(abs(out.hrc - 45) < 0.5);
assert(abs(out.drift_est_mm_per_s - 2e-5) < 3e-5);

% 3. Naive preload slope vs calibrated, same signals, 50 seeds
err_pre = zeros(50,1); err_cal = zeros(50,1); err_est = zeros(50,1);
for i = 1:50
    base = struct('material_hrc',45,'seed',3000+i);
    err_pre(i) = rockwell_cycle(setfield(base, ...
        'correction_mode','preload')).hrc - 45;
    err_cal(i) = rockwell_cycle(setfield(base, ...
        'correction_mode','calibrated')).hrc - 45;
    err_est(i) = rockwell_cycle(setfield(base, ...
        'correction_mode','estimated')).hrc - 45;
end
rmse = @(e) sqrt(mean(e.^2));
fprintf('50 seeds HRC RMSE: preload-slope %.3f, calibrated %.3f, ', ...
        rmse(err_pre), rmse(err_cal));
fprintf('full-estimated %.3f\n', rmse(err_est));
assert(rmse(err_pre) > rmse(err_cal));  % naive method hurts
assert(rmse(err_est) < 0.15);

% 4. Disturbance scenarios (estimated correction, seed 42)
scen = { ...
  'quadratic thermal drift', struct('drift_quad_mm_per_s2',5e-6); ...
  'vibration 1 um @ 2 Hz',   struct('vibration_mm',0.001); ...
  'elastic mismatch +30%',   struct('elastic_mm',0.052); ...
  'step 1 um @ 10 s',        struct('step_mm',0.001)};
for i = 1:size(scen,1)
    o = scen{i,2}; o.material_hrc = 45; o.seed = 42;
    out = rockwell_cycle(o);
    fprintf('%-26s %.3f HRC (err %+.3f), fit RMS %.2e mm\n', ...
            scen{i,1}, out.hrc, out.hrc-45, out.fit_resid_rms_mm);
    if i < 4
        assert(abs(out.hrc - 45) < 1.0, scen{i,1});
    else
        assert(abs(out.hrc - 45) < 1.0);  % bounded, weakly flagged
    end
end
fprintf('ALL DRIFT TESTS PASSED\n');
