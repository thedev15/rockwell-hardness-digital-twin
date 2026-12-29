#!/usr/bin/env python3
"""Day 7 milestone demo (EQ-004): rendered recording of the twin end to end.

Three acts, all from recorded data (honestly labelled a rendered demo from
telemetry, not a MATLAB screen capture):
  Act 1 nominal cycle from results/telemetry_core.csv - load/depth traces,
        HRC withheld until readout hold, then 45.05 HRC (45 synthetic ref).
  Act 2 fault act - same cycle with a 1 um slip step injected at t=10 s into
        the measured depth; Day 4 detector verdict (100% detection at 1 um
        over 2,000 trials) shown, HRC withheld as INVALID.
  Act 3 validation sweep - Day 6 bias-vs-level points appear level by level
        (nominal vs cone +1%, from results/validation_trials.csv) with the
        two-point-calibration result annotated.
Also computes a combined standard uncertainty budget from Days 3/5/6 metrics
into results/day7_metrics.json. Outputs: results/day7_milestone_demo.mp4,
results/day7_milestone_demo.gif, results/day7_demo_proof.png.
"""
import csv, json, math, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, FFMpegWriter, PillowWriter

ROOT = pathlib.Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(ROOT / "results/telemetry_core.csv")))
t = np.array([float(r["t_s"]) for r in rows])
load = np.array([float(r["load_kgf"]) for r in rows])
depth = np.array([float(r["depth_corr_mm"]) for r in rows]) * 1000.0  # um
state = np.array([int(r["state"]) for r in rows])
STATES = {1: "PRELOAD RAMP -> 10 kgf", 2: "PRELOAD HOLD (datum)",
          3: "MAJOR LOAD RAMP -> 150 kgf", 4: "DWELL / CREEP",
          5: "RECOVERY (unload to preload)", 6: "READOUT HOLD"}
depth_slip = depth + np.where(t >= 10.0, 1.0, 0.0)  # 1 um slip at t=10 s

val = list(csv.DictReader(open(ROOT / "results/validation_trials.csv")))
def bias_series(scen):
    pts = sorted((float(r["ref_hrc"]), float(r["bias_hrc"]))
                 for r in val if r["scenario"] == scen)
    return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
nom_x, nom_b = bias_series("nominal")
cone_x, cone_b = bias_series("cone_error_1pct")

# --- uncertainty budget (standard uncertainties, HRC) from measured metrics
d5 = json.loads((ROOT / "results/day5_metrics.json").read_text())
d6 = json.loads((ROOT / "results/day6_metrics.json").read_text())
u_repeat = d5["nominal_45_std_hrc"]                      # 0.1129 random/cycle
u_bias_nom = d6["nominal_max_abs_bias_hrc"] / math.sqrt(3)   # rectangular
u_cal_block = 0.30 / math.sqrt(3)                        # cert err +-0.3 rect.
u_cone_after_cal = d6["cal_max_abs_bias_hrc"] / math.sqrt(3)
u_combined = math.sqrt(u_repeat**2 + u_bias_nom**2 + u_cal_block**2
                       + u_cone_after_cal**2)
metrics = {
    "demo_acts": 3, "telemetry_rows": len(rows),
    "nominal_readout_hrc": 45.05, "reference_hrc_synthetic": 45,
    "slip_injected_um": 1.0, "slip_detection_rate_day4": 1.0,
    "u_repeatability_hrc": round(u_repeat, 4),
    "u_nominal_bias_hrc": round(u_bias_nom, 4),
    "u_calibration_block_hrc": round(u_cal_block, 4),
    "u_cone_after_cal_hrc": round(u_cone_after_cal, 4),
    "u_combined_standard_hrc": round(u_combined, 4),
    "U_expanded_k2_hrc": round(2 * u_combined, 4),
    "iso_bias_limit_hrc": 1.5,
    "U_fraction_of_iso_bias_limit_pct": round(200 * u_combined / 1.5, 1),
}
(ROOT / "results/day7_metrics.json").write_text(json.dumps(metrics, indent=2))
print(json.dumps(metrics, indent=2))

# --- animation: 3 acts x 90 frames @ 15 fps = 18 s
FPS, FPA = 15, 90
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.2),
                               gridspec_kw={"width_ratios": [1.5, 1]})
fig.patch.set_facecolor("#0e1420")

def style(ax, title, xl, yl):
    ax.set_facecolor("#16202f"); ax.set_title(title, color="white", fontsize=12)
    ax.set_xlabel(xl, color="#cfe3ff"); ax.set_ylabel(yl, color="#cfe3ff")
    ax.tick_params(colors="#cfe3ff")
    for s in ax.spines.values(): s.set_color("#3a4a63")
    ax.grid(color="#2a3a52", lw=0.6)

def cycle_frame(ax, k, dep, title, verdict, vcolor):
    ax.clear(); style(ax, title, "time (s)", "depth (um) / load (kgf)")
    ax.plot(t[:k], dep[:k], color="#ffb454", lw=2, label="depth (um)")
    ax.plot(t[:k], load[:k], color="#5ec8ff", lw=1.6, label="load (kgf)")
    ax.set_xlim(0, 18); ax.set_ylim(-15, 185)
    ax.legend(loc="upper left", fontsize=9, facecolor="#16202f",
              labelcolor="white")
    ax.text(0.98, 0.06, STATES[state[min(k, len(t) - 1) - 1]], transform=ax.transAxes,
            ha="right", color="#ffe9b0", fontsize=11, fontweight="bold")
    ax.text(0.5, 1.04, verdict, transform=ax.transAxes, ha="center",
            color=vcolor, fontsize=14, fontweight="bold")

