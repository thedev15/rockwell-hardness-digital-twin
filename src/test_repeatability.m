%TEST_REPEATABILITY Day 5 acceptance checks (criteria stated first).
%   1. Exact unit case: readings [44 45 46 45 45] vs 45 HRC give
%      bias 0, group range 2, range limit max(0.02*55,0.8)=1.1, so the
%      single group must FAIL the range limit (pass rate 0).
%   2. Monte Carlo in Octave: 60 nominal cycles at 45 HRC (unknown
%      drift per cycle, estimated correction, fault screening on):
%      valid readings have |bias| <= 0.2 HRC and std <= 0.30 HRC.
%   3. Range grows with group size: same readings grouped by 20 have
%      a larger mean range than grouped by 5 (ranges at different n
%      are not comparable -- the reporting trap Day 5 documents).
%   The large-sample distribution (10,000 cycles/block) is the
%   vectorised Python mirror: python/repeatability_scenarios.py.

% 1. exact unit case
s = repeatability_stats([44 45 46 45 45], 45, 5);
assert(abs(s.bias_hrc) < 1e-12, 'unit bias');
assert(abs(s.group_range_mean_hrc - 2) < 1e-12, 'unit range');
assert(abs(s.range_limit_hrc - 1.1) < 1e-12, 'unit range limit');
assert(s.group_pass_rate == 0, 'unit group must fail range limit');
fprintf('PASS exact unit case: bias 0, range 2.0 > limit 1.1, fail\n');

% 2. Monte Carlo nominal cycles, unknown drift each cycle
n = 60;
hrc = nan(n, 1); valid = false(n, 1);
for i = 1:n
    drift = -1e-4 + 3e-4 * mod(i * 0.6180339887, 1);  % deterministic sweep
    out = rockwell_cycle(struct('seed', 5000 + i, ...
                                'drift_mm_per_s', drift));
    hrc(i) = out.hrc; valid(i) = out.valid;
end
s5 = repeatability_stats(hrc(valid), 45, 5);
fprintf(['60 cycles: valid %d/%d, bias %+.3f HRC, std %.3f HRC, ' ...
         '5-group range mean %.3f HRC, pass %.1f%%\n'], ...
        sum(valid), n, s5.bias_hrc, s5.std_hrc, ...
        s5.group_range_mean_hrc, 100 * s5.group_pass_rate);
assert(abs(s5.bias_hrc) <= 0.2, 'Monte Carlo bias criterion');
assert(s5.std_hrc <= 0.30, 'Monte Carlo std criterion');

% 3. range vs group size on the same readings
s20 = repeatability_stats(hrc(valid), 45, 20);
fprintf('mean range: groups of 5 = %.3f HRC, groups of 20 = %.3f HRC\n', ...
        s5.group_range_mean_hrc, s20.group_range_mean_hrc);
assert(s20.group_range_mean_hrc > s5.group_range_mean_hrc, ...
       'range must grow with group size');
fprintf('PASS range grows with group size (compare only equal n)\n');
fprintf('ALL REPEATABILITY TESTS PASSED\n');
