#!/usr/bin/env python3
"""Day 3: drift estimation from the signal + disturbance scenarios.

Python mirror of src/estimate_drift.m. Vectorised Monte Carlo: 2,000
trials per scenario, all four correction methods applied to the same
signals as linear functionals (matrix multiplication, no serial loop):

  none        raw datum/readout means
  calibrated  Day 1/2 method: subtract believed rate 2e-5 mm/s
  preload     naive slope of the 2-4 s preload hold
  full        Day 3: joint least squares over the whole cycle
              (residual, elastic, creep, drift, offset)

Specimen fixed at 45 HRC synthetic reference, so errors are pure
measurement-chain error. Outputs: results/drift_trials.csv (per
scenario x method RMSE/bias), results/day3_metrics.json,
results/day3_drift_proof.png.
"""
import csv
import json
import pathlib
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
DT, NOISE, N = 0.05, 3e-4, 2000
T = np.arange(0, 18 + DT / 2, DT)
HP = 0.020


def ss(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def shapes():
    base = np.zeros_like(T); cr = np.zeros_like(T)
    ce = np.zeros_like(T); cc = np.zeros_like(T)
    for k, tk in enumerate(T):
        if tk < 2:
            base[k] = HP * ss(tk / 2)
        elif tk < 4:
            base[k] = HP
        elif tk < 9:
            s = ss((tk - 4) / 5); base[k] = HP; cr[k] = s; ce[k] = s
        elif tk < 13:
            base[k] = HP; cr[k] = 1; ce[k] = 1; cc[k] = ss((tk - 9) / 4)
        elif tk < 15:
            s = ss((tk - 13) / 2); base[k] = HP; cr[k] = 1
            ce[k] = 1 - s; cc[k] = 1 - s
        else:
            base[k] = HP; cr[k] = 1
    return base, cr, ce, cc


BASE, CR, CE, CC = shapes()
RESID_REF = (100 - 45) * 0.002  # 0.110 mm


def functionals():
    """Weight vectors w: residual_est = w . depth_meas (+ const)."""
    datum = (T >= 3) & (T < 4)
    read = T >= 16
    w_none = read / read.sum() - datum / datum.sum()
    # preload-hold slope functional, then datum/readout on corrected
    m = (T >= 2) & (T < 4)
    tc = T[m] - T[m].mean()
    w_slope = np.zeros_like(T); w_slope[m] = tc / (tc @ tc)
    dt_means = T[read].mean() - T[datum].mean()
    w_pre = w_none - dt_means * w_slope
    # holds-only joint fit
    mh = ((T >= 2) & (T < 4)) | (T >= 15)
    Ah = np.column_stack([(T[mh] >= 15).astype(float), T[mh],
                          np.ones(mh.sum())])
    w_holds = np.zeros_like(T)
    w_holds[mh] = np.linalg.pinv(Ah)[0]
    w_holds_drift = np.zeros_like(T)
    w_holds_drift[mh] = np.linalg.pinv(Ah)[1]
    # full-cycle joint fit (Day 3)
    A = np.column_stack([CR, CE, CC, T, np.ones_like(T)])
    pinv = np.linalg.pinv(A)
    return {
        "none": (w_none, 0.0, None),
        "calibrated": (w_none, -2e-5 * dt_means, None),
        "preload": (w_pre, 0.0, w_slope),
        "holds": (w_holds, 0.0, w_holds_drift),
        "full": (pinv[0], -pinv[0] @ BASE, pinv[3]),
    }


FUN = functionals()


def scenario_signals(name, rng):
    """Return (meas matrix N x len(T), true drift per trial)."""
    drift = np.full(N, 2e-5)
    elastic, creep = 0.040, 0.002
    extra = np.zeros((N, len(T)))
    if name == "unknown_drift":
        drift = rng.uniform(-1e-4, 2e-4, N)
    elif name == "high_drift":
        drift = np.full(N, 1.5e-4)
    elif name == "thermal_quad":
        extra = 5e-6 * T ** 2
    elif name == "vibration":
        phase = rng.uniform(0, 2 * np.pi, (N, 1))
        extra = 0.001 * np.sin(2 * np.pi * 2 * T + phase)
    elif name == "elastic_mismatch":
        elastic = 0.052
        drift = rng.uniform(-1e-4, 2e-4, N)
    elif name == "step_slip":
        extra = 0.001 * (T >= 10)
    true = BASE + RESID_REF * CR + elastic * CE + creep * CC
    meas = (true + drift[:, None] * T + extra
            + NOISE * rng.standard_normal((N, len(T))))
    return meas, drift


SCENARIOS = ["nominal", "unknown_drift", "high_drift", "thermal_quad",
             "vibration", "elastic_mismatch", "step_slip"]


def main():
    t0 = time.time()
    rows, summary = [], {}
    for si, name in enumerate(SCENARIOS):
        rng = np.random.default_rng(4200 + si)
        meas, drift_true = scenario_signals(name, rng)
        summary[name] = {}
        for method, (w, const, w_drift) in FUN.items():
            resid = meas @ w + const
            err_hrc = (100 - resid / 0.002) - 45
            rmse = float(np.sqrt(np.mean(err_hrc ** 2)))
            bias = float(np.mean(err_hrc))
            drift_rmse = None
            if w_drift is not None:
                d_est = meas @ w_drift
                if method == "full":
                    d_est = d_est - (np.linalg.pinv(
                        np.column_stack([CR, CE, CC, T,
                                         np.ones_like(T)]))[3] @ BASE)
                drift_rmse = float(np.sqrt(np.mean(
                    (d_est - drift_true) ** 2)))
            summary[name][method] = {"hrc_rmse": rmse, "hrc_bias": bias,
                                     "drift_rmse": drift_rmse}
            rows.append([name, method, N, f"{rmse:.4f}", f"{bias:+.4f}",
                         "" if drift_rmse is None else f"{drift_rmse:.3e}"])
            print(f"{name:18s} {method:11s} HRC RMSE {rmse:.3f} "
                  f"bias {bias:+.3f}"
                  + ("" if drift_rmse is None
                     else f" drift RMSE {drift_rmse:.2e}"))
    elapsed = time.time() - t0

    with open(RESULTS / "drift_trials.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "method", "trials", "hrc_rmse",
                    "hrc_bias", "drift_rmse_mm_per_s"])
        w.writerows(rows)

    metrics = {
        "trials_per_scenario": N,
        "scenarios": len(SCENARIOS),
        "elapsed_s": round(elapsed, 2),
        "nominal_full_hrc_rmse": summary["nominal"]["full"]["hrc_rmse"],
        "nominal_calibrated_hrc_rmse":
            summary["nominal"]["calibrated"]["hrc_rmse"],
        "nominal_preload_hrc_rmse":
            summary["nominal"]["preload"]["hrc_rmse"],
        "unknown_full_hrc_rmse":
            summary["unknown_drift"]["full"]["hrc_rmse"],
        "unknown_calibrated_hrc_rmse":
            summary["unknown_drift"]["calibrated"]["hrc_rmse"],
        "unknown_none_hrc_rmse": summary["unknown_drift"]["none"]["hrc_rmse"],
        "unknown_full_drift_rmse":
            summary["unknown_drift"]["full"]["drift_rmse"],
        "elastic_mismatch_full_hrc_rmse":
            summary["elastic_mismatch"]["full"]["hrc_rmse"],
        "step_full_hrc_rmse": summary["step_slip"]["full"]["hrc_rmse"],
        "step_full_hrc_bias": summary["step_slip"]["full"]["hrc_bias"],
    }
    (RESULTS / "day3_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))

    # ---- proof plot ----
    rng = np.random.default_rng(42)
    drift_true = 1.5e-4
    meas1 = (BASE + RESID_REF * CR + 0.040 * CE + 0.002 * CC
             + drift_true * T + NOISE * rng.standard_normal(len(T)))
    A = np.column_stack([CR, CE, CC, T, np.ones_like(T)])
    x = np.linalg.lstsq(A, meas1 - BASE, rcond=None)[0]
    fit = BASE + A @ x

    fig, axes = plt.subplots(1, 3, figsize=(16, 9),
                             gridspec_kw={"width_ratios": [1.3, 1.3, 0.9]})
    fig.patch.set_facecolor("#0b1f17")
    for ax in axes:
        ax.set_facecolor("#10291e"); ax.tick_params(colors="white")
        for s in ax.spines.values():
            s.set_color("#3f7d5c")
        ax.grid(color="#2c5c44", alpha=0.6)
        ax.title.set_color("white"); ax.xaxis.label.set_color("white")
        ax.yaxis.label.set_color("white")
    axes[0].plot(T, meas1, ".", color="#ffb454", ms=3,
                 label="sensor (unknown drift 1.5e-4 mm/s + noise)")
    axes[0].plot(T, fit, color="#6ec6ff", lw=2,
                 label=f"joint fit: drift est {x[3]:.2e} mm/s")
    axes[0].set_xlabel("Time (s)"); axes[0].set_ylabel("Depth (mm)")
    axes[0].set_title("Full-cycle joint least-squares fit\n"
                      f"readout {100 - x[0]/0.002:.2f} HRC (ref 45)")
    axes[0].legend(facecolor="#10291e", labelcolor="white", fontsize=9)

    methods = ["none", "calibrated", "preload", "holds", "full"]
    labels = ["none", "calibrated\n(Day 1/2)", "preload\nslope", "holds\nonly",
              "full joint\n(Day 3)"]
    colors = ["#8a8a8a", "#ffb454", "#ff7a7a", "#c9a6ff", "#7ee2a8"]
    scen_plot = ["nominal", "unknown_drift", "elastic_mismatch"]
    width = 0.16
    for i, (mth, lab, col) in enumerate(zip(methods, labels, colors)):
        vals = [summary[s][mth]["hrc_rmse"] for s in scen_plot]
        axes[1].bar(np.arange(len(scen_plot)) + (i - 2) * width, vals,
                    width, label=lab, color=col)
    axes[1].axhline(0.5, color="white", ls="--", lw=1)
    axes[1].text(2.45, 0.53, "0.5 HRC depth-accuracy\ntarget (E18/ISO 6508)",
                 color="white", fontsize=8, ha="right")
    axes[1].set_xticks(range(len(scen_plot)))
    axes[1].set_xticklabels(["nominal\ndrift", "unknown\ndrift",
                             "elastic +30%\n+ unknown drift"],
                            color="white")
    axes[1].set_ylabel("HRC error RMSE (2000 trials each)")
    axes[1].set_title("Correction method vs scenario")
    axes[1].legend(facecolor="#10291e", labelcolor="white", fontsize=8)

    scen_all = SCENARIOS
    vals = [summary[s]["full"]["hrc_rmse"] for s in scen_all]
    axes[2].barh(range(len(scen_all)), vals, color="#7ee2a8")
    axes[2].set_yticks(range(len(scen_all)))
    axes[2].set_yticklabels([s.replace("_", " ") for s in scen_all],
                            color="white", fontsize=9)
    axes[2].invert_yaxis()
    axes[2].set_xlabel("Day 3 full-joint HRC RMSE")
    axes[2].set_title("Disturbance suite\n(full joint estimator)")
    for i, v in enumerate(vals):
        axes[2].text(v + 0.01, i, f"{v:.3f}", color="white", va="center",
                     fontsize=9)
    fig.suptitle("Rockwell Hardness Tester Digital Twin — EQ-004 "
                 "(EEE 301/351)\nDay 3: drift estimated from the signal, "
                 "not assumed | synthetic 45 HRC reference",
                 color="white", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    proof = RESULTS / "day3_drift_proof.png"
    fig.savefig(proof, dpi=100, facecolor=fig.get_facecolor())
    print(f"Proof: {proof} ({proof.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
