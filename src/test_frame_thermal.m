function test_frame_thermal()
%TEST_FRAME_THERMAL Day 9 checks: frame compliance + temperature.
%   Acceptance criteria stated before results (Monte Carlo version in
%   python/frame_thermal_scenarios.py). Noiseless, drift-free cycles so
%   each term is isolated; specimen 45 HRC synthetic benchmark.
%   1. Pure elastic compliance C = 0.1 um/kgf (14 um swing): the Day 3
%      estimator does NOT cancel it -- bias > +0.5 HRC (the 0-2 s
%      preload-ramp segment leaks; first version of this test wrongly
%      asserted cancellation and failed at +0.79, which is the Day 9
%      finding). Extended estimator ('estimated_ext', datum-shape
%      basis): |error| < 0.01.
%   2. Hysteresis 5% at C = 0.05 um/kgf: unrecovered depth
%      0.05*5e-5*140 = 3.5e-4 mm, analytic bias -0.175 HRC. Extended
%      estimator leaves exactly that (within 0.01): hysteresis shape
%      satisfies cr = ce + hyst, unidentifiable in one cycle.
%   3. Linear temperature ramp 0.2 K/cycle at 0.003 mm/K (0.6 um):
%      |error| < 0.01 with Day 3 estimator (absorbed by drift term).
%   4. Exponential thermal transient 0.5 K, tau 6 s (1.5 um): Day 3
%      estimator leaks > +0.3 HRC; extended |error| < 0.01.
%   5. Combined compliance + hysteresis + thermal: extended error
%      within 0.01 of the hysteresis-only analytic -0.175 HRC.

    base = struct('material_hrc',45,'noise_mm',0,'drift_mm_per_s',0);

    % 1. Pure compliance.
    o = base; o.frame_compliance_mm_per_kgf = 1e-4;
    out = rockwell_cycle(o);
    fprintf('compliance 0.1um/kgf Day3: HRC=%.4f err=%+.4f\n', ...
            out.hrc, out.hrc - 45);
    assert(out.hrc - 45 > 0.5, 'compliance leak not reproduced');
    o.correction_mode = 'estimated_ext';
    out = rockwell_cycle(o);
    fprintf('compliance 0.1um/kgf ext:  HRC=%.4f err=%+.4f\n', ...
            out.hrc, out.hrc - 45);
    assert(abs(out.hrc - 45) < 0.01, 'extended fit missed compliance');

    % 2. Hysteresis (extended leaves analytic -0.175).
    o = base; o.frame_compliance_mm_per_kgf = 5e-5;
    o.frame_hysteresis_frac = 0.05;
    o.correction_mode = 'estimated_ext';
    out = rockwell_cycle(o);
    fprintf('hysteresis 5%% ext: HRC=%.4f err=%+.4f (analytic -0.175)\n', ...
            out.hrc, out.hrc - 45);
    assert(abs((out.hrc - 45) - (-0.175)) < 0.01, ...
           'hysteresis residual off analytic value');

    % 3. Linear temperature ramp.
    o = base; o.thermal_mm_per_K = 0.003; o.temp_delta_K = 0.2;
    o.temp_profile = 'ramp';
    out = rockwell_cycle(o);
    fprintf('temp ramp 0.2K Day3: HRC=%.4f err=%+.4f\n', ...
            out.hrc, out.hrc - 45);
    assert(abs(out.hrc - 45) < 0.01, 'linear ramp not absorbed');

    % 4. Exponential thermal transient.
    o.temp_delta_K = 0.5; o.temp_profile = 'exp'; o.temp_tau_s = 6;
    out = rockwell_cycle(o);
    fprintf('temp exp 0.5K tau6 Day3: HRC=%.4f err=%+.4f\n', ...
            out.hrc, out.hrc - 45);
    assert(out.hrc - 45 > 0.3, 'thermal transient leak not reproduced');
    o.correction_mode = 'estimated_ext';
    out = rockwell_cycle(o);
    fprintf('temp exp ext: HRC=%.4f err=%+.4f\n', out.hrc, out.hrc - 45);
    assert(abs(out.hrc - 45) < 0.01, 'extended fit missed thermal');

    % 5. Combined.
    o = base; o.frame_compliance_mm_per_kgf = 5e-5;
    o.frame_hysteresis_frac = 0.05;
    o.thermal_mm_per_K = 0.003; o.temp_delta_K = 0.5;
    o.temp_profile = 'exp'; o.temp_tau_s = 6;
    o.correction_mode = 'estimated_ext';
    out = rockwell_cycle(o);
    fprintf('combined ext: HRC=%.4f err=%+.4f valid=%d\n', ...
            out.hrc, out.hrc - 45, out.valid);
    assert(abs((out.hrc - 45) - (-0.175)) < 0.01, ...
           'combined residual not hysteresis-only');

    fprintf('ALL FRAME/THERMAL TESTS PASSED\n');
end
