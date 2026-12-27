#!/usr/bin/env python3
"""Day 5: repeatability statistics over many cycles.

ISO 6508-2 / ASTM E18 indirect-verification pattern: five indentations
per reference block, repeatability r = Hmax - Hmin of the group, bias
= group mean - certified value. Reported ISO 6508-2 HRC limits used
as the grading ruler (synthetic benchmark, not a real verification):
bias +/-1.5 HRC, range <= max(0.02*(100-Hmean), 0.8) HRC.

Acceptance criteria (stated before results):
1. Nominal, 3 synthetic blocks (25/45/62 HRC, the three ISO HRC
   ranges), 10,000 cycles each, unknown drift U(-1e-4,2e-4) mm/s per
   cycle + noise: |bias| <= 0.2 HRC, std <= 0.25 HRC, 5-group range
   p95 within the ISO range limit, group pass rate >= 99%.
2. Contaminated 45 HRC population (90% nominal, 5% 1 um slip,
   3% overload 165 kgf, 2% stuck sensor): reporting only fault-flag
   valid cycles must cut RMSE at least 5x vs reporting everything,
   and restore the 5-group pass rate to >= 99%.
3. Honest traps measured, not hidden: group range grows with group
   size (n=5 vs 20 vs 100 on identical readings), and a 20-cycle std
   estimate (Day 1 preview) is itself uncertain -- its sampling
   spread is reported against the 10,000-cycle std.

Outputs: results/repeatability_trials.csv, results/day5_metrics.json,
results/day5_repeatability_proof.png. All specimens synthetic.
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
DT, NOISE, N = 0.05, 3e-4, 10000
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
A = np.column_stack([CR, CE, CC, T, np.ones_like(T)])
Q, _ = np.linalg.qr(A)
PINV = np.linalg.pinv(A)

CAND = np.arange(1.0, 17.01, 0.25)
STEP_NORM, STEP_BANK = [], []
for tc in CAND:
    s = (T >= tc).astype(float)
    sp = s - Q @ (Q.T @ s)
    STEP_NORM.append(np.linalg.norm(sp))
    STEP_BANK.append(sp / np.linalg.norm(sp))
STEP_NORM = np.array(STEP_NORM)
STEP_BANK = np.array(STEP_BANK)
_q = T ** 2
QUAD = _q - Q @ (Q.T @ _q)
QUAD = QUAD / np.linalg.norm(QUAD)
VIB_BANKS = []
for fr in np.arange(0.5, 5.01, 0.25):
    M = np.column_stack([np.sin(2 * np.pi * fr * T),
                         np.cos(2 * np.pi * fr * T)])
    Mp = M - Q @ (Q.T @ M)
    qm, _ = np.linalg.qr(Mp)
    VIB_BANKS.append(qm)


def run_population(ref_hrc, rng, contaminated=False):
    """N cycles; returns hrc readings + valid flags (Day 4 detectors)."""
    resid = np.full(N, (100 - ref_hrc) * 0.002)
    extra = np.zeros((N, len(T)))
    max_load = np.full(N, 150.0)
    kind = np.zeros(N, dtype=int)  # 0 nominal 1 slip 2 overload 3 stuck
    if contaminated:
        u = rng.random(N)
        kind = np.where(u < 0.90, 0,
                        np.where(u < 0.95, 1,
                                 np.where(u < 0.98, 2, 3)))
        extra[kind == 1] = 0.001 * (T >= 10)
        resid[kind == 2] *= np.sqrt(165 / 150)  # synthetic cone scaling
        max_load[kind == 2] = 165.0
    drift = rng.uniform(-1e-4, 2e-4, (N, 1))
    true = BASE + resid[:, None] * CR + 0.040 * CE + 0.002 * CC
    meas = true + drift * T + extra + NOISE * rng.standard_normal((N, len(T)))
    if contaminated:
        k0 = int(np.searchsorted(T, 6.0))
        rows = kind == 3
        meas[rows, k0:] = meas[rows, k0:k0 + 1]

    # Day 4 detectors, vectorised (identical thresholds)
    m = (T >= 2) & (T < 4)
    d = np.diff(meas[:, m], axis=1)
    mad = np.median(np.abs(d - np.median(d, axis=1, keepdims=True)), axis=1)
    sigma = np.maximum(1.4826 * mad / np.sqrt(2), 5e-5)
    overload = max_load > 150 * 1.01
    same = np.zeros_like(meas, dtype=bool)
    same[:, 1:] = np.diff(meas, axis=1) == 0
    run = np.zeros(N, dtype=int); best = np.zeros(N, dtype=int)
    for k in range(len(T)):
        run = np.where(same[:, k], run + 1, 0)
        best = np.where(run > best, run, best)
    stuck = best * DT >= 0.5 - 1e-9
    R = meas - BASE - (meas - BASE) @ Q @ Q.T
    z = (R @ STEP_BANK.T) / sigma[:, None]
    slip_z = z[np.arange(N), np.abs(z).argmax(axis=1)]
    quad_score = (R @ QUAD / sigma) ** 2
    vib_score = np.max([np.sum((R @ qm / sigma[:, None]) ** 2, axis=1)
                        for qm in VIB_BANKS], axis=0)
    slip = ((np.abs(slip_z) > 4) & (slip_z ** 2 > quad_score + 10)
            & (slip_z ** 2 > vib_score + 10) & ~stuck)
    valid = ~(overload | stuck | slip)
    hrc = 100 - (meas @ PINV[0] - PINV[0] @ BASE) / 0.002
    return hrc, valid, kind


def stats(readings, ref, group_n=5):
    readings = np.asarray(readings, dtype=float)
    ng = len(readings) // group_n
    g = readings[:ng * group_n].reshape(ng, group_n)
    gmean, grange = g.mean(axis=1), g.max(axis=1) - g.min(axis=1)
    rlim = np.maximum(0.02 * (100 - gmean), 0.8)
    return {
        "n": int(len(readings)), "groups": int(ng), "group_n": group_n,
        "mean_hrc": round(float(readings.mean()), 4),
        "bias_hrc": round(float(readings.mean() - ref), 4),
        "std_hrc": round(float(readings.std(ddof=1)), 4),
        "rmse_hrc": round(float(np.sqrt(np.mean((readings - ref) ** 2))), 4),
        "range_mean_hrc": round(float(grange.mean()), 4),
        "range_median_hrc": round(float(np.median(grange)), 4),
        "range_p95_hrc": round(float(np.percentile(grange, 95)), 4),
        "range_max_hrc": round(float(grange.max()), 4),
        "range_limit_hrc": round(float(max(0.02 * (100 - readings.mean()), 0.8)), 4),
        "bias_limit_hrc": 1.5,
        "group_pass_rate": round(float(np.mean(
            (grange <= rlim) & (np.abs(gmean - ref) <= 1.5))), 4),
        "mean_se_hrc": round(float(readings.std(ddof=1) / np.sqrt(group_n)), 4),
    }, grange


def main():
    t0 = time.time()
    rows, pops = [], {}
    for ref in (25, 45, 62):
        rng = np.random.default_rng(20261227 + ref)
        hrc, valid, _ = run_population(ref, rng)
        s, grange = stats(hrc[valid], ref)
        s_all, _ = stats(hrc, ref)
        row = {"population": f"nominal_{ref}hrc_valid_only",
               "ref_hrc": ref, "valid_rate": round(float(valid.mean()), 4),
               **s}
        rows.append(row); pops[ref] = (hrc, valid, grange)
        print(row)
        print(f"  (all readings incl. false-invalid: std "
              f"{s_all['std_hrc']}, pass {s_all['group_pass_rate']})")

    rng = np.random.default_rng(20261227 + 999)
    hrc_c, valid_c, kind_c = run_population(45, rng, contaminated=True)
    s_all, _ = stats(hrc_c, 45)
    s_val, grange_c = stats(hrc_c[valid_c], 45)
    for name, s in (("contaminated_45hrc_all", s_all),
                    ("contaminated_45hrc_valid_only", s_val)):
        row = {"population": name, "ref_hrc": 45,
               "valid_rate": round(float(valid_c.mean()), 4), **s}
        rows.append(row); print(row)
    fault_rows = kind_c > 0
    print(f"contaminated: faults injected {fault_rows.mean():.3f}, "
          f"faults flagged {np.mean(~valid_c[fault_rows]):.4f}, "
          f"nominal false-invalid {np.mean(~valid_c[~fault_rows]):.4f}")

    # Trap 1: range vs group size, identical 45 HRC readings
    hrc45 = pops[45][0][pops[45][1]]
    range_by_n = {}
    for gn in (5, 20, 100):
        s_gn, _ = stats(hrc45, 45, group_n=gn)
        range_by_n[gn] = s_gn["range_mean_hrc"]
    print("mean group range by n:", range_by_n)

    # Trap 2: sampling spread of a 20-cycle std estimate (Day 1 size)
    rng_b = np.random.default_rng(7)
    boot = [hrc45[rng_b.integers(0, len(hrc45), 20)].std(ddof=1)
            for _ in range(2000)]
    boot = np.array(boot)
    print(f"20-cycle std estimate: median {np.median(boot):.3f}, "
          f"5-95% [{np.percentile(boot,5):.3f}, {np.percentile(boot,95):.3f}] "
          f"vs 10000-cycle std {hrc45.std(ddof=1):.3f}")
    elapsed = time.time() - t0

    fields = sorted({k for r in rows for k in r},
                    key=lambda k: (k != "population", k))
    with open(RESULTS / "repeatability_trials.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader(); w.writerows(rows)

    by = {r["population"]: r for r in rows}
    metrics = {
        "cycles_per_population": N,
        "populations": len(rows),
        "monte_carlo_elapsed_s": round(elapsed, 2),
        "nominal_25_bias_hrc": by["nominal_25hrc_valid_only"]["bias_hrc"],
        "nominal_45_bias_hrc": by["nominal_45hrc_valid_only"]["bias_hrc"],
        "nominal_62_bias_hrc": by["nominal_62hrc_valid_only"]["bias_hrc"],
        "nominal_45_std_hrc": by["nominal_45hrc_valid_only"]["std_hrc"],
        "nominal_45_range_mean_hrc": by["nominal_45hrc_valid_only"]["range_mean_hrc"],
        "nominal_45_range_p95_hrc": by["nominal_45hrc_valid_only"]["range_p95_hrc"],
        "nominal_45_range_limit_hrc": by["nominal_45hrc_valid_only"]["range_limit_hrc"],
        "nominal_45_group_pass_rate": by["nominal_45hrc_valid_only"]["group_pass_rate"],
        "nominal_25_group_pass_rate": by["nominal_25hrc_valid_only"]["group_pass_rate"],
        "nominal_62_group_pass_rate": by["nominal_62hrc_valid_only"]["group_pass_rate"],
        "contaminated_rmse_all_hrc": s_all["rmse_hrc"],
        "contaminated_rmse_valid_only_hrc": s_val["rmse_hrc"],
        "contaminated_pass_all": s_all["group_pass_rate"],
        "contaminated_pass_valid_only": s_val["group_pass_rate"],
        "contaminated_valid_rate": round(float(valid_c.mean()), 4),
        "range_mean_n5_hrc": range_by_n[5],
        "range_mean_n20_hrc": range_by_n[20],
        "range_mean_n100_hrc": range_by_n[100],
        "std20_estimate_p5_hrc": round(float(np.percentile(boot, 5)), 4),
        "std20_estimate_p95_hrc": round(float(np.percentile(boot, 95)), 4),
    }
    (RESULTS / "day5_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))

    # ---- proof figure ----
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    fig.suptitle("EQ-004 Day 5 — repeatability statistics, ISO 6508 style "
                 "(synthetic blocks)", fontsize=12)
    ax = axes[0, 0]
    for ref in (25, 45, 62):
        h, v, _ = pops[ref]
        ax.hist(h[v] - ref, bins=60, alpha=0.55, label=f"{ref} HRC block")
    ax.axvline(0, color="k", lw=1)
    ax.set_xlabel("reading error (HRC)"); ax.set_ylabel("cycles")
    ax.set_title(f"10,000 cycles/block, unknown drift each cycle")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = axes[0, 1]
    refs = [25, 45, 62]
    means = [by[f"nominal_{r}hrc_valid_only"]["range_mean_hrc"] for r in refs]
    p95s = [by[f"nominal_{r}hrc_valid_only"]["range_p95_hrc"] for r in refs]
    lims = [by[f"nominal_{r}hrc_valid_only"]["range_limit_hrc"] for r in refs]
    x = np.arange(3)
    ax.bar(x - 0.25, means, 0.25, label="mean 5-group range")
    ax.bar(x, p95s, 0.25, label="p95 5-group range")
    ax.bar(x + 0.25, lims, 0.25, label="ISO range limit")
    ax.set_xticks(x); ax.set_xticklabels([f"{r} HRC" for r in refs])
    ax.set_ylabel("HRC"); ax.set_title("Repeatability range vs ISO limit")
    ax.legend(fontsize=8); ax.grid(axis="y", alpha=0.3)

    ax = axes[1, 0]
    ax.hist(np.clip(hrc_c - 45, -6, 6), bins=80, alpha=0.6, density=True,
            label="all readings (faults trusted)")
    ax.hist(hrc_c[valid_c] - 45, bins=80, alpha=0.7, density=True,
            label="valid only (Day 4 flags applied)")
    ax.set_xlabel("reading error (HRC, clipped at +/-6)")
    ax.set_ylabel("density")
    ax.set_title("Contaminated population: flag rejection restores it")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = axes[1, 1]
    ns = [5, 20, 100]
    ax.plot(ns, [range_by_n[n] for n in ns], "o-", lw=1.5)
    for n in ns:
        ax.annotate(f"n={n}: {range_by_n[n]:.2f}",
                    (n, range_by_n[n]), textcoords="offset points",
                    xytext=(-18, 8) if n==100 else (0, 8), ha="center", fontsize=9)
    ax.set_xscale("log"); ax.set_xticks(ns)
    ax.set_xticklabels([str(n) for n in ns])
    ax.set_xlabel("group size n (same readings)")
    ax.set_ylabel("mean group range (HRC)")
    ax.set_title("Trap: range grows with n — compare only equal n")
    ax.grid(alpha=0.3)

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(RESULTS / "day5_repeatability_proof.png", dpi=150)
    print("wrote results/repeatability_trials.csv, day5_metrics.json, "
          "day5_repeatability_proof.png")


if __name__ == "__main__":
    main()
