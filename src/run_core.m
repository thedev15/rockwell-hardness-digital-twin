%RUN_CORE Operator script for the Rockwell hardness tester digital twin.
% Virtual operator controls are the fields of `opts` below; readouts are
% printed to the console and plotted. Writes timestamped telemetry CSV
% and plots into ../results/. MATLAB-compatible; also runs in GNU Octave.

clear; clc;
here = fileparts(mfilename('fullpath'));
addpath(here);
results_dir = fullfile(here, '..', 'results');
if ~exist(results_dir, 'dir'), mkdir(results_dir); end

% ---- Virtual operator controls -------------------------------------------
opts = struct('material_hrc',45, 'preload_kgf',10, 'major_kgf',150, ...
              'drift_mm_per_s',2e-5, 'noise_mm',3e-4, 'seed',42, 'dt',0.05);
% ---------------------------------------------------------------------------

out = rockwell_cycle(opts);

fprintf('=== Rockwell hardness tester digital twin (EQ-004) ===\n');
fprintf('Preload %.0f kgf -> major load %.0f kgf -> recovery\n', ...
        opts.preload_kgf, opts.major_kgf);
fprintf('Reference specimen hardness : %.1f HRC\n', opts.material_hrc);
fprintf('Residual depth (corrected)  : %.4f mm\n', out.residual_depth_mm);
fprintf('Hardness readout            : %.2f HRC\n', out.hrc);
fprintf('Readout error vs reference  : %+.2f HRC\n', out.hrc - opts.material_hrc);

% Timestamped telemetry CSV
stamp = datestr(now, 'yyyy-mm-ddTHH:MM:SS');
csv_path = fullfile(results_dir, 'telemetry_core.csv');
fid = fopen(csv_path, 'w');
fprintf(fid, 'run_timestamp,t_s,state,load_kgf,depth_true_mm,depth_meas_mm,depth_corr_mm\n');
for k = 1:numel(out.t)
    fprintf(fid, '%s,%.2f,%d,%.3f,%.6f,%.6f,%.6f\n', stamp, out.t(k), ...
        out.state(k), out.load_kgf(k), out.depth_true_mm(k), ...
        out.depth_meas_mm(k), out.depth_corr_mm(k));
end
fclose(fid);
fprintf('Telemetry written: %s (%d rows)\n', csv_path, numel(out.t));

% Plots: load + depth vs time, hardness vs reference depth
fig = figure('visible','off');
subplot(2,1,1);
plot(out.t, out.load_kgf, 'LineWidth', 1.5); grid on;
xlabel('Time (s)'); ylabel('Load (kgf)');
title('Rockwell cycle: load vs time (preload -> major -> recovery)');
subplot(2,1,2);
plot(out.t, out.depth_true_mm, 'LineWidth', 1.5); hold on;
plot(out.t, out.depth_meas_mm, '.', 'MarkerSize', 4);
plot(out.t, out.depth_corr_mm, 'LineWidth', 1.0); grid on;
xlabel('Time (s)'); ylabel('Depth (mm)');
legend('true depth','sensor (drift+noise)','drift-corrected','Location','best');
title('Depth sensor: true vs measured vs corrected');
print(fig, fullfile(results_dir,'cycle_plots.png'), '-dpng', '-r150');

h_ref = linspace(0, 0.20, 101);
fig2 = figure('visible','off');
plot(h_ref, 100 - h_ref/0.002, 'LineWidth', 1.5); hold on;
plot(out.residual_depth_mm, out.hrc, 'ro', 'MarkerSize', 8, 'LineWidth', 1.5);
grid on; xlabel('Residual depth (mm)'); ylabel('Hardness (HRC)');
title('Hardness reading vs reference depth (HRC = 100 - h/0.002)');
legend('reference relation','this cycle readout','Location','best');
print(fig2, fullfile(results_dir,'hardness_vs_depth.png'), '-dpng', '-r150');
fprintf('Plots written to %s\n', results_dir);
