function tbl = validation_sweep(refs, n_cycles, extra_opts)
%VALIDATION_SWEEP Synthetic-benchmark sweep across the HRC range.
%   Day 6: for each reference hardness in refs (default 20:5:70, the
%   ISO 6508-1 HRC applicable range), run n_cycles twin cycles with
%   unknown per-cycle drift and report mean readout, bias, std and
%   RMSE. extra_opts is merged into rockwell_cycle opts, e.g.
%   struct('residual_scale',1.01) injects a +1% cone-geometry depth
%   error the estimator does not contain; struct('tail_mm',0.004)
%   injects an unmodelled viscoelastic recovery tail. All specimens
%   are a clearly labelled synthetic benchmark, not reference data.
%   The vectorised 110,000-cycle version is python/validation_sweep.py.

    if nargin < 1 || isempty(refs), refs = 20:5:70; end
    if nargin < 2 || isempty(n_cycles), n_cycles = 50; end
    if nargin < 3, extra_opts = struct(); end

    tbl = struct('ref_hrc', {}, 'mean_hrc', {}, 'bias_hrc', {}, ...
                 'std_hrc', {}, 'rmse_hrc', {}, 'n', {});
    for i = 1:numel(refs)
        readings = zeros(n_cycles, 1);
        for k = 1:n_cycles
            o = extra_opts;
            o.material_hrc = refs(i);
            o.seed = 20261228 + 100 * i + k;
            % unknown drift per cycle, as in the Python sweep
            o.drift_mm_per_s = -1e-4 + 3e-4 * rand();
            out = rockwell_cycle(o);
            readings(k) = out.hrc;
        end
        tbl(i).ref_hrc = refs(i);
        tbl(i).mean_hrc = mean(readings);
        tbl(i).bias_hrc = mean(readings) - refs(i);
        tbl(i).std_hrc = std(readings);
        tbl(i).rmse_hrc = sqrt(mean((readings - refs(i)).^2));
        tbl(i).n = n_cycles;
    end
end
