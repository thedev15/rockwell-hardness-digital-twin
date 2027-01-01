"""Day 10: adaptive estimator selection (EQ-004) + submission polish.

Limit found (Day 9 trade-off, unresolved): the extended estimator removes
frame-compliance / thermal-transient bias but costs sigma 0.114 -> 0.160
HRC (+41%) on every cycle, including the majority where those effects are
absent. A fixed choice forces the operator to guess the machine's state
before measuring. Yesterday's method (always-extended) must not simply
repeat.

Best practice checked 1 Jan 2027: nested-model selection -- F-test / AIC /
BIC charge each extra parameter for the fit improvement it must earn
(BIC penalty log(n) per parameter; AIC 2; F-test through degrees of
freedom). The Day 3 model is nested in the Day 9 model (extra datum-shape
and thermal amplitudes = 0), so all three apply. This script compares
BIC, AIC and F(alpha=0.01) selection honestly. Initial hypothesis was
BIC (stronger penalty protects the nominal case); it FAILED criteria
2 and 5 below (thermal 0.5 K RMSE 0.228, mixed 0.183 vs always-ext
0.175) -- log(361)=5.89/parameter is too conservative at this n.
AIC failed criterion 1 (nominal RMSE 0.136, 14.6% false-select).
F(alpha=0.01) passed all criteria, so estimate_drift.m mode 'auto'
ships the F-test (operator GUI toggle: Auto / Day 3 / Extended).
Criteria were not moved; the method changed on evidence.

Acceptance criteria (stated before results):
1. Nominal: adaptive RMSE <= 0.125 HRC (near Day 3's 0.114, far
   below always-extended 0.160); extended-selection rate < 10%.
2. Thermal transient 0.5 K tau 6: adaptive |bias| < 0.05 HRC and
   RMSE < 0.20 (Day 3 bias +0.48 / RMSE 0.50).
3. Compliance 0.10 um/kgf: adaptive |bias| < 0.05 HRC (Day 3 +0.79).
4. Combined (compliance + hysteresis + thermal): adaptive RMSE < 0.27
   (near always-extended 0.24, vs Day 3 0.72); hysteresis remainder
   remains, stated not hidden.
5. Mixed population (50% nominal, 20% thermal 0.5 K, 15% compliance
   0.05, 15% combined): adaptive overall RMSE beats BOTH fixed
   estimators -- the actual operator situation.
6. Transition honesty: small thermal amplitudes (0.05-0.25 K) reported
   with selection rates; no claim adaptive beats an oracle there.
7. Uncertainty budget refreshed with the thermal term: conditional
   U(k=2) nominal vs thermal-present, vs Day 7's 0.41 HRC.
8. All Octave test files pass (checked separately; if Octave is
   unavailable today that is stated, not claimed).

Monte Carlo: 4,000 cycles per scenario, vectorised projection matrices,
noise sigma 0.3 um, drift 2e-5 mm/s, 45 HRC synthetic benchmark,
thermal coefficient 0.003 mm/K (labelled assumption, Day 9).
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
F_CRIT_2_354_A01 = 4.66  # F(2, ~354) 99th percentile, approx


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


def stats(err):
    return (float(err.mean()), float(err.std(ddof=1)),
            float(np.sqrt(np.mean(err ** 2))))


def main():
    t0 = time.time()
    rng = np.random.default_rng(20270101)
    t = np.arange(0, 18.0001, 0.05)
    n = len(t)
    base, cr, ce, cc, load, hyst = shapes(t)
    y0 = base + 0.11 * cr + 0.04 * ce + 0.002 * cc + 2e-5 * t

    A_full = np.column_stack([cr, ce, cc, t, np.ones_like(t)])
    A_ext = np.column_stack([cr, ce, cc, t, np.ones_like(t),
                             base / 0.02, 1 - np.exp(-t / 6)])
    pinv = {k: np.linalg.pinv(A) for k, A in
            [("day3", A_full), ("ext", A_ext)]}
    Amat = {"day3": A_full, "ext": A_ext}

    scenarios = {
        "nominal": y0,
        "comp_0.05": y0 + 5e-5 * load,
        "comp_0.10": y0 + 1e-4 * load,
        "thermal_0.05K": y0 + 0.003 * 0.05 * thermal_shape(t, 6),
        "thermal_0.10K": y0 + 0.003 * 0.10 * thermal_shape(t, 6),
        "thermal_0.25K": y0 + 0.003 * 0.25 * thermal_shape(t, 6),
        "thermal_0.5K": y0 + 0.003 * 0.5 * thermal_shape(t, 6),
        "thermal_1K": y0 + 0.003 * 1.0 * thermal_shape(t, 6),
        "thermal_0.5K_tau3": y0 + 0.003 * 0.5 * thermal_shape(t, 3),
        "hyst_5pct_C0.05": y0 + 5e-5 * load + 0.05 * 5e-5 * 140 * hyst,
        "combined": y0 + 5e-5 * load + 0.05 * 5e-5 * 140 * hyst
                    + 0.003 * 0.5 * thermal_shape(t, 6),
    }

    rows, metrics = [], {"day": 10, "trials_per_scenario": N}
    errs = {}  # (scenario, method) -> err array, for mixed population
    for sname, y in scenarios.items():
        noise = rng.normal(0, NOISE, (N, n))
        Y = (y - base)[None, :] + noise
        err, rss = {}, {}
        for ename in ("day3", "ext"):
            coef = Y @ pinv[ename].T          # N x p
            resid_depth = coef[:, 0]
            err[ename] = -(resid_depth - 0.11) / 0.002
            fit = coef @ Amat[ename].T
            rss[ename] = np.sum((Y - fit) ** 2, axis=1)
        # Nested-model selection criteria (ext has 2 extra parameters).
        bic = {k: n * np.log(rss[k] / n) + Amat[k].shape[1] * np.log(n)
               for k in rss}
        aic = {k: n * np.log(rss[k] / n) + 2 * Amat[k].shape[1]
               for k in rss}
        fstat = ((rss["day3"] - rss["ext"]) / 2) / (rss["ext"] / (n - 7))
        sel = {
            "adaptive_bic": bic["ext"] < bic["day3"],
            "adaptive_aic": aic["ext"] < aic["day3"],
            "adaptive_f01": fstat > F_CRIT_2_354_A01,
        }
        methods = {"day3": err["day3"], "ext": err["ext"]}
        for mname, chosen in sel.items():
            methods[mname] = np.where(chosen, err["ext"], err["day3"])
            metrics[f"{sname}_{mname}_sel_ext_rate"] = round(
                float(chosen.mean()), 4)
        for mname, e in methods.items():
            bias, std, rmse = stats(e)
            errs[(sname, mname)] = e
            rows.append({"scenario": sname, "method": mname,
                         "bias_hrc": round(bias, 4),
                         "std_hrc": round(std, 4),
                         "rmse_hrc": round(rmse, 4),
                         "sel_ext_rate": round(float(
                             sel[mname].mean()), 4)
                         if mname in sel else ""})
            metrics[f"{sname}_{mname}_bias"] = round(bias, 4)
            metrics[f"{sname}_{mname}_rmse"] = round(rmse, 4)
            print(f"{sname:20s} {mname:13s} bias={bias:+.4f} "
                  f"std={std:.4f} rmse={rmse:.4f}"
                  + (f" sel_ext={sel[mname].mean():.3f}"
                     if mname in sel else ""))

    # Criterion 5: mixed population, resampled with stated weights.
    mix = [("nominal", 0.50), ("thermal_0.5K", 0.20),
           ("comp_0.05", 0.15), ("combined", 0.15)]
    for mname in ("day3", "ext", "adaptive_bic", "adaptive_aic",
                  "adaptive_f01"):
        pooled = np.concatenate([
            errs[(s, mname)][:int(w * N)] for s, w in mix])
        bias, std, rmse = stats(pooled)
        metrics[f"mixed_{mname}_rmse"] = round(rmse, 4)
        metrics[f"mixed_{mname}_bias"] = round(bias, 4)
        print(f"MIXED                {mname:13s} bias={bias:+.4f} "
              f"rmse={rmse:.4f} (n={len(pooled)})")

    # Criterion 7: refreshed uncertainty budget (HRC), conditional.
    # Day 7 terms: block certificate u=0.1732 (dominant, systematic),
    # nominal bias 0.0017, cone-after-cal 0.0039. Repeatability now
    # conditional on estimator state; thermal-present uses adaptive
    # RMSE at 0.5 K as the repeatability+residual term.
    u_cert, u_bias, u_cone = 0.1732, 0.0017, 0.0039
    for label, u_rep in [
            ("nominal_adaptive", metrics["nominal_adaptive_f01_rmse"]),
            ("nominal_always_ext", metrics["nominal_ext_rmse"]),
            ("thermal05_adaptive", metrics["thermal_0.5K_adaptive_f01_rmse"]),
            ("thermal05_day3_bias_excluded",
             metrics["thermal_0.5K_day3_rmse"])]:
        u = float(np.sqrt(u_rep ** 2 + u_cert ** 2 + u_bias ** 2
                          + u_cone ** 2))
        metrics[f"U_k2_{label}"] = round(2 * u, 4)
        print(f"U(k=2) {label:32s} u_rep={u_rep:.4f} U={2*u:.4f} HRC")

    metrics["elapsed_s"] = round(time.time() - t0, 2)
    with open(f"{ROOT}/results/adaptive_trials.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    with open(f"{ROOT}/results/day10_metrics.json", "w") as f:
        json.dump(metrics, f, indent=1)

    # Proof plot: RMSE by scenario (3 methods) + selection-rate transition.
    labels = list(scenarios)
    x = np.arange(len(labels))
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.5),
                             gridspec_kw={"height_ratios": [3, 2]})
    for i, (mname, lab) in enumerate([
            ("day3", "Day 3 fixed"), ("ext", "Day 9 extended fixed"),
            ("adaptive_f01", "Day 10 adaptive (F-test)")]):
        vals = [metrics[f"{s}_{mname}_rmse"] for s in labels]
        axes[0].bar(x + (i - 1) * 0.27, vals, 0.27, label=lab)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
    axes[0].set_ylabel("HRC RMSE (45 HRC synthetic, 4,000 cycles each)")
    axes[0].set_title("EQ-004 Day 10: adaptive estimator selection (F-test a=0.01)\n"
                      "nominal precision kept, thermal/compliance bias "
                      "still removed")
    axes[0].legend(fontsize=8)
    therm = ["thermal_0.05K", "thermal_0.10K", "thermal_0.25K",
             "thermal_0.5K", "thermal_1K"]
    amps = [0.05, 0.10, 0.25, 0.5, 1.0]
    for mname, lab in [("adaptive_bic", "BIC"), ("adaptive_aic", "AIC"),
                       ("adaptive_f01", "F-test a=0.01")]:
        axes[1].plot(amps, [metrics[f"{s}_{mname}_sel_ext_rate"]
                            for s in therm], "o-", label=lab)
    axes[1].axhline(metrics["nominal_adaptive_f01_sel_ext_rate"],
                    color="gray", ls="--", lw=1,
                    label="nominal F-test false-select rate")
    axes[1].set_xlabel("Thermal transient amplitude (K over cycle, tau 6 s)")
    axes[1].set_ylabel("P(extended model selected)")
    axes[1].set_title("Selection transition: extra physics must earn "
                      "its parameters")
    axes[1].legend(fontsize=8); axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(f"{ROOT}/results/day10_adaptive_proof.png", dpi=150)
    print("wrote results/adaptive_trials.csv, day10_metrics.json, "
          "day10_adaptive_proof.png")


if __name__ == "__main__":
    main()
