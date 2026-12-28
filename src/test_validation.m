function test_validation()
%TEST_VALIDATION Day 6 checks: sweep linearity, mismatch bias,
%   two-point calibration, out-of-range flags.
%   Acceptance criteria stated before results (see
%   python/validation_sweep.py for the 110,000-cycle version):
%   nominal |bias| <= 0.15 HRC at 20/45/70 (small-n Octave check,
%   SE ~0.02); cone +1% bias at 20 HRC within 0.15 of the analytic
%   -0.80 HRC; two-point calibration (25/65 blocks) cuts max |bias|
%   below 0.15 HRC; readings at 10/80 HRC flagged out of range,
%   45 HRC in range. Synthetic benchmark only.

    refs = [20 45 70];
    nom = validation_sweep(refs, 50, struct());
    for i = 1:numel(refs)
        fprintf('nominal %g HRC: bias %+.3f std %.3f\n', ...
                refs(i), nom(i).bias_hrc, nom(i).std_hrc);
        assert(abs(nom(i).bias_hrc) <= 0.15, 'nominal bias too large');
        assert(nom(i).std_hrc > 0.05 && nom(i).std_hrc < 0.25, ...
               'nominal std out of expected band');
    end

    cone = validation_sweep([20 25 45 65 70], 50, ...
                            struct('residual_scale', 1.01));
    fprintf('cone +1%% bias at 20 HRC: %+.3f (analytic -0.80)\n', ...
            cone(1).bias_hrc);
    assert(abs(cone(1).bias_hrc - (-0.80)) <= 0.15, ...
           'cone-error bias off analytic prediction');
    assert(cone(1).bias_hrc < cone(5).bias_hrc, ...
           'proportional error must grow toward the soft end');

    % Two-point bracketing-block calibration from 25/65 block means.
    x = [cone(2).mean_hrc, cone(4).mean_hrc];
    y = [25, 65];
    a = (y(2) - y(1)) / (x(2) - x(1));
    b = y(1) - a * x(1);
    cal_bias = a * [cone.mean_hrc] + b - [cone.ref_hrc];
    fprintf('two-point cal a=%.5f b=%+.3f max|bias| %.3f\n', ...
            a, b, max(abs(cal_bias)));
    assert(max(abs(cal_bias)) <= 0.15, 'calibration did not remove slope');

    v10 = validate_reading(10); v45 = validate_reading(45);
    v80 = validate_reading(80);
    assert(~v10.in_range && strcmp(v10.flag, 'BELOW_HRC_RANGE'));
    assert(v45.in_range && isempty(v45.flag));
    assert(~v80.in_range && strcmp(v80.flag, 'ABOVE_HRC_RANGE'));

    fprintf('ALL VALIDATION TESTS PASSED\n');
end