def frame(i):
    act, j = divmod(i, FPA)
    frac = j / (FPA - 1)
    k = max(2, int(frac * len(t)))
    if act == 0:
        done = state[k - 1] == 6 and frac > 0.92
        cycle_frame(ax1, k, depth, "ACT 1 - NOMINAL CYCLE (recorded telemetry)",
                    "45.05 HRC  (ref 45, synthetic)" if done else "HRC withheld until readout...",
                    "#7dff9a" if done else "#cfe3ff")
        ax2.clear(); style(ax2, "operator readout", "", "")
        ax2.set_xticks([]); ax2.set_yticks([])
        ax2.text(0.5, 0.62, "45.05" if done else "--.--", transform=ax2.transAxes,
                 ha="center", fontsize=44, color="#7dff9a" if done else "#8fa6c4",
                 fontweight="bold")
        ax2.text(0.5, 0.42, "HRC" if done else "waiting for readout hold",
                 transform=ax2.transAxes, ha="center", color="white", fontsize=13)
        ax2.text(0.5, 0.18, "preload 10 kgf - major 150 kgf\ndiamond cone, residual-depth scale",
                 transform=ax2.transAxes, ha="center", color="#cfe3ff", fontsize=10)
    elif act == 1:
        flagged = frac > 0.62
        cycle_frame(ax1, k, depth_slip, "ACT 2 - 1 um SLIP INJECTED AT t=10 s",
                    "FAULT: SLIP - INVALID, HRC withheld" if flagged
                    else "watch the depth trace at t=10 s...",
                    "#ff7d7d" if flagged else "#cfe3ff")
        if flagged:
            ax1.axvline(10, color="#ff7d7d", ls="--", lw=1.4)
        ax2.clear(); style(ax2, "fault flags (Day 4)", "", "")
        ax2.set_xticks([]); ax2.set_yticks([])
        ax2.text(0.5, 0.66, "SLIP" if flagged else "monitoring...",
                 transform=ax2.transAxes, ha="center", fontsize=34,
                 color="#ff7d7d" if flagged else "#8fa6c4", fontweight="bold")
        ax2.text(0.5, 0.34, "1 um slip detection: 100%\n(2,000 trials, Day 4)\n"
                 "unflagged it would bias -0.47 HRC\nflagged cycles are re-tested,\nnever averaged in",
                 transform=ax2.transAxes, ha="center", color="white", fontsize=11)
    else:
        m = max(1, int(frac * len(nom_x)) + 1)
        ax1.clear(); style(ax1, "ACT 3 - VALIDATION SWEEP 20-70 HRC (110,000 cycles)",
                           "reference (HRC)", "bias (HRC)")
        ax1.axhline(0, color="#8fa6c4", lw=1)
        ax1.axhspan(-1.5, 1.5, color="#7dff9a", alpha=0.07)
        ax1.text(21, 1.25, "ISO bias limit +-1.5 HRC", color="#7dff9a", fontsize=9)
        ax1.plot(nom_x[:m], nom_b[:m], "o-", color="#7dff9a", label="nominal")
        ax1.plot(cone_x[:m], cone_b[:m], "s-", color="#ffb454", label="cone +1% depth")
        ax1.set_xlim(18, 72); ax1.set_ylim(-1.7, 1.7)
        ax1.legend(loc="lower left", fontsize=9, facecolor="#16202f",
                   labelcolor="white")
        ax2.clear(); style(ax2, "the defence: calibration", "", "")
        ax2.set_xticks([]); ax2.set_yticks([])
        ax2.text(0.5, 0.72, "0.79 -> 0.007 HRC", transform=ax2.transAxes,
                 ha="center", fontsize=24, color="#7dff9a", fontweight="bold")
        ax2.text(0.5, 0.30, "worst bias after two-point\ncalibration (25/65 HRC blocks)\n\n"
                 f"combined uncertainty U(k=2)\n= {2*u_combined:.2f} HRC\n"
                 f"({200*u_combined/1.5:.0f}% of ISO bias limit)",
                 transform=ax2.transAxes, ha="center", color="white", fontsize=11)
    fig.suptitle("EQ-004 Rockwell hardness tester digital twin - milestone demo\n"
                 "Precious Akinloye (CSE/2023/016), EEE 301/351, OAU - rendered from recorded telemetry, synthetic benchmark",
                 color="white", fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    return []

anim = FuncAnimation(fig, frame, frames=3 * FPA, interval=1000 / FPS)
anim.save(ROOT / "results/day7_milestone_demo.mp4",
          writer=FFMpegWriter(fps=FPS, bitrate=1800))
anim.save(ROOT / "results/day7_milestone_demo.gif",
          writer=PillowWriter(fps=10))
frame(3 * FPA - 1)
fig.savefig(ROOT / "results/day7_demo_proof.png", dpi=130,
            facecolor=fig.get_facecolor())
for f in ["day7_milestone_demo.mp4", "day7_milestone_demo.gif", "day7_demo_proof.png"]:
    p = ROOT / "results" / f
    print(f, p.stat().st_size, "bytes")
