function out = validate_reading(hrc, cal, opts)
%VALIDATE_READING Range-check (and optionally calibrate) an HRC reading.
%   Day 6: the HRC scale is applicable over 20-70 HRC (ISO 6508-1 /
%   ASTM E18). The cycle maths returns a number outside that range,
%   but it must be flagged, not reported as a valid HRC value.
%   cal (optional struct with fields a, b) applies a two-point
%   bracketing-block calibration corrected = a*hrc + b before the
%   range check.
%
%   Day 8: guard-banded three-zone decision (ILAC-G8 / JCGM 106
%   guarded acceptance). Simple acceptance (w=0) is a coin flip at
%   exactly 20/70 HRC and false-accepts ~32% of true-19.9 specimens
%   at the Day 7 combined uncertainty u=0.2068 HRC. Acceptance
%   limits are pulled inside the tolerance limits by guard band
%   w = k*u (default k=1.645, one-sided 95% target specific risk):
%     status 'CONFIRMED_IN'      hrc in [20+w, 70-w]
%     status 'CONFIRMED_OUT'     hrc < 20-w or hrc > 70+w
%     status 'BORDERLINE_RETEST' within w of a limit: average more
%       cycles and re-decide with u_mean^2 = u_sys^2 + sigma_rep^2/n
%       (opts.n, default 1). Averaging shrinks only the random term;
%       the calibration-block certificate floor (u_sys) stays.
%   opts fields (all optional): u_sys (default 0.1733, Day 7 budget),
%   sigma_rep (default 0.1129), n (default 1), k (default 1.645).
%   in_range/flag keep Day 6 simple-acceptance semantics for
%   backward compatibility; status is the defensible decision.

    if nargin < 3 || isempty(opts), opts = struct(); end
    u_sys     = get_opt(opts, 'u_sys', 0.1733);
    sigma_rep = get_opt(opts, 'sigma_rep', 0.1129);
    n         = get_opt(opts, 'n', 1);
    k         = get_opt(opts, 'k', 1.645);

    if nargin >= 2 && ~isempty(cal)
        hrc = cal.a * hrc + cal.b;
    end
    u = sqrt(u_sys^2 + sigma_rep^2 / n);
    w = k * u;
    if hrc >= 20 + w && hrc <= 70 - w
        status = 'CONFIRMED_IN';
    elseif hrc < 20 - w || hrc > 70 + w
        status = 'CONFIRMED_OUT';
    else
        status = 'BORDERLINE_RETEST';
    end
    out = struct('hrc', hrc, ...
                 'in_range', hrc >= 20 && hrc <= 70, ...
                 'flag', '', ...
                 'status', status, ...
                 'u_hrc', u, 'guard_w_hrc', w);
    if hrc < 20
        out.flag = 'BELOW_HRC_RANGE';
    elseif hrc > 70
        out.flag = 'ABOVE_HRC_RANGE';
    end
end

function v = get_opt(s, name, default)
    if isfield(s, name), v = s.(name); else, v = default; end
end
