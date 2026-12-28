#!/usr/bin/env python3
"""Day 6: synthetic-benchmark validation sweep across the HRC range.

Limit attacked: Days 1-5 graded the twin at 25/45/62 HRC with an
estimator whose model matches the generator, so bias ~ 0 was partly
built in (stated Day 5). A sweep at three points cannot see a slope
error, and a matched model cannot see what real machines suffer:
geometry/gain errors and physics the estimator does not contain.

Best practice checked: HRC applicable range is 20-70 (ISO 6508-1 /
ASTM E18, diamond cone, 150 kgf); verification uses certified blocks
bracketing the working range, bias limit +/-1.5 HRC, repeatability
range <= max(0.02*(100-Hmean), 0.8) HRC. One HRC point = 0.002 mm
residual depth, so a fixed depth error is a fixed HRC error, while a
proportional depth error grows toward the soft end (deeper indent).

Acceptance criteria (stated before results):
1. Nominal sweep 20-70 HRC step 5 (11 points), 2,000 cycles/point,
   unknown drift U(-1e-4,2e-4) mm/s + noise sigma 0.3 um: |bias|
   <= 0.05 HRC at every point, std 0.09-0.14 HRC and flat vs level,
   readout-vs-reference linearity slope 1.000 +/- 0.002,
   intercept within +/-0.1 HRC.
2. Mismatches the estimator does NOT contain, same sweep:
   (a) cone-geometry error: true residual depth scaled +1%
       (predicted bias -0.01*(100-ref): -0.80 HRC at 20, -0.30 at
       70 -- consumes >50% of the ISO bias budget at the soft end);
   (b) depth-sensor gain +0.5%;
   (c) viscoelastic recovery tail after unload (4 um, tau 3 s)
       absent from the estimator model;
   (d) elastic recovery +30% (0.052 mm) -- predicted harmless,
       because the joint fit estimates the elastic coefficient.
   Measured bias must match the analytic prediction within
   0.06 HRC where a prediction exists.
3. Two-point calibration the way labs bracket a range: fit
   corrected = a*reading + b on synthetic blocks at 25 and 65 HRC
   (means of 2,000 cycles) for the cone-error machine, apply across
   20-70: max |bias| after <= 0.05 HRC (vs 0.80 before). Also
   propagate certified-block uncertainty: block values wrong by
   +0.3/-0.3 HRC must leave a visible residual slope (calibration
   transfers block error, it does not erase it).
4. Out-of-range honesty: at 10 and 80 HRC the maths still returns a
   number; the twin must flag readings outside 20-70 instead of
   reporting them as valid HRC. Flag rate 100% at 10/80, and the
   boundary behaviour at exactly 20/70 is measured, not hidden.

Outputs: results/validation_trials.csv, results/day6_metrics.json,
results/day6_validation_proof.png. All specimens synthetic.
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
REFS = np.arange(20, 71, 5, dtype=float)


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
A = np.column_stack([CR, CE, CC, T, np.ones_like(T)])
PINV = np.linalg.pinv(A)
# viscoelastic tail shape: extra depth after unload begins (t>=13)
TAIL = np.where(T >= 13, 0.004 * np.exp(-(T - 13) / 3.0), 0.0)


def run(ref, scenario, rng):
    resid = (100 - ref) * 0.002
    elastic = 0.040
    extra = np.zeros_like(T)
    gain = 1.0
    if scenario == "cone_error_1pct":
        resid = resid * 1.01
    elif scenario == "sensor_gain_0p5pct":
        gain = 1.005
    elif scenario == "viscoelastic_tail":
        extra = TAIL
    elif scenario == "elastic_plus30pct":
        elastic = 0.052
    elif scenario != "nominal":
        raise ValueError(scenario)
    drift = rng.uniform(-1e-4, 2e-4, (N, 1))
    true = BASE + resid * CR + elastic * CE + 0.002 * CC + extra
    meas = gain * true + drift * T + NOISE * rng.standard_normal((N, len(T)))
    return 100 - (meas @ PINV[0] - PINV[0] @ BASE) / 0.002


def main():
    t0 = time.time()
    scenarios = ["nominal", "cone_error_1pct", "sensor_gain_0p5pct",
                 "viscoelastic_tail", "elastic_plus30pct"]
    rows, means = [], {}
    for si, scen in enumerate(scenarios):
        means[scen] = []
        for ref in REFS:
            rng = np.random.default_rng(20261228 + 1000 * si + int(ref))
            hrc = run(ref, scen, rng)
            row = {"scenario": scen, "ref_hrc": ref, "n": N,
                   "mean_hrc": round(float(hrc.mean()), 4),
                   "bias_hrc": round(float(hrc.mean() - ref), 4),
                   "std_hrc": round(float(hrc.std(ddof=1)), 4),
                   "rmse_hrc": round(float(np.sqrt(np.mean((hrc - ref) ** 2))), 4),
                   "residual_depth_mm": round(float((100 - ref) * 0.002), 4),
                   "iso_bias_budget_used_pct": round(
                       float(abs(hrc.mean() - ref) / 1.5 * 100), 1)}
            rows.append(row); means[scen].append(hrc.mean())
            print(row)
    means = {k: np.array(v) for k, v in means.items()}

    # linearity of nominal readout vs reference
    slope, intercept = np.polyfit(REFS, means["nominal"], 1)
    print(f"nominal linearity: slope {slope:.5f} intercept {intercept:+.4f}")

    # analytic predictions
    pred_cone = -0.01 * (100 - REFS)
    cone_bias = means["cone_error_1pct"] - REFS
    print("cone bias measured", np.round(cone_bias, 3))
    print("cone bias predicted", np.round(pred_cone, 3),
          "max dev", float(np.max(np.abs(cone_bias - pred_cone))))

    # two-point calibration on cone-error machine, blocks 25/62
    def calibrate(block_err=(0.0, 0.0)):
        i25, i65 = list(REFS).index(25), list(REFS).index(65)
        x = np.array([means["cone_error_1pct"][i25],
                      means["cone_error_1pct"][i65]])
        y = np.array([25 + block_err[0], 65 + block_err[1]], dtype=float)
        a, b = np.polyfit(x, y, 1)
        return a, b, a * means["cone_error_1pct"] + b - REFS

    a, b, cal_bias = calibrate()
    print(f"two-point cal: a={a:.5f} b={b:+.4f} max|bias| "
          f"{np.max(np.abs(cal_bias)):.4f} (before "
          f"{np.max(np.abs(cone_bias)):.4f})")
    a2, b2, cal_bias_err = calibrate(block_err=(0.3, -0.3))
    print(f"cal with block cert errors +0.3/-0.3: max|bias| "
          f"{np.max(np.abs(cal_bias_err)):.4f}, bias at 20/70 "
          f"{cal_bias_err[0]:+.3f}/{cal_bias_err[-1]:+.3f}")

    # out-of-range behaviour
    oor = {}
    for ref in (10, 20, 70, 80):
        rng = np.random.default_rng(20261228 + 9000 + ref)
        hrc = run(ref, "nominal", rng)
        oor[ref] = {"mean": round(float(hrc.mean()), 3),
                    "flag_rate": round(float(np.mean((hrc < 20) | (hrc > 70))), 4)}
        print("out-of-range check", ref, oor[ref])

    elapsed = time.time() - t0
    with open(RESULTS / "validation_trials.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    nom = [r for r in rows if r["scenario"] == "nominal"]
    metrics = {
        "sweep_points": len(REFS), "cycles_per_point": N,
        "scenarios": len(scenarios),
        "total_cycles": int(len(REFS) * N * len(scenarios)),
        "monte_carlo_elapsed_s": round(elapsed, 2),
        "nominal_max_abs_bias_hrc": max(abs(r["bias_hrc"]) for r in nom),
        "nominal_std_min_hrc": min(r["std_hrc"] for r in nom),
        "nominal_std_max_hrc": max(r["std_hrc"] for r in nom),
        "nominal_linearity_slope": round(float(slope), 5),
        "nominal_linearity_intercept_hrc": round(float(intercept), 4),
        "cone_bias_20hrc": round(float(cone_bias[0]), 4),
        "cone_bias_70hrc": round(float(cone_bias[-1]), 4),
        "cone_bias_max_dev_from_prediction_hrc": round(
            float(np.max(np.abs(cone_bias - pred_cone))), 4),
        "cone_bias_budget_used_20hrc_pct": round(
            float(abs(cone_bias[0]) / 1.5 * 100), 1),
        "gain_bias_20hrc": round(float(means["sensor_gain_0p5pct"][0] - 20), 4),
        "gain_bias_70hrc": round(float(means["sensor_gain_0p5pct"][-1] - 70), 4),
        "tail_bias_mean_hrc": round(float(np.mean(
            means["viscoelastic_tail"] - REFS)), 4),
        "elastic30_max_abs_bias_hrc": round(float(np.max(np.abs(
            means["elastic_plus30pct"] - REFS))), 4),
        "cal_slope_a": round(float(a), 5),
        "cal_max_abs_bias_hrc": round(float(np.max(np.abs(cal_bias))), 4),
        "cal_block_err_max_abs_bias_hrc": round(
            float(np.max(np.abs(cal_bias_err))), 4),
        "oor_flag_rate_10hrc": oor[10]["flag_rate"],
        "oor_flag_rate_80hrc": oor[80]["flag_rate"],
        "boundary_flag_rate_20hrc": oor[20]["flag_rate"],
        "boundary_flag_rate_70hrc": oor[70]["flag_rate"],
    }
    (RESULTS / "day6_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))

    # ---- proof figure ----
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    fig.suptitle("EQ-004 Day 6 — validation sweep 20-70 HRC, model "
                 "mismatches injected (synthetic)", fontsize=12)
    ax = axes[0, 0]
    ax.plot(REFS, means["nominal"], "o-", label="nominal readout mean")
    ax.plot(REFS, REFS, "k--", lw=1, label="ideal (slope 1)")
    ax.set_xlabel("reference hardness (HRC)")
    ax.set_ylabel("twin readout (HRC)")
    ax.set_title(f"Linearity: slope {slope:.4f}, intercept {intercept:+.3f} HRC")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = axes[0, 1]
    for scen, lab in [("nominal", "nominal (matched model)"),
                      ("cone_error_1pct", "cone geometry +1% depth"),
                      ("sensor_gain_0p5pct", "sensor gain +0.5%"),
                      ("viscoelastic_tail", "viscoelastic tail 4 um"),
                      ("elastic_plus30pct", "elastic recovery +30%")]:
        ax.plot(REFS, means[scen] - REFS, "o-", ms=3, label=lab)
    ax.axhline(1.5, color="r", ls="--", lw=1)
    ax.axhline(-1.5, color="r", ls="--", lw=1, label="ISO bias limit ±1.5")
    ax.set_xlabel("reference hardness (HRC)"); ax.set_ylabel("bias (HRC)")
    ax.set_title("Bias vs level: proportional errors grow at soft end")
    ax.legend(fontsize=7); ax.grid(alpha=0.3)

    ax = axes[1, 0]
    stds = [r["std_hrc"] for r in nom]
    ax.plot(REFS, stds, "o-")
    ax.set_xlabel("reference hardness (HRC)"); ax.set_ylabel("std (HRC)")
    ax.set_title("Scatter flat vs level (fixed depth noise / 0.002 mm)")
    ax.grid(alpha=0.3)
    ax.set_ylim(0, max(stds) * 1.6)

    ax = axes[1, 1]
    ax.plot(REFS, cone_bias, "o-", label="cone-error machine, uncalibrated")
    ax.plot(REFS, cal_bias, "s-", label="after two-point cal (25/65 blocks)")
    ax.plot(REFS, cal_bias_err, "^--",
            label="cal with block cert errors +0.3/-0.3 HRC")
    ax.axhline(0, color="k", lw=1)
    ax.set_xlabel("reference hardness (HRC)"); ax.set_ylabel("bias (HRC)")
    ax.set_title("Bracketing-block calibration removes slope error")
    ax.legend(fontsize=7); ax.grid(alpha=0.3)

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(RESULTS / "day6_validation_proof.png", dpi=150)
    print("wrote validation_trials.csv, day6_metrics.json, "
          "day6_validation_proof.png")


if __name__ == "__main__":
    main()
