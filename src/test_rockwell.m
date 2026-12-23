%TEST_ROCKWELL Numeric checks for the Rockwell cycle model.
% Run:  octave --no-gui src/test_rockwell.m    (or in MATLAB)

here = fileparts(mfilename('fullpath'));
addpath(here);

% Known residual depth -> known HRC (noiseless, no drift)
for hrc_ref = [20 45 60]
    out = rockwell_cycle(struct('material_hrc',hrc_ref, ...
        'drift_mm_per_s',0, 'noise_mm',0));
    assert(abs(out.hrc - hrc_ref) < 1e-9, ...
        sprintf('HRC mismatch: ref %g got %g', hrc_ref, out.hrc));
    assert(abs(out.residual_depth_mm - (100-hrc_ref)*0.002) < 1e-9);
end
fprintf('PASS noiseless HRC: 20/45/60 HRC recovered exactly\n');

% Load sequence: preload 10, major 150, recovery back to 10 kgf
out = rockwell_cycle(struct());
assert(abs(max(out.load_kgf) - 150) < 1e-9);
assert(abs(out.load_kgf(end) - 10) < 1e-9);
assert(all(diff(unique(out.state,'stable')) == 1)); % states 1..6 in order
fprintf('PASS state sequence preload -> major -> recovery, 10/150/10 kgf\n');

% With drift+noise, corrected readout stays close to reference
out = rockwell_cycle(struct('material_hrc',45,'seed',42));
assert(abs(out.hrc - 45) < 0.5, sprintf('drift/noise HRC off: %g', out.hrc));
fprintf('PASS drift+noise corrected readout: %.2f HRC (ref 45)\n', out.hrc);

% Repeatability preview: 20 cycles, small specimen variation
readings = zeros(20,1);
for i = 1:20
    try, rng(1000+i,'twister'); catch, randn('state',1000+i); end
    specimen = 45 + 0.4*randn();
    o = rockwell_cycle(struct('material_hrc',specimen,'seed',2000+i));
    readings(i) = o.hrc;
end
fprintf('Repeatability preview (20 cycles): mean %.2f HRC, std %.2f HRC\n', ...
        mean(readings), std(readings));
assert(std(readings) < 1.0);
fprintf('ALL TESTS PASSED\n');
