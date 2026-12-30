function test_guardband()
%TEST_GUARDBAND Day 8 checks: guard-banded three-zone range decision.
%   Acceptance criteria stated before results (see
%   python/guardband_scenarios.py for the 920,000-session version):
%   u(single)=0.2068 HRC and w=0.340 HRC from the Day 7 budget;
%   45 HRC CONFIRMED_IN; 10/80 CONFIRMED_OUT; readings at exactly
%   20 and 70 BORDERLINE_RETEST (not a coin-flip binary verdict);
%   mean-of-5 guard width shrinks <15% vs single (certificate
%   floor); Day 6 in_range/flag semantics unchanged.

    v45 = validate_reading(45);
    fprintf('u=%.4f w=%.4f status45=%s\n', v45.u_hrc, ...
            v45.guard_w_hrc, v45.status);
    assert(abs(v45.u_hrc - 0.2068) < 0.001, 'u off Day 7 budget');
    assert(abs(v45.guard_w_hrc - 0.340) < 0.005, 'guard width wrong');
    assert(strcmp(v45.status, 'CONFIRMED_IN') && v45.in_range);

    v10 = validate_reading(10); v80 = validate_reading(80);
    assert(strcmp(v10.status, 'CONFIRMED_OUT'));
    assert(strcmp(v80.status, 'CONFIRMED_OUT'));
    assert(~v10.in_range && strcmp(v10.flag, 'BELOW_HRC_RANGE'));
    assert(~v80.in_range && strcmp(v80.flag, 'ABOVE_HRC_RANGE'));

    v20 = validate_reading(20); v70 = validate_reading(70);
    assert(strcmp(v20.status, 'BORDERLINE_RETEST'));
    assert(strcmp(v70.status, 'BORDERLINE_RETEST'));

    v5 = validate_reading(45, [], struct('n', 5));
    shrink = 1 - v5.guard_w_hrc / v45.guard_w_hrc;
    fprintf('w1=%.4f w5=%.4f shrink=%.1f%%\n', ...
            v45.guard_w_hrc, v5.guard_w_hrc, 100 * shrink);
    assert(shrink > 0 && shrink < 0.15, 'averaging shrink off band');

    fprintf('ALL GUARDBAND TESTS PASSED\n');
end
