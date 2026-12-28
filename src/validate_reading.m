function out = validate_reading(hrc, cal)
%VALIDATE_READING Range-check (and optionally calibrate) an HRC reading.
%   Day 6: the HRC scale is applicable over 20-70 HRC (ISO 6508-1 /
%   ASTM E18). The cycle maths returns a number outside that range,
%   but it must be flagged, not reported as a valid HRC value.
%   cal (optional struct with fields a, b) applies a two-point
%   bracketing-block calibration corrected = a*hrc + b before the
%   range check. Boundary honesty: a specimen exactly at 20 or 70
%   HRC flags about half the time under sensor noise, so the flag
%   means "outside the applicable range", not "specimen is bad".

    if nargin >= 2 && ~isempty(cal)
        hrc = cal.a * hrc + cal.b;
    end
    out = struct('hrc', hrc, ...
                 'in_range', hrc >= 20 && hrc <= 70, ...
                 'flag', '');
    if hrc < 20
        out.flag = 'BELOW_HRC_RANGE';
    elseif hrc > 70
        out.flag = 'ABOVE_HRC_RANGE';
    end
end
