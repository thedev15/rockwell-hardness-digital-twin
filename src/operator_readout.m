function r = operator_readout(out, k)
%OPERATOR_READOUT Live operator readouts for one sample of a Rockwell cycle.
%   r = operator_readout(out, k) converts sample k of the struct returned
%   by rockwell_cycle into the values an operator panel displays: state
%   name, load, true/measured/corrected depth, datum, and -- once the
%   readout hold is reached -- residual depth and hardness. Before the
%   readout hold, residual/HRC are NaN: a real tester cannot report a
%   hardness number until the major load is removed and depth stabilises
%   under preload, and the twin must not pretend otherwise.
%
%   Also returns schematic geometry (indenter travel, exaggerated scale)
%   so the GUI equipment view and the Python proof dashboard draw the
%   same machine from the same telemetry.

    names = {'PRELOAD RAMP','PRELOAD HOLD (DATUM)','MAJOR LOAD RAMP', ...
             'DWELL','RECOVERY','READOUT HOLD'};
    k = max(1, min(k, numel(out.t)));

    r = struct();
    r.t_s            = out.t(k);
    r.state_id       = out.state(k);
    r.state_name     = names{out.state(k)};
    r.load_kgf       = out.load_kgf(k);
    r.depth_true_mm  = out.depth_true_mm(k);
    r.depth_meas_mm  = out.depth_meas_mm(k);
    r.depth_corr_mm  = out.depth_corr_mm(k);
    r.datum_mm       = out.datum_mm;
    r.is_readout     = (out.state(k) == 6);
    % Day 4 fault flags: a flagged cycle withholds its hardness number.
    if isfield(out,'valid')
        r.valid = out.valid;  r.fault_codes = out.faults.codes;
    else
        r.valid = true;       r.fault_codes = {'OK'};
    end

    if r.is_readout && ~r.valid
        r.residual_depth_mm = NaN;   % withheld: see r.fault_codes
        r.hrc = NaN;
    elseif r.is_readout
        % Running residual estimate over the readout samples seen so far.
        idx = find(out.state == 6 & out.t >= 16 & out.t <= out.t(k));
        if isempty(idx)
            r.residual_depth_mm = NaN;
            r.hrc = NaN;
        elseif k == numel(out.t)
            % Final readout = cycle result (Day 3: joint drift estimate),
            % not the running corrected-mean approximation.
            r.residual_depth_mm = out.residual_depth_mm;
            r.hrc = out.hrc;
        else
            r.residual_depth_mm = mean(out.depth_corr_mm(idx)) - out.datum_mm;
            r.hrc = 100 - r.residual_depth_mm / 0.002;
        end
    else
        r.residual_depth_mm = NaN;
        r.hrc = NaN;
    end

    % Day 10: which estimator the adaptive selection chose (final only
    % is meaningful; shown so the operator sees the twin's reasoning).
    if isfield(out,'estimator_selected')
        r.estimator_selected = out.estimator_selected;
        r.estimator_f_stat = out.estimator_f_stat;
    else
        r.estimator_selected = 'full'; r.estimator_f_stat = NaN;
    end

    % Equipment schematic geometry. Real depths are ~0.02-0.17 mm, far too
    % small to see, so the drawing exaggerates indenter travel; the scale
    % factor is returned so every visual can label it honestly.
    r.depth_exaggeration = 70;   % drawing units per mm of true depth
    r.indenter_travel    = r.depth_true_mm * r.depth_exaggeration;
end
