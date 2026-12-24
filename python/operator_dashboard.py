#!/usr/bin/env python3
"""Day 2 operator layer proof: equipment visual + live readouts + trials.

Renders, from the same telemetry maths as the MATLAB/Octave model:
  results/day2_operator_proof.png   operator dashboard (LinkedIn proof)
  results/day2_operator_cycle.gif   animated equipment + readouts
  results/operator_trials.csv       200 parallel repeatability trials

The deliverable GUI is src/operator_gui.m (MATLAB/Octave uicontrol). This
script is the headless proof renderer and cross-check; it does not claim
to be a MATLAB screenshot. Indenter travel is exaggerated x70 and
labelled; numeric readouts are true model values. Specimen is the
clearly labelled synthetic benchmark (45 HRC reference).
"""
import csv
import json
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Rectangle

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run_core import rockwell_cycle  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

STATES = ["PRELOAD RAMP", "PRELOAD HOLD (DATUM)", "MAJOR LOAD RAMP",
          "DWELL", "RECOVERY", "READOUT HOLD"]
BG, PANEL, ACCENT, AMBER, BLUE = "#0b1f17", "#10291e", "#7ee2a8", "#ffb454", "#6ec6ff"


def readout(out, k):
    """Mirror of src/operator_readout.m."""
    state = int(out["state"][k])
    r = dict(t=float(out["t"][k]), state=state, state_name=STATES[state - 1],
             load=float(out["load"][k]), depth=float(out["depth"][k]),
             meas=float(out["meas"][k]), corr=float(out["corr"][k]),
             datum=float(out["datum"]))
    if state == 6:
        idx = (out["state"] == 6) & (out["t"] >= 16) & (out["t"] <= out["t"][k])
        r["residual"] = float(out["corr"][idx].mean() - out["datum"]) if idx.any() else float("nan")
        r["hrc"] = 100 - r["residual"] / 0.002
    else:
        r["residual"] = r["hrc"] = float("nan")
    return r


def draw_equipment(ax, r):
    ax.clear()
    ax.set_facecolor(PANEL)
    travel = r["depth"] * 70  # exaggerated x70, labelled in titles
    tip_y = 27.4 - travel  # specimen top y=26; tip enters specimen
    ax.plot([8, 8, 34, 34], [8, 96, 96, 78], color="#99d9b3", lw=3)
    ax.plot([8, 34], [8, 8], color="#99d9b3", lw=3)
    ax.add_patch(Rectangle((14, 8), 26, 6, facecolor="#598c73"))
    ax.add_patch(Rectangle((15, 14), 24, 12, facecolor="#d9a659"))
    ax.plot([15, 24.5, 27, 29.5, 39],
            [26, 26, min(26, tip_y), 26, 26], color="#66401a", lw=2)
    ax.plot([27, 27], [tip_y + 14, 88], color="#e6e6e6", lw=5)
    ax.add_patch(Polygon([[23.5, tip_y + 14], [30.5, tip_y + 14], [27, tip_y]],
                         facecolor=BLUE))
    arrow = 3 + r["load"] / 150 * 8
    ax.annotate("", xy=(27, 88), xytext=(27, 88 + arrow),
                arrowprops=dict(arrowstyle="->", color=AMBER, lw=3))
    ax.text(29, 88 + arrow / 2, f"{r['load']:.0f} kgf", color="white", fontsize=10)
    ax.text(2, 102, r["state_name"], color=ACCENT, fontsize=10, fontweight="bold")
    ax.text(2, 2, "anvil · specimen · diamond cone", color="#9fc7ae", fontsize=8)
    ax.set_xlim(0, 54); ax.set_ylim(0, 108); ax.axis("off")


def trial(i):
    specimen = 45 + 0.4 * np.random.default_rng(1000 + i).standard_normal()
    return i, specimen, rockwell_cycle(specimen, seed=2000 + i)["hrc"]


