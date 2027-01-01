function fig = operator_gui(mode)
%OPERATOR_GUI Virtual operator panel for the Rockwell hardness twin.
%   operator_gui() opens the operator GUI: controls for specimen hardness,
%   preload, major load, sensor drift, sensor noise and seed, plus a
%   Day 10 estimator toggle (Auto F-test / Day 3 / Extended); a RUN CYCLE
%   button; live readouts (state, load, true/measured/corrected depth,
%   datum, residual depth, HRC); an equipment schematic (frame, load
%   train, diamond indenter, specimen, anvil) whose indenter travel is
%   driven by the same telemetry as the numbers; and load/depth traces
%   with a moving time cursor.
%
%   operator_gui('headless') returns the default control settings struct
%   without opening a figure, so tests can verify the control contract
%   on machines with no display.
%
%   Written with figure/uicontrol (not uifigure/App Designer) so the same
%   file runs in MATLAB and GNU Octave. Indenter travel in the schematic
%   is exaggerated x70 and labelled as such; the numeric readouts are
%   the true model values.

    defaults = struct('material_hrc',45,'preload_kgf',10,'major_kgf',150, ...
                      'drift_mm_per_s',2e-5,'noise_mm',3e-4,'seed',42, ...
                      'estimator_mode','auto');
    if nargin >= 1 && strcmp(mode,'headless')
        fig = defaults;
        return;
    end

    here = fileparts(mfilename('fullpath'));
    addpath(here);

    fig = figure('Name','Rockwell Hardness Tester Digital Twin (EQ-004)', ...
                 'NumberTitle','off','Position',[80 60 1180 680], ...
                 'Color',[0.043 0.122 0.090]);
    bg = [0.043 0.122 0.090]; fg = [1 1 1]; accent = [0.494 0.886 0.659];

    % ---- Controls (left column) ---------------------------------------
    labels = {'Specimen hardness (HRC)','Preload (kgf)','Major load (kgf)', ...
              'Sensor drift (mm/s)','Sensor noise sigma (mm)','Noise seed'};
    fields = {'material_hrc','preload_kgf','major_kgf', ...
              'drift_mm_per_s','noise_mm','seed'};
    edits = struct();
    for i = 1:numel(fields)
        y = 600 - (i-1)*62;
        uicontrol('Style','text','String',labels{i}, ...
            'Position',[24 y+26 220 20],'HorizontalAlignment','left', ...
            'BackgroundColor',bg,'ForegroundColor',fg,'FontSize',10);
        edits.(fields{i}) = uicontrol('Style','edit', ...
            'String',num2str(defaults.(fields{i})), ...
            'Position',[24 y 220 26],'FontSize',11);
    end
    uicontrol('Style','text','String','Estimator (Day 10)', ...
        'Position',[24 266 220 20],'HorizontalAlignment','left', ...
        'BackgroundColor',bg,'ForegroundColor',fg,'FontSize',10);
    est_popup = uicontrol('Style','popupmenu', ...
        'String',{'Auto (F-test)','Day 3','Extended (Day 9)'}, ...
        'Value',1,'Position',[24 240 220 26],'FontSize',11);
    uicontrol('Style','pushbutton','String','RUN CYCLE', ...
        'Position',[24 196 220 44],'FontSize',13,'FontWeight','bold', ...
        'BackgroundColor',accent,'Callback',@(~,~) run_cycle());
    readout = uicontrol('Style','text','String','Press RUN CYCLE', ...
        'Position',[24 24 250 160],'HorizontalAlignment','left', ...
        'BackgroundColor',bg,'ForegroundColor',accent,'FontSize',11, ...
        'FontName','Courier');

    % ---- Axes: equipment schematic + traces ---------------------------
    ax_eq = axes('Position',[0.26 0.42 0.30 0.54],'Color',[0.063 0.161 0.118]);
    ax_tr = axes('Position',[0.60 0.42 0.37 0.54],'Color',[0.063 0.161 0.118]);
    ax_dp = axes('Position',[0.26 0.08 0.71 0.28],'Color',[0.063 0.161 0.118]);
    title(ax_eq,'Equipment (indenter travel x70, labelled)','Color',fg);
    title(ax_tr,'Load vs time','Color',fg);
    title(ax_dp,'Depth: true / sensor / corrected','Color',fg);

    run_cycle();   % show a completed nominal cycle on open

    function run_cycle()
        opts = defaults;
        for i = 1:numel(fields)
            v = str2double(get(edits.(fields{i}),'String'));
            if ~isnan(v), opts.(fields{i}) = v; end
        end
        modes = {'estimated_auto','estimated','estimated_ext'};
        opts.correction_mode = modes{get(est_popup,'Value')};
        out = rockwell_cycle(opts);

        plot(ax_tr, out.t, out.load_kgf, 'Color',accent,'LineWidth',2);
        grid(ax_tr,'on'); xlabel(ax_tr,'Time (s)'); ylabel(ax_tr,'Load (kgf)');
        plot(ax_dp, out.t, out.depth_true_mm,'Color',accent,'LineWidth',2); hold(ax_dp,'on');
        plot(ax_dp, out.t, out.depth_meas_mm,'.','Color',[1 0.706 0.329],'MarkerSize',4);
        plot(ax_dp, out.t, out.depth_corr_mm,'Color',[0.431 0.776 1],'LineWidth',1.2);
        hold(ax_dp,'off'); grid(ax_dp,'on');
        xlabel(ax_dp,'Time (s)'); ylabel(ax_dp,'Depth (mm)');
        legend(ax_dp,'true','sensor (drift+noise)','corrected','Location','best');

        % Animate the equipment + readouts through the telemetry.
        step = max(1, round(numel(out.t)/90));
        for k = 1:step:numel(out.t)
            r = operator_readout(out, k);
            draw_equipment(ax_eq, r);
            set(readout,'String', readout_text(r, opts));
            drawnow;
            pause(0.03);
        end
        r = operator_readout(out, numel(out.t));
        draw_equipment(ax_eq, r);
        set(readout,'String', readout_text(r, opts));
    end
