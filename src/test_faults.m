%TEST_FAULTS Acceptance checks for Day 4 fault scenarios + fault flags.
% Run:  octave --no-gui src/test_faults.m    (or in MATLAB)
%
% Acceptance criteria (stated before results):
%  1. Nominal cycle (seed 42): valid, no fault codes.
%  2. Stuck sensor from 6 s: STUCK_SENSOR flagged, cycle invalid,
%     stuck start recovered within 0.1 s. (Unflagged, this cycle's
%     readout is wildly wrong -- that is the point of the flag.)
%  3. Overload 165 kgf (+10%, force tolerance is +/-1%): OVERLOAD
%     flagged, invalid. A +0.7% load (151 kgf, inside tolerance)
%     must NOT flag.
%  4. Slip 1 um at 10 s (the Day 3 blind spot, bias -0.47 HRC with
%     fit RMS only ~1.2x sigma): SLIP flagged by residual pattern,
%     invalid, slip time within 0.5 s, size within 0.4 um.
%  5. Disturbances are not faults: 1 um vibration @ 2 Hz and
%     quadratic thermal drift must not be labelled SLIP/STUCK/
%     OVERLOAD (a DISTURBANCE warning is allowed, cycle stays valid).
%  6. False alarms: over 100 nominal seeds, <= 5 invalid cycles.

here = fileparts(mfilename('fullpath'));
addpath(here);

% 1. Nominal
out = rockwell_cycle(struct('material_hrc',45,'seed',42));
fprintf('nominal: %.2f HRC valid=%d codes=%s\n', out.hrc, out.valid, ...
        strjoin(out.faults.codes,','));
assert(out.valid && strcmp(out.faults.codes{1},'OK'));

% 2. Stuck sensor
out = rockwell_cycle(struct('material_hrc',45,'seed',42, ...
                            'fault_type','stuck','fault_time_s',6));
fprintf('stuck@6s: readout %.2f HRC (unflagged would be trusted!) ', out.hrc);
fprintf('valid=%d codes=%s start=%.2f s dur=%.1f s\n', out.valid, ...
        strjoin(out.faults.codes,','), out.faults.stuck_start_s, ...
        out.faults.stuck_duration_s);
assert(out.faults.stuck && ~out.valid);
assert(abs(out.faults.stuck_start_s - 6) <= 0.1);

% 3. Overload, and inside-tolerance load must not flag
out = rockwell_cycle(struct('material_hrc',45,'seed',42, ...
                            'fault_type','overload','fault_size',15));
fprintf('overload 165 kgf: readout %.2f HRC valid=%d codes=%s (+%.1f%%)\n', ...
        out.hrc, out.valid, strjoin(out.faults.codes,','), ...
        out.faults.overload_pct);
assert(out.faults.overload && ~out.valid);
out = rockwell_cycle(struct('material_hrc',45,'seed',42,'major_kgf',151));
fprintf('load 151 kgf (+0.7%%, inside tol): valid=%d\n', out.valid);
assert(~out.faults.overload);

% 4. Slip 1 um at 10 s -- Day 3 blind spot
out = rockwell_cycle(struct('material_hrc',45,'seed',42, ...
    'fault_type','slip','fault_time_s',10,'fault_size',0.001));
fprintf('slip 1um@10s: readout %.2f HRC valid=%d codes=%s ', out.hrc, ...
        out.valid, strjoin(out.faults.codes,','));
fprintf('est %.2f um @ %.2f s, z=%.1f, RMS ratio=%.2f\n', ...
        1000*out.faults.slip_size_mm, out.faults.slip_time_s, ...
        out.faults.slip_z, out.faults.rms_ratio);
assert(out.faults.slip && ~out.valid);
assert(abs(out.faults.slip_time_s - 10) <= 0.5);
assert(abs(out.faults.slip_size_mm - 0.001) <= 0.0004);

% 5. Disturbances are warnings, not faults
scen = {'vibration 1um@2Hz', struct('vibration_mm',0.001); ...
        'thermal quad drift', struct('drift_quad_mm_per_s2',5e-6)};
for i = 1:size(scen,1)
    o = scen{i,2}; o.material_hrc = 45; o.seed = 42;
    out = rockwell_cycle(o);
    fprintf('%-20s %.2f HRC valid=%d codes=%s\n', scen{i,1}, out.hrc, ...
            out.valid, strjoin(out.faults.codes,','));
    assert(out.valid, scen{i,1});
end

% 6. False alarms over 100 nominal seeds
invalid = 0;
for i = 1:100
    out = rockwell_cycle(struct('material_hrc',45,'seed',7000+i));
    invalid = invalid + ~out.valid;
end
fprintf('nominal false alarms: %d/100 invalid\n', invalid);
assert(invalid <= 5);

% 7. Operator panel withholds a flagged cycle's hardness number
out = rockwell_cycle(struct('material_hrc',45,'seed',42, ...
                            'fault_type','slip','fault_size',0.002));
r = operator_readout(out, numel(out.t));
fprintf('operator readout flagged cycle: valid=%d hrc=%g codes=%s\n', ...
        r.valid, r.hrc, strjoin(r.fault_codes,','));
assert(~r.valid && isnan(r.hrc));

fprintf('ALL FAULT TESTS PASSED\n');