def main():
    out = rockwell_cycle(45.0, seed=42)
    final = readout(out, len(out["t"]) - 1)

    # --- 200 parallel trials (Day 1 was 20 serial) + serial timing base ---
    t0 = time.perf_counter()
    serial = [trial(i) for i in range(20)]
    serial_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        trials = list(pool.map(trial, range(200)))
    parallel_s = time.perf_counter() - t0
    readings = np.array([r[2] for r in trials])

    with open(RESULTS / "operator_trials.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trial", "specimen_hrc_synthetic", "readout_hrc", "error_hrc"])
        for i, spec, hrc in trials:
            w.writerow([i, f"{spec:.4f}", f"{hrc:.4f}", f"{hrc - spec:+.4f}"])

    # --- Proof dashboard -------------------------------------------------
    fig = plt.figure(figsize=(16, 9))
    fig.patch.set_facecolor(BG)
    gs = fig.add_gridspec(2, 4, height_ratios=[1.25, 1])
    # Equipment at 4 phases
    phase_idx = [int(np.argmin(abs(out["t"] - tt))) for tt in (3.0, 8.0, 12.0, 17.5)]
    for j, k in enumerate(phase_idx):
        ax = fig.add_subplot(gs[0, j])
        draw_equipment(ax, readout(out, k))
        ax.set_title(f"t={out['t'][k]:.1f}s", color="white", fontsize=11)
    # Traces with state bands
    ax = fig.add_subplot(gs[1, :2]); ax.set_facecolor(PANEL)
    bounds = [(0, 2), (2, 4), (4, 9), (9, 13), (13, 15), (15, 18)]
    for (a, b), name in zip(bounds, STATES):
        ax.axvspan(a, b, alpha=0.10, color=ACCENT)
        ax.text((a + b) / 2, 158, name.split()[0], color="#9fc7ae",
                fontsize=7, ha="center")
    ax.plot(out["t"], out["load"], color=ACCENT, lw=2.5, label="load (kgf)")
    ax2 = ax.twinx()
    ax2.plot(out["t"], out["depth"], color=BLUE, lw=2, label="true depth (mm)")
    ax2.plot(out["t"], out["meas"], ".", color=AMBER, ms=3, label="sensor")
    ax.set_xlabel("Time (s)", color="white"); ax.set_ylabel("Load (kgf)", color="white")
    ax2.set_ylabel("Depth (mm)", color="white")
    ax.tick_params(colors="white"); ax2.tick_params(colors="white")
    ax.set_title("Load + depth traces, 6 operator states", color="white")
    ax.grid(color="#2c5c44", alpha=0.6)
    # Operator readout panel
    ax = fig.add_subplot(gs[1, 2]); ax.set_facecolor(PANEL); ax.axis("off")
    lines = ["OPERATOR READOUT (final sample)",
             f"State       : {final['state_name']}",
             f"Load        : {final['load']:.1f} kgf",
             f"Depth true  : {final['depth']:.4f} mm",
             f"Depth sensor: {final['meas']:.4f} mm",
             f"Depth corr. : {final['corr']:.4f} mm",
             f"Datum       : {final['datum']:.4f} mm",
             f"Residual    : {final['residual']:.4f} mm",
             f"HRC readout : {final['hrc']:.2f} HRC",
             f"Reference   : 45.0 HRC (synthetic)",
             f"Error       : {final['hrc'] - 45:+.2f} HRC",
             "", "No HRC shown before readout",
             "hold — like a real tester."]
    ax.text(0.03, 0.97, "\n".join(lines), color=ACCENT, fontsize=11,
            family="monospace", va="top", transform=ax.transAxes)
    ax.set_title("Live readouts", color="white")
    # Trials histogram
    ax = fig.add_subplot(gs[1, 3]); ax.set_facecolor(PANEL)
    ax.hist(readings, bins=18, color=ACCENT, edgecolor=BG)
    ax.axvline(45, color=AMBER, lw=2, label="45 HRC ref")
    ax.set_xlabel("Readout (HRC)", color="white"); ax.set_ylabel("Trials", color="white")
    ax.tick_params(colors="white"); ax.grid(color="#2c5c44", alpha=0.6)
    ax.set_title(f"200 parallel trials\nmean {readings.mean():.2f}, "
                 f"std {readings.std(ddof=1):.2f} HRC", color="white", fontsize=11)
    ax.legend(facecolor=PANEL, labelcolor="white", fontsize=9)

    fig.suptitle("Rockwell Hardness Tester Digital Twin — EQ-004 (EEE 301/351)\n"
                 "Day 2: operator GUI controls + live readouts + equipment visual "
                 "(indenter travel x70, labelled)\n"
                 f"readout {final['hrc']:.2f} HRC (ref 45, synthetic) | "
                 f"200 parallel trials std {readings.std(ddof=1):.2f} HRC",
                 color="white", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    proof = RESULTS / "day2_operator_proof.png"
    fig.savefig(proof, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)

    # --- Animated cycle GIF ---------------------------------------------
    from PIL import Image
    frames = []
    for k in range(0, len(out["t"]), 12):  # every 0.6 s
        r = readout(out, k)
        fig, axes = plt.subplots(1, 2, figsize=(10, 5),
                                 gridspec_kw={"width_ratios": [0.8, 1.2]})
        fig.patch.set_facecolor(BG)
        draw_equipment(axes[0], r)
        axes[0].set_title("Equipment (travel x70)", color="white")
        ax = axes[1]; ax.set_facecolor(PANEL)
        ax.plot(out["t"][:k + 1], out["load"][:k + 1], color=ACCENT, lw=2.5)
        ax.set_xlim(0, 18); ax.set_ylim(0, 165)
        ax.set_xlabel("Time (s)", color="white"); ax.set_ylabel("Load (kgf)", color="white")
        ax.tick_params(colors="white"); ax.grid(color="#2c5c44", alpha=0.6)
        hrc = f"{r['hrc']:.2f} HRC" if r["hrc"] == r["hrc"] else "---"
        ax.set_title(f"t={r['t']:.1f}s · {r['state_name']}\n"
                     f"load {r['load']:.0f} kgf · depth {r['depth']:.4f} mm · HRC {hrc}",
                     color="white", fontsize=12)
        fig.tight_layout()
        path = RESULTS / f"_frame_{k:03d}.png"
        fig.savefig(path, dpi=80, facecolor=fig.get_facecolor())
        plt.close(fig)
        frames.append(Image.open(path).convert("RGB"))
        path.unlink()
    gif = RESULTS / "day2_operator_cycle.gif"
    frames[0].save(gif, save_all=True, append_images=frames[1:],
                   duration=350, loop=0)

    metrics = dict(
        final_hrc=round(final["hrc"], 4), final_error=round(final["hrc"] - 45, 4),
        residual_mm=round(final["residual"], 6), datum_mm=round(final["datum"], 6),
        trials_n=len(trials), trials_mean=round(float(readings.mean()), 4),
        trials_std=round(float(readings.std(ddof=1)), 4),
        trials_min=round(float(readings.min()), 4),
        trials_max=round(float(readings.max()), 4),
        serial_20_s=round(serial_s, 3), parallel_200_s=round(parallel_s, 3),
        serial_mean=round(float(np.mean([r[2] for r in serial])), 4),
        proof=str(proof), gif=str(gif), gif_bytes=gif.stat().st_size,
        proof_bytes=proof.stat().st_size)
    (RESULTS / "day2_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
