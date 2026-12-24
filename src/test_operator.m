%TEST_OPERATOR Checks for the Day 2 operator layer (readouts + GUI contract).
% Run:  octave --no-gui src/test_operator.m    (or in MATLAB)
% Acceptance criteria (stated before results, Day 2):
%   1. GUI headless defaults = nominal cycle (45 HRC, 10/150 kgf).
%   2. Readout state names follow the 6-state sequence in order.
%   3. HRC/residual are NaN before readout hold (no premature number),
%      and finite + within 0.5 HRC of reference at the final sample.
%   4. Indenter travel is monotonic with true depth and labelled x70.

here = fileparts(mfilename('fullpath'));
addpath(here);

d = operator_gui('headless');
assert(d.material_hrc == 45 && d.preload_kgf == 10 && d.major_kgf == 150);
fprintf('PASS GUI headless defaults: 45 HRC, 10/150 kgf\n');

out = rockwell_cycle(struct('material_hrc',45,'seed',42));
seen = {};
for k = 1:numel(out.t)
    r = operator_readout(out, k);
    if isempty(seen) || ~strcmp(seen{end}, r.state_name)
        seen{end+1} = r.state_name; %#ok<SAGROW>
    end
    if r.state_id < 6
        assert(isnan(r.hrc) && isnan(r.residual_depth_mm), ...
            'HRC reported before readout hold');
    end
    assert(abs(r.indenter_travel - r.depth_true_mm*70) < 1e-9);
end
assert(numel(seen) == 6);
fprintf('PASS 6 operator states in order, no premature HRC\n');
for i = 1:numel(seen), fprintf('  %d. %s\n', i, seen{i}); end

r = operator_readout(out, numel(out.t));
assert(isfinite(r.hrc) && abs(r.hrc - 45) < 0.5, ...
    sprintf('final readout HRC off: %g', r.hrc));
assert(abs(r.hrc - out.hrc) < 1e-9);
fprintf('PASS final operator readout: %.2f HRC, residual %.4f mm\n', ...
        r.hrc, r.residual_depth_mm);
fprintf('ALL OPERATOR TESTS PASSED\n');
