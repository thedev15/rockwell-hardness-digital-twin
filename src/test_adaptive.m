function test_adaptive()
%TEST_ADAPTIVE Day 10 checks: adaptive estimator selection (F-test).
%   Acceptance criteria stated before results (Monte Carlo version in
%   python/adaptive_estimator_scenarios.py: nominal RMSE 0.118 vs
%   always-extended 0.162, false-select 0.9%; thermal 0.5 K bias
%   +0.48 -> +0.015; mixed population beats both fixed estimators).
%   Noiseless cycles here isolate the selection logic:
%   1. Nominal noiseless: F ~ 0, selects 'full', exact HRC.
%   2. Thermal transient 0.5 K tau 6 noiseless: selects 'full_ext',
%      |error| < 0.01 (Day 3 fixed leaks > +0.3, Day 9 test).
%   3. Compliance 0.1 um/kgf noiseless: selects 'full_ext',
%      |error| < 0.01.
%   4. GUI headless defaults carry estimator_mode 'auto'.

    base = struct('material_hrc',45,'noise_mm',0,'drift_mm_per_s',0, ...
                  'correction_mode','estimated_auto');

    out = rockwell_cycle(base);
    fprintf('nominal auto: selected=%s F=%.2f HRC=%.4f\n', ...
            out.estimator_selected, out.estimator_f_stat, out.hrc);
    assert(strcmp(out.estimator_selected,'full'), ...
           'nominal cycle should select Day 3 model');
    assert(abs(out.hrc - 45) < 0.01, 'nominal auto HRC off');

    o = base; o.thermal_mm_per_K = 0.003; o.temp_delta_K = 0.5;
    o.temp_profile = 'exp'; o.temp_tau_s = 6;
    out = rockwell_cycle(o);
    fprintf('thermal auto: selected=%s F=%.1f HRC=%.4f\n', ...
            out.estimator_selected, out.estimator_f_stat, out.hrc);
    assert(strcmp(out.estimator_selected,'full_ext'), ...
           'thermal cycle should select extended model');
    assert(abs(out.hrc - 45) < 0.01, 'thermal auto HRC off');

    o = base; o.frame_compliance_mm_per_kgf = 1e-4;
    out = rockwell_cycle(o);
    fprintf('compliance auto: selected=%s F=%.1f HRC=%.4f\n', ...
            out.estimator_selected, out.estimator_f_stat, out.hrc);
    assert(strcmp(out.estimator_selected,'full_ext'), ...
           'compliance cycle should select extended model');
    assert(abs(out.hrc - 45) < 0.01, 'compliance auto HRC off');

    d = operator_gui('headless');
    assert(strcmp(d.estimator_mode,'auto'), 'GUI default not auto');
    fprintf('GUI headless estimator_mode=%s\n', d.estimator_mode);

    fprintf('ALL ADAPTIVE TESTS PASSED\n');
end
