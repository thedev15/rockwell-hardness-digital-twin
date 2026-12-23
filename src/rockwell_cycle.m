function out = rockwell_cycle(opts)
%ROCKWELL_CYCLE Digital twin of one Rockwell C-scale hardness cycle.
%   State sequence: preload -> major load -> dwell -> recovery (unload to
%   preload) -> readout. Depth sensor model includes linear drift + noise;
%   a basic drift correction subtracts the calibrated drift estimate.
%
%   Rockwell C basics: 10 kgf preload, 150 kgf total major load, diamond
%   cone indenter. HRC = 100 - residual_depth_mm / 0.002, where residual
%   depth is measured under preload after the major load is removed,
%   relative to the preload datum.
%
%   opts fields (all optional):
%     material_hrc   reference hardness of the specimen      (default 45)
%     preload_kgf    preload                                 (default 10)
%     major_kgf      total major load                        (default 150)
%     drift_mm_per_s depth-sensor linear drift rate          (default 2e-5)
%     noise_mm       depth-sensor noise std. deviation       (default 3e-4)
%     seed           RNG seed for repeatable noise           (default 42)
%     dt             sample interval, s                      (default 0.05)

    if nargin < 1, opts = struct(); end
    o = struct('material_hrc',45,'preload_kgf',10,'major_kgf',150, ...
               'drift_mm_per_s',2e-5,'noise_mm',3e-4,'seed',42,'dt',0.05);
    f = fieldnames(opts);
    for i = 1:numel(f), o.(f{i}) = opts.(f{i}); end

    seed_rng(o.seed);

    % Residual depth implied by the specimen hardness (mm, below datum).
    h_residual_ref = (100 - o.material_hrc) * 0.002;
    h_preload = 0.020;          % absolute depth under preload (datum depth)
    h_elastic = 0.040;          % elastic depth recovered on unloading
    h_creep   = 0.002;          % extra depth during major-load dwell

    % Phase timetable [start_s, end_s, state_id]
    % 1 preload ramp, 2 preload hold (datum), 3 major-load ramp,
    % 4 dwell, 5 recovery (unload to preload), 6 readout hold
    phases = [0 2 1; 2 4 2; 4 9 3; 9 13 4; 13 15 5; 15 18 6];
    t = (0:o.dt:18)';
    n = numel(t);
    load = zeros(n,1); depth_true = zeros(n,1); state = zeros(n,1);

    h_max = h_preload + h_residual_ref + h_elastic;
    for k = 1:n
        tk = t(k);
        if tk < 2        % preload ramp, smooth approach
            s = smoothstep(tk/2);
            load(k) = o.preload_kgf * s;
            depth_true(k) = h_preload * s;              state(k) = 1;
        elseif tk < 4    % preload hold: datum established
            load(k) = o.preload_kgf;
            depth_true(k) = h_preload;                  state(k) = 2;
        elseif tk < 9    % major-load ramp
            s = smoothstep((tk-4)/5);
            load(k) = o.preload_kgf + (o.major_kgf-o.preload_kgf)*s;
            depth_true(k) = h_preload + (h_max-h_preload)*s; state(k) = 3;
        elseif tk < 13   % dwell under major load (creep)
            load(k) = o.major_kgf;
            depth_true(k) = h_max + h_creep*smoothstep((tk-9)/4); state(k) = 4;
        elseif tk < 15   % recovery: major load removed, back to preload
            s = smoothstep((tk-13)/2);
            load(k) = o.major_kgf - (o.major_kgf-o.preload_kgf)*s;
            depth_true(k) = (h_max+h_creep) - (h_elastic+h_creep)*s; state(k) = 5;
        else             % readout hold under preload
            load(k) = o.preload_kgf;
            depth_true(k) = h_preload + h_residual_ref; state(k) = 6;
        end
    end

    % Depth sensor: linear drift + Gaussian noise; basic correction.
    drift = o.drift_mm_per_s * t;
    depth_meas = depth_true + drift + o.noise_mm * randn(n,1);
    depth_corr = depth_meas - drift;   % calibrated drift estimate removed

    % Datum = mean corrected depth over the last second of preload hold.
    datum = mean(depth_corr(t>=3 & t<4));
    % Residual = mean corrected depth over readout hold, minus datum.
    h_residual = mean(depth_corr(t>=16)) - datum;
    hrc = 100 - h_residual / 0.002;

    out = struct('t',t,'load_kgf',load,'state',state, ...
        'depth_true_mm',depth_true,'depth_meas_mm',depth_meas, ...
        'depth_corr_mm',depth_corr,'datum_mm',datum, ...
        'residual_depth_mm',h_residual,'residual_ref_mm',h_residual_ref, ...
        'hrc',hrc,'opts',o);
end

function s = smoothstep(x)
    x = min(max(x,0),1);
    s = x.*x.*(3-2*x);
end

function seed_rng(seed)
    try
        rng(seed, 'twister');          % MATLAB / newer Octave
    catch
        rand('twister', seed);         % older GNU Octave fallback
        randn('state', seed);
    end
end
