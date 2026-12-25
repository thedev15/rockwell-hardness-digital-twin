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
        'fit_mm', [], 'resid_rms_mm', NaN);

    switch mode
        case 'full'
            [base, cr, ce, cc] = cycle_shape(t);
            A = [cr, ce, cc, t, ones(size(t))];
            x = A \ (depth_meas - base);
            est.residual_depth_mm = x(1);
            est.elastic_mm        = x(2);
            est.creep_mm          = x(3);
            est.drift_mm_per_s    = x(4);
            est.offset_mm         = x(5);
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
