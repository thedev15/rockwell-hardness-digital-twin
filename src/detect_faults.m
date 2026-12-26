function f = detect_faults(t, load_kgf, depth_meas_mm, opts)
%DETECT_FAULTS Fault flags for one Rockwell cycle (Day 4, EQ-004).
%   f = detect_faults(t, load_kgf, depth_meas_mm) inspects the load and
%   depth channels and returns flags instead of letting a faulty cycle
%   silently produce a hardness number. A flagged cycle is INVALID:
%   the reading must be withheld / the test repeated, not "corrected"
%   into a plausible-looking value.
%
%   Detectors (each fault gets the cheapest detector that can see it):
%     OVERLOAD  load channel: max load exceeds nominal major load by
%               more than the +/-1% force tolerance used in direct
%               verification (ISO 6508-2 / ASTM E18 family).
%     STUCK     depth channel repeats the identical value for >= 0.5 s
%               (a live sensor with noise never does this).
%     SLIP      matched filter on the Day 3 joint-fit residual: scan a
%               step basis over candidate slip times, take the best
%               normalised score z. Flag only if z > 4 AND the step
%               model beats the disturbance alternatives (quadratic
%               thermal drift, sinusoidal vibration 0.5-5 Hz) by a
%               chi-square margin of 10 -- otherwise a thermal drift
%               or vibration would be mislabelled as a slip. Day 3
%               showed fit RMS alone is a weak slip detector (1 um
%               slip: RMS only ~1.2x noise sigma, HRC bias -0.47);
%               the residual *pattern* is far more sensitive.
%     DISTURBANCE (warning only, cycle stays valid): residual RMS
%               > 1.8x estimated noise sigma, or a strong vibration /
%               thermal alternative model. The reading is usable but
%               its uncertainty is larger than nominal.
%
%   Noise sigma is estimated from the signal itself (robust MAD of
%   first differences over the 2-4 s preload hold), not assumed known.
%
%   opts fields (optional): nominal_major_kgf (150),
%   force_tol_frac (0.01), stuck_min_s (0.5), slip_z_min (4),
%   slip_margin (10).
%
%   Returns struct: overload, stuck, slip, disturbance (logical),
%   valid (logical, false if any fault flag), codes (cellstr of fault
%   codes), max_load_kgf, overload_pct, stuck_start_s,
%   stuck_duration_s, slip_time_s, slip_size_mm, slip_z,
%   resid_rms_mm, sigma_est_mm, rms_ratio, quad_score, vib_score.

    if nargin < 4, opts = struct(); end
    o = struct('nominal_major_kgf',150,'force_tol_frac',0.01, ...
               'stuck_min_s',0.5,'slip_z_min',4,'slip_margin',10);
    fn = fieldnames(opts);
    for i = 1:numel(fn), o.(fn{i}) = opts.(fn{i}); end

    t = t(:); load_kgf = load_kgf(:); y = depth_meas_mm(:);
    dt = median(diff(t));

    % --- noise sigma from preload-hold first differences (robust) ---
    m = (t >= 2) & (t < 4);
    d = diff(y(m));
    mad = median(abs(d - median(d)));
    sigma = max(1.4826 * mad / sqrt(2), 5e-5);  % floor: stuck-early guard

    % --- OVERLOAD: force channel vs verification tolerance ---
    max_load = max(load_kgf);
    overload = max_load > o.nominal_major_kgf * (1 + o.force_tol_frac);
    overload_pct = 100 * (max_load / o.nominal_major_kgf - 1);

    % --- STUCK: longest run of identical depth values ---
    same = [false; diff(y) == 0];
    best_len = 0; best_end = 0; run_len = 0;
    for k = 1:numel(y)
        if same(k), run_len = run_len + 1; else, run_len = 0; end
        if run_len > best_len, best_len = run_len; best_end = k; end
    end
    stuck_duration = best_len * dt;   % span covered by repeats
    stuck = stuck_duration >= o.stuck_min_s - 1e-9;
    if best_len > 0
        stuck_start = t(best_end - best_len);
    else
        stuck_start = NaN;
    end

    % --- residual of the Day 3 joint fit (analytical redundancy) ---
    [base, cr, ce, cc] = cycle_shape(t);
    A = [cr, ce, cc, t, ones(size(t))];
    [Q, ~] = qr(A, 0);
    r = (y - base) - Q * (Q' * (y - base));
    resid_rms = sqrt(mean(r.^2));

    % --- SLIP: step matched filter, vs disturbance alternatives ---
    cand = (1.0:0.25:17.0)';
    slip_z = 0; slip_time = NaN; slip_size = NaN;
    for i = 1:numel(cand)
        s = double(t >= cand(i));
        sp = s - Q * (Q' * s);
        nrm = norm(sp);
        if nrm < 1e-9, continue; end
        z = (r' * sp) / (sigma * nrm);
        if abs(z) > abs(slip_z)
            slip_z = z; slip_time = cand(i);
            slip_size = (r' * sp) / (nrm^2);  % LS step size, mm
        end
    end
    % Alternative 1: quadratic thermal drift basis.
    q = t.^2; qp = q - Q * (Q' * q);
    quad_score = ((r' * qp) / (sigma * norm(qp)))^2;
    % Alternative 2: sinusoidal vibration, frequency scan.
    vib_score = 0;
    for fr = 0.5:0.25:5.0
        M = [sin(2*pi*fr*t), cos(2*pi*fr*t)];
        Mp = M - Q * (Q' * M);
        [Qm, ~] = qr(Mp, 0);
        vib_score = max(vib_score, sum((Qm' * r).^2) / sigma^2);
    end
    step_score = slip_z^2;
    slip = (abs(slip_z) > o.slip_z_min) && ...
           (step_score > quad_score + o.slip_margin) && ...
           (step_score > vib_score + o.slip_margin);
    % A stuck sensor also produces a step-like residual; the stuck
    % flag is the specific diagnosis, do not double-label it a slip.
    if stuck, slip = false; end

    % --- DISTURBANCE warning (valid, but noisier than nominal) ---
    disturbance = (resid_rms > 1.8 * sigma) || ...
                  (vib_score > 100) || (quad_score > 25);

    codes = {};
    if overload, codes{end+1} = 'OVERLOAD'; end
    if stuck,    codes{end+1} = 'STUCK_SENSOR'; end
    if slip,     codes{end+1} = 'SLIP'; end
    if disturbance && isempty(codes), codes{end+1} = 'DISTURBANCE'; end
    if isempty(codes), codes = {'OK'}; end

    f = struct('overload',overload,'stuck',stuck,'slip',slip, ...
        'disturbance',disturbance, ...
        'valid',~(overload || stuck || slip),'codes',{codes}, ...
        'max_load_kgf',max_load,'overload_pct',overload_pct, ...
        'stuck_start_s',stuck_start,'stuck_duration_s',stuck_duration, ...
        'slip_time_s',slip_time,'slip_size_mm',slip_size, ...
        'slip_z',slip_z,'resid_rms_mm',resid_rms, ...
        'sigma_est_mm',sigma,'rms_ratio',resid_rms/sigma, ...
        'quad_score',quad_score,'vib_score',vib_score);
end

function [base, cr, ce, cc] = cycle_shape(t)
%CYCLE_SHAPE Same phase timetable as rockwell_cycle.m / estimate_drift.m.
    h_preload = 0.020;
    base = zeros(size(t)); cr = zeros(size(t));
    ce = zeros(size(t));   cc = zeros(size(t));
    for k = 1:numel(t)
        tk = t(k);
        if tk < 2
            base(k) = h_preload * smoothstep(tk/2);
        elseif tk < 4
            base(k) = h_preload;
        elseif tk < 9
            s = smoothstep((tk-4)/5);
            base(k) = h_preload;  cr(k) = s;  ce(k) = s;
        elseif tk < 13
            base(k) = h_preload;  cr(k) = 1;  ce(k) = 1;
            cc(k) = smoothstep((tk-9)/4);
        elseif tk < 15
            s = smoothstep((tk-13)/2);
            base(k) = h_preload;  cr(k) = 1;
            ce(k) = 1 - s;        cc(k) = 1 - s;
        else
            base(k) = h_preload;  cr(k) = 1;
        end
    end
end

function s = smoothstep(x)
    x = min(max(x,0),1);
    s = x.*x.*(3-2*x);
end
