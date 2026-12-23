#!/usr/bin/env python3
"""Python mirror of src/rockwell_cycle.m (identical maths).

Used to cross-check the MATLAB/Octave model and to render the LinkedIn
proof dashboard. The deliverable model is the .m code in ../src/.
"""
import csv
import datetime
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

# Virtual operator controls
MATERIAL_HRC = 45.0
PRELOAD_KGF = 10.0
MAJOR_KGF = 150.0
DRIFT_MM_PER_S = 2e-5
NOISE_MM = 3e-4
SEED = 42
DT = 0.05


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rockwell_cycle(material_hrc=MATERIAL_HRC, seed=SEED):
    rng = np.random.default_rng(seed)
    h_residual_ref = (100 - material_hrc) * 0.002
    h_preload, h_elastic, h_creep = 0.020, 0.040, 0.002
    h_max = h_preload + h_residual_ref + h_elastic
    t = np.arange(0, 18 + DT / 2, DT)
    load = np.zeros_like(t)
    depth = np.zeros_like(t)
    state = np.zeros_like(t, dtype=int)
    for k, tk in enumerate(t):
        if tk < 2:
            s = smoothstep(tk / 2)
            load[k], depth[k], state[k] = PRELOAD_KGF * s, h_preload * s, 1
        elif tk < 4:
            load[k], depth[k], state[k] = PRELOAD_KGF, h_preload, 2
        elif tk < 9:
            s = smoothstep((tk - 4) / 5)
            load[k] = PRELOAD_KGF + (MAJOR_KGF - PRELOAD_KGF) * s
            depth[k], state[k] = h_preload + (h_max - h_preload) * s, 3
        elif tk < 13:
            load[k] = MAJOR_KGF
            depth[k], state[k] = h_max + h_creep * smoothstep((tk - 9) / 4), 4
        elif tk < 15:
            s = smoothstep((tk - 13) / 2)
            load[k] = MAJOR_KGF - (MAJOR_KGF - PRELOAD_KGF) * s
            depth[k], state[k] = (h_max + h_creep) - (h_elastic + h_creep) * s, 5
        else:
            load[k], depth[k], state[k] = PRELOAD_KGF, h_preload + h_residual_ref, 6
    drift = DRIFT_MM_PER_S * t
    meas = depth + drift + NOISE_MM * rng.standard_normal(len(t))
    corr = meas - drift
    datum = corr[(t >= 3) & (t < 4)].mean()
    residual = corr[t >= 16].mean() - datum
    hrc = 100 - residual / 0.002
    return dict(t=t, load=load, state=state, depth=depth, meas=meas,
                corr=corr, datum=datum, residual=residual, hrc=hrc)


def main():
    out = rockwell_cycle()
    print("=== Rockwell hardness tester digital twin (EQ-004) ===")
    print(f"Preload {PRELOAD_KGF:.0f} kgf -> major {MAJOR_KGF:.0f} kgf -> recovery")
    print(f"Reference specimen : {MATERIAL_HRC:.1f} HRC")
    print(f"Residual depth     : {out['residual']:.4f} mm")
    print(f"Hardness readout   : {out['hrc']:.2f} HRC "
          f"(error {out['hrc'] - MATERIAL_HRC:+.2f})")

    # Repeatability preview: 20 cycles
    readings = []
    for i in range(20):
        specimen = 45 + 0.4 * np.random.default_rng(1000 + i).standard_normal()
        readings.append(rockwell_cycle(specimen, seed=2000 + i)["hrc"])
    readings = np.array(readings)
    print(f"Repeatability (20 cycles): mean {readings.mean():.2f} HRC, "
          f"std {readings.std(ddof=1):.2f} HRC")

    stamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    csv_path = RESULTS / "telemetry_core.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_timestamp", "t_s", "state", "load_kgf",
                    "depth_true_mm", "depth_meas_mm", "depth_corr_mm"])
        for k in range(len(out["t"])):
            w.writerow([stamp, f"{out['t'][k]:.2f}", int(out["state"][k]),
                        f"{out['load'][k]:.3f}", f"{out['depth'][k]:.6f}",
                        f"{out['meas'][k]:.6f}", f"{out['corr'][k]:.6f}"])
    print(f"Telemetry: {csv_path} ({len(out['t'])} rows)")

    # LinkedIn proof dashboard (1600x900)
    fig, axes = plt.subplots(1, 3, figsize=(16, 9),
                             gridspec_kw={"width_ratios": [1.25, 1.25, 0.9]})
    fig.patch.set_facecolor("#0b1f17")
    for ax in axes:
        ax.set_facecolor("#10291e")
        ax.tick_params(colors="white")
        for s in ax.spines.values():
            s.set_color("#3f7d5c")
        ax.grid(color="#2c5c44", alpha=0.6)
        ax.title.set_color("white")
        ax.xaxis.label.set_color("white")
        ax.yaxis.label.set_color("white")
    t = out["t"]
    axes[0].plot(t, out["load"], color="#7ee2a8", lw=2.5)
    axes[0].set_xlabel("Time (s)"); axes[0].set_ylabel("Load (kgf)")
    axes[0].set_title("Load cycle\npreload 10 -> major 150 -> recovery")
    axes[1].plot(t, out["depth"], color="#7ee2a8", lw=2.5, label="true depth")
    axes[1].plot(t, out["meas"], ".", color="#ffb454", ms=3,
                 label="sensor (drift+noise)")
    axes[1].plot(t, out["corr"], color="#6ec6ff", lw=1.4,
                 label="drift-corrected")
    axes[1].set_xlabel("Time (s)"); axes[1].set_ylabel("Depth (mm)")
    axes[1].set_title("Depth sensor model")
    axes[1].legend(facecolor="#10291e", labelcolor="white", fontsize=9)
    h_ref = np.linspace(0, 0.20, 101)
    axes[2].plot(h_ref, 100 - h_ref / 0.002, color="#7ee2a8", lw=2.5)
    axes[2].plot(out["residual"], out["hrc"], "o", color="#ffb454", ms=10)
    axes[2].set_xlabel("Residual depth (mm)"); axes[2].set_ylabel("HRC")
    axes[2].set_title("Hardness vs reference depth")
    fig.suptitle("Rockwell Hardness Tester Digital Twin — EQ-004 (EEE 301/351)\n"
                 f"Day 1 core\nreadout {out['hrc']:.2f} HRC "
                 f"(reference {MATERIAL_HRC:.0f} HRC) | residual depth "
                 f"{out['residual']:.4f} mm | repeatability std "
                 f"{readings.std(ddof=1):.2f} HRC over 20 cycles",
                 color="white", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    proof = RESULTS / "day1_proof_dashboard.png"
    fig.savefig(proof, dpi=100, facecolor=fig.get_facecolor())
    print(f"Proof dashboard: {proof}")


if __name__ == "__main__":
    main()
