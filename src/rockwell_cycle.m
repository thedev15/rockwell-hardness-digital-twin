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
%     correction_mode 'estimated' (default, Day 3: joint least-squares
%                    drift estimation from the signal, estimate_drift.m),
%                    'calibrated' (Day 1/2: subtract the believed rate
%                    calibrated_drift_mm_per_s, default 2e-5),
%                    'preload' (naive preload-hold slope), 'none'
%   Disturbance opts (Day 3 scenario suite, all default 0 / nominal):
%     drift_quad_mm_per_s2 quadratic (thermal) drift term
%     vibration_mm / vibration_hz  sinusoidal depth disturbance
%     step_mm / step_time_s        sudden sensor offset (slip) at a time
%     elastic_mm / creep_mm        true specimen elastic recovery / creep
%                                  (estimator still assumes 0.040 / 0.002)
%   Fault opts (Day 4 fault scenarios, default 'none'):
%     fault_type  'none' | 'stuck' | 'overload' | 'slip'
%     fault_time_s  stuck freeze time / slip time   (default 6 / 10)
%     residual_scale true residual depth scale (Day 6 cone error, def 1)
%     tail_mm/tail_tau_s viscoelastic recovery tail after unload (def 0)
%   Frame/temperature opts (Day 9, all default 0 / nominal):
%     frame_compliance_mm_per_kgf elastic frame deflection per kgf;
%                    apparent depth += C*load(t). NOT cancelled by the
%                    preload datum/readout in the Day 3 estimator: the
%                    0-2 s preload-ramp segment leaks into the residual
%                    (+0.79 HRC at C = 0.1 um/kgf, Day 9). The extended
%                    estimator absorbs it exactly via a datum-shape
%                    basis; block calibration also absorbs it (constant
%                    offset at fixed load).
%     frame_hysteresis_frac fraction of the peak compliance swing
%                    C*(major-preload) that does NOT recover on unload
%                    (anvil seating / joint slip): extra apparent depth
%                    ramping in over recovery, persisting at readout.
%     thermal_mm_per_K frame/indenter-column expansion per kelvin
%                    (steel alpha*L ~ 12e-6/K * 250 mm = 0.003 mm/K)
%     temp_delta_K   temperature change over the cycle (K)
%     temp_profile   'ramp' linear in t (absorbed by drift term) or
%                    'exp' exponential approach, tau = temp_tau_s
%                    (curved: leaks past a linear drift fit)
%     correction_mode 'estimated_auto' (Day 10, GUI default) uses
%                    estimate_drift 'auto': F-test chooses Day 3 vs
%                    extended per cycle; out.estimator_selected and
%                    out.estimator_f_stat record the choice.
%                    'estimated_ext' uses estimate_drift 'full_ext'
%                    (datum-shape + thermal bases, unknown amplitudes;
%                    hysteresis remains unidentifiable, see Day 9)
%     fault_size    slip step mm (default 0.001) or overload extra
%                   kgf above nominal major (default 15, i.e. 165 kgf)
%   Every cycle is screened by detect_faults.m: out.faults holds the
%   flags and out.valid is false when a fault is flagged -- a flagged
%   reading must be withheld, not trusted. Overload deepens the true
%   residual depth by sqrt(load ratio) (cone area ~ depth^2, labelled
%   synthetic); a stuck sensor freezes depth_meas exactly.

    if nargin < 1, opts = struct(); end
    o = struct('material_hrc',45,'preload_kgf',10,'major_kgf',150, ...
               'drift_mm_per_s',2e-5,'noise_mm',3e-4,'seed',42,'dt',0.05, ...
               'correction_mode','estimated','calibrated_drift_mm_per_s',2e-5,'drift_quad_mm_per_s2',0, ...
               'vibration_mm',0,'vibration_hz',2,'step_mm',0, ...
               'step_time_s',10,'elastic_mm',0.040,'creep_mm',0.002, ...
               'fault_type','none','fault_time_s',NaN,'fault_size',NaN, ...
               'residual_scale',1,'tail_mm',0,'tail_tau_s',3, ...
               'frame_compliance_mm_per_kgf',0,'frame_hysteresis_frac',0, ...
               'thermal_mm_per_K',0,'temp_delta_K',0, ...
               'temp_profile','ramp','temp_tau_s',6);
    f = fieldnames(opts);
    for i = 1:numel(f), o.(f{i}) = opts.(f{i}); end

    seed_rng(o.seed);

    % Day 4 fault injection setup.
    if strcmp(o.fault_type,'overload')
        if isnan(o.fault_size), o.fault_size = 15; end
        o.major_kgf = 150 + o.fault_size;
    elseif strcmp(o.fault_type,'slip')
        if isnan(o.fault_time_s), o.fault_time_s = 10; end
        if isnan(o.fault_size), o.fault_size = 0.001; end
    elseif strcmp(o.fault_type,'stuck')
        if isnan(o.fault_time_s), o.fault_time_s = 6; end
    elseif ~strcmp(o.fault_type,'none')
        error('rockwell_cycle:badFault','unknown fault_type %s', ...
              o.fault_type);
    end

    % Residual depth implied by the specimen hardness (mm, below datum).
    h_residual_ref = (100 - o.material_hrc) * 0.002;
    h_preload = 0.020;          % absolute depth under preload (datum depth)
    h_elastic = o.elastic_mm;   % elastic depth recovered on unloading
    h_creep   = o.creep_mm;     % extra depth during major-load dwell

    % Phase timetable [start_s, end_s, state_id]
    % 1 preload ramp, 2 preload hold (datum), 3 major-load ramp,
    % 4 dwell, 5 recovery (unload to preload), 6 readout hold
    phases = [0 2 1; 2 4 2; 4 9 3; 9 13 4; 13 15 5; 15 18 6];
    t = (0:o.dt:18)';
    n = numel(t);
    load = zeros(n,1); depth_true = zeros(n,1); state = zeros(n,1);

    h_residual_true = h_residual_ref * o.residual_scale; % Day 6 cone-geometry error
    if strcmp(o.fault_type,'overload')
        h_residual_true = h_residual_ref * sqrt(o.major_kgf/150);
    end
    h_max = h_preload + h_residual_true + h_elastic;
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
            depth_true(k) = h_preload + h_residual_true; state(k) = 6;
        end
    end

    % Depth sensor: drift (linear + optional quadratic thermal term),
    % vibration, step offset, Gaussian noise.
    drift = o.drift_mm_per_s * t + o.drift_quad_mm_per_s2 * t.^2;
    disturbance = o.vibration_mm * sin(2*pi*o.vibration_hz*t) + ...
                  o.step_mm * double(t >= o.step_time_s);
    tail = o.tail_mm * exp(-max(t-13,0)/o.tail_tau_s) .* double(t>=13);
    % Day 9 frame + temperature apparent-depth terms.
    frame = o.frame_compliance_mm_per_kgf * load;
    hyst_shape = zeros(n,1);
    mh = (t >= 13) & (t < 15);
    hyst_shape(mh) = smoothstep((t(mh) - 13) / 2);
    hyst_shape(t >= 15) = 1;
    frame = frame + o.frame_hysteresis_frac * ...
        o.frame_compliance_mm_per_kgf * (o.major_kgf - o.preload_kgf) ...
        * hyst_shape;
    if strcmp(o.temp_profile, 'exp')
        temp_shape = 1 - exp(-t / o.temp_tau_s);
        temp_shape = temp_shape / (1 - exp(-18 / o.temp_tau_s));
    elseif strcmp(o.temp_profile, 'ramp')
        temp_shape = t / 18;
    else
        error('rockwell_cycle:badTemp', ...
              'unknown temp_profile %s', o.temp_profile);
    end
    thermal = o.thermal_mm_per_K * o.temp_delta_K * temp_shape;
    depth_meas = depth_true + drift + disturbance + tail + frame + ...
                 thermal + o.noise_mm * randn(n,1);
    if strcmp(o.fault_type,'slip')
        depth_meas = depth_meas + o.fault_size * double(t >= o.fault_time_s);
    elseif strcmp(o.fault_type,'stuck')
        k0 = find(t >= o.fault_time_s, 1);
        depth_meas(k0:end) = depth_meas(k0);  % frozen ADC value, exact
    end

    % Drift correction. 'estimated' (Day 3) recovers drift + residual
    % jointly from the signal; 'calibrated' is the Day 1/2 method that
    % assumes the drift rate is already known exactly.
    drift_est = NaN; fit_rms = NaN;
    estimator_selected = o.correction_mode; estimator_f_stat = NaN;
    switch o.correction_mode
        case {'estimated', 'estimated_ext', 'estimated_auto'}
            if strcmp(o.correction_mode, 'estimated_ext')
                est = estimate_drift(t, depth_meas, 'full_ext');
            elseif strcmp(o.correction_mode, 'estimated_auto')
                est = estimate_drift(t, depth_meas, 'auto');
            else
                est = estimate_drift(t, depth_meas, 'full');
            end
            estimator_selected = est.selected_mode;
            estimator_f_stat = est.f_stat;
            drift_est = est.drift_mm_per_s;  fit_rms = est.resid_rms_mm;
            depth_corr = depth_meas - drift_est * t;
            datum = mean(depth_corr(t>=3 & t<4));
            h_residual = est.residual_depth_mm;
        case 'preload'
            est = estimate_drift(t, depth_meas, 'preload');
            drift_est = est.drift_mm_per_s;
            depth_corr = depth_meas - drift_est * t;
            datum = mean(depth_corr(t>=3 & t<4));
            h_residual = est.residual_depth_mm;
        case 'calibrated'
            drift_est = o.calibrated_drift_mm_per_s; % believed rate
            depth_corr = depth_meas - drift_est * t;
            datum = mean(depth_corr(t>=3 & t<4));
            h_residual = mean(depth_corr(t>=16)) - datum;
        case 'none'
            depth_corr = depth_meas;
            datum = mean(depth_corr(t>=3 & t<4));
            h_residual = mean(depth_corr(t>=16)) - datum;
        otherwise
            error('rockwell_cycle:badMode', ...
                  'unknown correction_mode %s', o.correction_mode);
    end
    hrc = 100 - h_residual / 0.002;

    % Day 4: screen every cycle; flagged readings are invalid.
    faults = detect_faults(t, load, depth_meas);

    out = struct('t',t,'load_kgf',load,'state',state, ...
        'depth_true_mm',depth_true,'depth_meas_mm',depth_meas, ...
        'frame_mm',frame,'thermal_mm',thermal, ...
        'depth_corr_mm',depth_corr,'datum_mm',datum, ...
        'drift_est_mm_per_s',drift_est,'fit_resid_rms_mm',fit_rms, ...
        'estimator_selected',estimator_selected, ...
        'estimator_f_stat',estimator_f_stat, ...
        'residual_depth_mm',h_residual,'residual_ref_mm',h_residual_ref, ...
        'faults',faults,'valid',faults.valid, ...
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
