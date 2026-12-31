"""Day 9: frame compliance + temperature disturbance scenarios (EQ-004).

Limit found: the twin modelled the specimen and the sensor, but not the
machine itself. Two unmodelled physics terms named since Week 1:
frame compliance (elastic deflection under load, plus hysteresis that
does not recover on unload) and temperature (thermal expansion of the
frame/indenter column during the 18 s cycle).

Theory checked before running:
- Pure compliance C*load(t): datum and readout are both at preload, so
  it LOOKS like it should cancel. It does not in the Day 3 joint fit:
  during the 0-2 s preload ramp the load rises while the estimator's
  elastic shape is still zero and the datum profile has no free
  amplitude, so least squares spreads that segment into the residual.
  Fix: add the datum-profile shape as a basis (C*load = 10C*datum_shape
  + 140C*elastic_shape exactly). Cost: extra basis raises sigma.
- Hysteresis (fraction of the compliance swing not recovered): its
  shape satisfies cr = ce + hyst EXACTLY, so it is unidentifiable from
  residual + elastic in a single cycle. No basis can fix it; only block
  calibration (constant offset at fixed load) or a load-variation
  experiment can see it.
- Linear temperature ramp: absorbed by the linear drift term.
- Exponential thermal transient (column warming toward ambient, tau
  comparable to the cycle): curved, leaks past the linear drift fit.
  Fix: thermal basis 1-exp(-t/6s) with unknown amplitude; sensitivity
  to tau mismatch checked at tau = 3 / 12 s.
- Constant biases (compliance, hysteresis at fixed load) are absorbed
  by reference-block calibration; cycle-varying thermal bias is not.
  That hierarchy decides what actually threatens a calibrated lab.

Acceptance criteria (stated before results):
1. Compliance 0.1 um/kgf: Day 3 bias > +0.5 HRC; extended |bias| < 0.02.
2. Hysteresis 5% at C=0.05: extended bias within 0.02 of analytic
   -0.175 HRC (unidentifiable remainder, stated not hidden).
3. Temp ramp 0.2 K/cycle: |bias| < 0.02 both estimators.
4. Thermal transient 0.5 K tau 6: Day 3 bias > +0.3; extended < 0.02;
   tau mismatch 3/12 s: extended |bias| < 0.15.
5. Sigma cost of extended estimator reported; nominal RMSE trade-off
   stated (extended only wins when frame/thermal terms are present).
6. All Octave test files pass (checked separately).

Monte Carlo: 4,000 cycles per scenario x estimator, vectorised via
precomputed projection matrices; noise sigma 0.3 um, drift 2e-5 mm/s,
specimen 45 HRC synthetic benchmark, thermal coefficient 0.003 mm/K
(steel alpha*L, alpha=12e-6/K, L=250 mm, labelled assumption).
"""
import csv
import json
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = __file__.rsplit("/python/", 1)[0]
N = 4000
NOISE = 3e-4