end

function s = readout_text(r, opts)
    if isnan(r.hrc)
        hrc_line = 'HRC readout : --- (waiting for readout hold)';
        res_line = 'Residual    : ---';
    else
        hrc_line = sprintf('HRC readout : %.2f HRC (ref %.1f, err %+.2f)', ...
                           r.hrc, opts.material_hrc, r.hrc-opts.material_hrc);
        res_line = sprintf('Residual    : %.4f mm', r.residual_depth_mm);
    end
    s = {sprintf('t = %.2f s', r.t_s), ...
         sprintf('State       : %s', r.state_name), ...
         sprintf('Load        : %.1f kgf', r.load_kgf), ...
         sprintf('Depth true  : %.4f mm', r.depth_true_mm), ...
         sprintf('Depth sensor: %.4f mm', r.depth_meas_mm), ...
         sprintf('Depth corr. : %.4f mm', r.depth_corr_mm), ...
         sprintf('Datum       : %.4f mm', r.datum_mm), ...
         res_line, hrc_line, ...
         sprintf('Estimator   : %s (F=%.1f)', ...
                 r.estimator_selected, r.estimator_f_stat)};
end

function draw_equipment(ax, r)
%DRAW_EQUIPMENT Schematic tester: frame, load train, indenter, specimen.
    cla(ax); hold(ax,'on');
    travel = r.indenter_travel;          % exaggerated, see operator_readout
    tip_y = 27.4 - travel; % specimen top y=26                 % indenter tip height (drawing units)
    % Frame (C-frame) and base/anvil
    plot(ax,[8 8 34 34],[8 96 96 78],'Color',[0.6 0.85 0.7],'LineWidth',3);
    plot(ax,[8 34],[8 8],'Color',[0.6 0.85 0.7],'LineWidth',3);
    rectangle('Parent',ax,'Position',[14 8 26 6],'FaceColor',[0.35 0.55 0.45]);
    % Specimen block on anvil; top surface at y=26, indent crater deepens
    rectangle('Parent',ax,'Position',[15 14 24 12],'FaceColor',[0.85 0.65 0.35], ...
              'EdgeColor','none');
    plot(ax,[15 24.5 27 29.5 39],[26 26 min(26,tip_y) 26 26], ...
         'Color',[0.4 0.25 0.1],'LineWidth',2);
    % Load train / spindle and diamond cone indenter
    plot(ax,[27 27],[tip_y+14 88],'Color',[0.9 0.9 0.9],'LineWidth',5);
    patch('Parent',ax,'XData',[23.5 30.5 27],'YData',[tip_y+14 tip_y+14 tip_y], ...
          'FaceColor',[0.43 0.78 1],'EdgeColor','none');
    % Load arrow, length scaled by load
    arrow = 3 + r.load_kgf/150*8;
    plot(ax,[27 27],[88 88+arrow],'Color',[1 0.706 0.329],'LineWidth',3);
    text(ax,29,88+arrow/2,sprintf('%.0f kgf',r.load_kgf),'Color','w','FontSize',10);
    text(ax,2,102,r.state_name,'Color',[0.494 0.886 0.659],'FontSize',10, ...
         'FontWeight','bold');
    xlim(ax,[0 54]); ylim(ax,[0 108]); axis(ax,'off'); hold(ax,'off');
end
