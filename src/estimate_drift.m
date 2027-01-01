function est = estimate_drift(t, depth_meas, mode)
%ESTIMATE_DRIFT Estimate depth-sensor drift from the signal itself.
%   est = estimate_drift(t, depth_meas) fits the whole 18 s cycle with a
%   joint linear least-squares model
%
%       depth_meas = base(t) + residual*cr(t) + elastic*ce(t)
%                    + creep*cc(t) + drift*t + offset
%
%   where base(t) is the known preload-datum profile (0.020 mm) and
%   cr/ce/cc are the known time shapes of residual depth, elastic
%   recovery and dwell creep. Residual, elastic recovery, creep, drift
%   rate and sensor offset are estimated together, so neither a
%   calibrated drift rate nor exact specimen parameters are assumed.
%   (First version fixed elastic/creep at nominal: a +30% elastic
%   mismatch then biased HRC by -11.4 -- measured, then fixed by
%   estimating them; cost is HRC std 0.039 -> ~0.11, still far inside
%   the +/-0.5 HRC depth-accuracy target of ASTM E18 / ISO 6508.)
%   This is the model-based state-estimation step a digital twin adds
%   over a forward simulator.
%
%   est = estimate_drift(t, depth_meas, mode) with mode:
%     'full'    joint full-cycle fit (default, Day 3 method)
%     'full_ext' Day 9 extended fit: 'full' plus two extra basis shapes
%               with unknown amplitudes -- the preload datum profile
%               shape (absorbs elastic frame compliance exactly:
%               C*load(t) = 10C*datum_shape + 140C*elastic_shape) and
%               exponential thermal expansion (1-exp(-t/6s), frame /
%               indenter column warming). Frame hysteresis gets NO
%               basis: its shape satisfies cr = ce + hyst exactly, so
%               it is unidentifiable from residual + elastic in a
%               single cycle (Day 9); only block calibration or a
%               load-variation experiment can see it. Cost of the two
%               extra bases: HRC sigma 0.114 -> 0.160 at 0.3 um noise.
%     'auto'    Day 10 adaptive selection: fit 'full' and 'full_ext',
%               choose by nested-model F-test (alpha = 0.01, F crit
%               4.66 for 2 extra params, n ~ 361). Extra physics must
%               earn its parameters: nominal cycles keep Day 3 sigma
%               (0.114 HRC, false-select 0.9%), thermal/compliance
%               cycles get the extended fit (bias +0.48 -> +0.01 HRC
%               at 0.5 K). BIC was tried first and failed: log(n)
%               penalty too conservative (mixed-population RMSE worse
%               than always-extended). Returns selected_mode, f_stat.
%     'preload' naive slope of the 2-4 s preload hold only. Kept for
%               comparison: with sigma = 3e-4 mm noise its slope std is
%               ~8e-5 mm/s, larger than the nominal drift itself, so it
%               makes the readout worse, not better (measured Day 3).
%     'holds'   two-intercept fit over preload + readout holds only.
%
%   Returns struct: drift_mm_per_s, residual_depth_mm, hrc, offset_mm,
%   fit_mm (fitted signal, 'full' only), resid_rms_mm (fit residual RMS,
%   a disturbance/fault indicator), mode.

    if nargin < 3, mode = 'full'; end
    t = t(:); depth_meas = depth_meas(:);
    est = struct('mode', mode, 'drift_mm_per_s', NaN, ...
        'residual_depth_mm', NaN, 'hrc', NaN, 'offset_mm', NaN, ...
        'elastic_mm', NaN, 'creep_mm', NaN, ...
        'thermal_mm', NaN, 'datum_shape_mm', NaN, ...
        'selected_mode', mode, 'f_stat', NaN, ...
        'fit_mm', [], 'resid_rms_mm', NaN);

    if strcmp(mode, 'auto')
        est_full = estimate_drift(t, depth_meas, 'full');
        est_ext  = estimate_drift(t, depth_meas, 'full_ext');
        n = numel(t);
        rss_full = n * est_full.resid_rms_mm^2;
        rss_ext  = n * est_ext.resid_rms_mm^2;
        % Nested F-test: 2 extra parameters in the extended model.
        f_stat = max(0, ((rss_full - rss_ext) / 2) / (rss_ext / (n - 7)));
        if f_stat > 4.66   % F(2, n-7) 99th percentile, alpha = 0.01
            est = est_ext;
        else
            est = est_full;
        end
        est.mode = 'auto';
        est.selected_mode = est_full.mode;
        if f_stat > 4.66, est.selected_mode = 'full_ext'; end
        est.f_stat = f_stat;
        return;
    end

    switch mode
        case {'full', 'full_ext'}
            [base, cr, ce, cc] = cycle_shape(t);
            A = [cr, ce, cc, t, ones(size(t))];
            if strcmp(mode, 'full_ext')
                % Day 9 bases: datum profile shape (frame compliance)
                % + thermal transient. No hysteresis basis: cr = ce +
                % hyst exactly, so it cannot be identified here.
                thermal = 1 - exp(-t / 6);
                A = [A, base / 0.020, thermal]; %#ok<AGROW>
            end
            x = A \ (depth_meas - base);
            est.residual_depth_mm = x(1);
            est.elastic_mm        = x(2);
            est.creep_mm          = x(3);
            est.drift_mm_per_s    = x(4);
            est.offset_mm         = x(5);
            if strcmp(mode, 'full_ext')
                est.datum_shape_mm = x(6);
                est.thermal_mm = x(7);
            end
            est.fit_mm            = base + A * x;
            est.resid_rms_mm      = sqrt(mean((depth_meas - est.fit_mm).^2));
        case 'preload'
            m = (t >= 2) & (t < 4);
            A = [t(m), ones(sum(m),1)];
            x = A \ depth_meas(m);
            est.drift_mm_per_s = x(1);
            est.offset_mm      = x(2);
            corr = depth_meas - est.drift_mm_per_s * t;
            est.residual_depth_mm = mean(corr(t >= 16)) - ...
                                    mean(corr(t >= 3 & t < 4));
        case 'holds'
            m = ((t >= 2) & (t < 4)) | (t >= 15);
            A = [double(t(m) >= 15), t(m), ones(sum(m),1)];
            x = A \ depth_meas(m);
            est.residual_depth_mm = x(1);
            est.drift_mm_per_s    = x(2);
            est.offset_mm         = x(3);
            est.resid_rms_mm = sqrt(mean((depth_meas(m) - A*x).^2));
        otherwise
            error('estimate_drift:badMode', 'unknown mode %s', mode);
    end
    est.hrc = 100 - est.residual_depth_mm / 0.002;
end

function [base, cr, ce, cc] = cycle_shape(t)
%CYCLE_SHAPE Known preload profile + shapes of the estimated quantities.
%   depth_true(t) = base(t) + residual*cr(t) + elastic*ce(t)
%                   + creep*cc(t), same phase timetable as
%   rockwell_cycle.m.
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