def ss(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def shapes(t):
    base = np.zeros_like(t); cr = np.zeros_like(t); ce = np.zeros_like(t)
    cc = np.zeros_like(t); load = np.zeros_like(t)
    for i, tk in enumerate(t):
        if tk < 2:
            base[i] = 0.02 * ss(tk / 2); load[i] = 10 * ss(tk / 2)
        elif tk < 4:
            base[i] = 0.02; load[i] = 10
        elif tk < 9:
            s = ss((tk - 4) / 5); base[i] = 0.02; cr[i] = s; ce[i] = s
            load[i] = 10 + 140 * s
        elif tk < 13:
            base[i] = 0.02; cr[i] = 1; ce[i] = 1
            cc[i] = ss((tk - 9) / 4); load[i] = 150
        elif tk < 15:
            s = ss((tk - 13) / 2); base[i] = 0.02; cr[i] = 1
            ce[i] = 1 - s; cc[i] = 1 - s; load[i] = 150 - 140 * s
        else:
            base[i] = 0.02; cr[i] = 1; load[i] = 10
    hyst = np.where(t < 13, 0, np.where(t < 15, ss((t - 13) / 2), 1.0))
    return base, cr, ce, cc, load, hyst


def thermal_shape(t, tau):
    s = 1 - np.exp(-t / tau)
    return s / (1 - np.exp(-18 / tau))


def main():
    t0 = time.time()
    rng = np.random.default_rng(20261231)
    t = np.arange(0, 18.0001, 0.05)
    base, cr, ce, cc, load, hyst = shapes(t)
    y0 = base + 0.11 * cr + 0.04 * ce + 0.002 * cc + 2e-5 * t

    A_full = np.column_stack([cr, ce, cc, t, np.ones_like(t)])
    A_ext = np.column_stack([cr, ce, cc, t, np.ones_like(t),
                             base / 0.02, 1 - np.exp(-t / 6)])
    proj = {name: np.linalg.pinv(A) for name, A in
            [("day3", A_full), ("ext", A_ext)]}

    scenarios = {
        "nominal": y0,
        "comp_0.02": y0 + 2e-5 * load,
        "comp_0.05": y0 + 5e-5 * load,
        "comp_0.10": y0 + 1e-4 * load,
        "hyst_5pct_C0.05": y0 + 5e-5 * load + 0.05 * 5e-5 * 140 * hyst,
        "hyst_10pct_C0.05": y0 + 5e-5 * load + 0.10 * 5e-5 * 140 * hyst,
        "temp_ramp_0.2K": y0 + 0.003 * 0.2 * (t / 18),
        "temp_exp_0.5K_tau6": y0 + 0.003 * 0.5 * thermal_shape(t, 6),
        "temp_exp_0.5K_tau3": y0 + 0.003 * 0.5 * thermal_shape(t, 3),
        "temp_exp_0.5K_tau12": y0 + 0.003 * 0.5 * thermal_shape(t, 12),
        "temp_exp_1K_tau6": y0 + 0.003 * 1.0 * thermal_shape(t, 6),
        "combined": y0 + 5e-5 * load + 0.05 * 5e-5 * 140 * hyst
                    + 0.003 * 0.5 * thermal_shape(t, 6),
    }

    rows, metrics = [], {"day": 9, "trials_per_scenario": N}
    for sname, y in scenarios.items():
        noise = rng.normal(0, NOISE, (N, len(t)))
        Y = (y - base)[None, :] + noise
        for ename, P in proj.items():
            resid = Y @ P[0]
            err = -(resid - 0.11) / 0.002
            bias, std = float(err.mean()), float(err.std(ddof=1))
            rmse = float(np.sqrt(np.mean(err ** 2)))
            rows.append({"scenario": sname, "estimator": ename,
                         "bias_hrc": round(bias, 4), "std_hrc": round(std, 4),
                         "rmse_hrc": round(rmse, 4)})
            metrics[f"{sname}_{ename}_bias"] = round(bias, 4)
            metrics[f"{sname}_{ename}_rmse"] = round(rmse, 4)
            print(f"{sname:22s} {ename:5s} bias={bias:+.4f} "
                  f"std={std:.4f} rmse={rmse:.4f}")

    metrics["elapsed_s"] = round(time.time() - t0, 2)
    with open(f"{ROOT}/results/frame_thermal_trials.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    with open(f"{ROOT}/results/day9_metrics.json", "w") as f:
        json.dump(metrics, f, indent=1)

    # Proof plot: bias by scenario, both estimators.
    labels = list(scenarios)
    b3 = [r["bias_hrc"] for r in rows if r["estimator"] == "day3"]
    be = [r["bias_hrc"] for r in rows if r["estimator"] == "ext"]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.bar(x - 0.2, b3, 0.4, label="Day 3 estimator")
    ax.bar(x + 0.2, be, 0.4, label="Day 9 extended (datum + thermal bases)")
    ax.axhline(0, color="k", lw=0.8)
    ax.axhline(-0.175, color="r", ls="--", lw=1,
               label="analytic hysteresis remainder -0.175 HRC")
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=35, ha="right",
                                         fontsize=8)
    ax.set_ylabel("HRC bias (45 HRC synthetic, 4,000 cycles each)")
    ax.set_title("EQ-004 Day 9: frame compliance + temperature bias\n"
                 "compliance/thermal fixed by extended fit; hysteresis "
                 "unidentifiable in one cycle")
    ax.legend(fontsize=8); fig.tight_layout()
    fig.savefig(f"{ROOT}/results/day9_frame_thermal_proof.png", dpi=150)
    print("wrote results/frame_thermal_trials.csv, day9_metrics.json, "
          "day9_frame_thermal_proof.png")


if __name__ == "__main__":
    main()
