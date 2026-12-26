#!/usr/bin/env python3
"""Day 4: fault scenarios + fault flags. Python mirror of
src/detect_faults.m (identical thresholds), vectorised Monte Carlo:
2,000 trials per scenario, all detectors applied to the same signals
as matrix operations (no serial per-trial loop).

Detectors: OVERLOAD (load > nominal +1% force tolerance), STUCK
(depth repeats identically >= 0.5 s), SLIP (step matched filter on
the Day 3 joint-fit residual, z > 4 and chi-square margin 10 over
quadratic-thermal and vibration alternatives), DISTURBANCE warning
(residual RMS > 1.8 sigma etc.; cycle stays valid). Noise sigma is
estimated per trial from the preload hold (robust MAD of diffs).

Outputs: results/fault_trials.csv, results/day4_metrics.json,
results/day4_fault_proof.png. Specimen 45 HRC synthetic benchmark.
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
RESID_REF = (100 - 45) * 0.002
A = np.column_stack([CR, CE, CC, T, np.ones_like(T)])
Q, _ = np.linalg.qr(A)
PINV = np.linalg.pinv(A)

# Slip matched-filter bank: step basis at candidate times, projected
# out of the joint-fit model space, normalised.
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


def scenario(name, rng):
    """Return (meas N x len(T), max_load_kgf)."""
    resid = RESID_REF
    extra = np.zeros((N, len(T)))
    max_load = 150.0
    if name == "slip_0.5um_10s":
        extra = 0.0005 * (T >= 10)
    elif name == "slip_1um_10s":
        extra = 0.001 * (T >= 10)
    elif name == "slip_2um_10s":
        extra = 0.002 * (T >= 10)
    elif name == "slip_1um_14s":
        extra = 0.001 * (T >= 14)
    elif name == "overload_165kgf":
        resid = RESID_REF * np.sqrt(165 / 150)  # synthetic cone scaling
        max_load = 165.0
    elif name == "vibration_1um":
        ph = rng.uniform(0, 2 * np.pi, (N, 1))
        extra = 0.001 * np.sin(2 * np.pi * 2 * T + ph)
    elif name == "thermal_quad":
        extra = 5e-6 * T ** 2
    true = BASE + resid * CR + 0.040 * CE + 0.002 * CC
    meas = (true + 2e-5 * T + extra
            + NOISE * rng.standard_normal((N, len(T))))
    if name == "stuck_6s":
        k0 = int(np.searchsorted(T, 6.0))
        meas[:, k0:] = meas[:, k0:k0 + 1]  # frozen ADC value, exact
    return meas, max_load


SCENARIOS = ["nominal", "slip_0.5um_10s", "slip_1um_10s", "slip_2um_10s",
             "slip_1um_14s", "stuck_6s", "overload_165kgf",
             "vibration_1um", "thermal_quad"]
EXPECTED = {"nominal": None, "slip_0.5um_10s": "slip",
            "slip_1um_10s": "slip", "slip_2um_10s": "slip",
            "slip_1um_14s": "slip", "stuck_6s": "stuck",
            "overload_165kgf": "overload", "vibration_1um": None,
            "thermal_quad": None}


def detect(meas, max_load):
    """Vectorised mirror of detect_faults.m. Returns flag dict."""
    m = (T >= 2) & (T < 4)
    d = np.diff(meas[:, m], axis=1)
    mad = np.median(np.abs(d - np.median(d, axis=1, keepdims=True)), axis=1)
    sigma = np.maximum(1.4826 * mad / np.sqrt(2), 5e-5)

    overload = np.full(N, max_load > 150 * 1.01)

    # Longest run of identical values (loop over time, vector over trials)
    same = np.zeros_like(meas, dtype=bool)
    same[:, 1:] = np.diff(meas, axis=1) == 0
    run = np.zeros(N, dtype=int)
    best = np.zeros(N, dtype=int)
    best_end = np.zeros(N, dtype=int)
    for k in range(len(T)):
        run = np.where(same[:, k], run + 1, 0)
        upd = run > best
        best = np.where(upd, run, best)
        best_end = np.where(upd, k, best_end)
    stuck = best * DT >= 0.5 - 1e-9
    stuck_start = T[np.maximum(best_end - best, 0)]

    R = meas - BASE - (meas - BASE) @ Q @ Q.T
    resid_rms = np.sqrt(np.mean(R ** 2, axis=1))

    z = (R @ STEP_BANK.T) / sigma[:, None]
    iz = np.abs(z).argmax(axis=1)
    slip_z = z[np.arange(N), iz]
    slip_time = CAND[iz]
    # LS step size: (r.sp)/||sp||^2, sp = bank * norm
    slip_size = (slip_z * sigma) / STEP_NORM[iz]

    quad_score = (R @ QUAD / sigma) ** 2
    vib_score = np.max([np.sum((R @ qm / sigma[:, None]) ** 2, axis=1)
                        for qm in VIB_BANKS], axis=0)
    step_score = slip_z ** 2
    slip = ((np.abs(slip_z) > 4) & (step_score > quad_score + 10)
            & (step_score > vib_score + 10) & ~stuck)
    disturbance = ((resid_rms > 1.8 * sigma) | (vib_score > 100)
                   | (quad_score > 25))
    valid = ~(overload | stuck | slip)
    hrc = 100 - (meas @ PINV[0] - PINV[0] @ BASE) / 0.002
    return dict(overload=overload, stuck=stuck, slip=slip,
                disturbance=disturbance, valid=valid, hrc=hrc,
                slip_time=slip_time, slip_size=slip_size, slip_z=slip_z,
                stuck_start=stuck_start, sigma=sigma, R=R, z_scan=z)


def main():
    t0 = time.time()
    rows, summary, examples = [], {}, {}
    for si, name in enumerate(SCENARIOS):
        rng = np.random.default_rng(9100 + si)
        meas, max_load = scenario(name, rng)
        f = detect(meas, max_load)
        err = f["hrc"] - 45
        exp = EXPECTED[name]
        det = float(np.mean(f[exp])) if exp else float(np.mean(f["valid"]))
        row = {
            "scenario": name, "trials": N,
            "expected_flag": exp or "none(valid)",
            "correct_flag_rate": round(det, 4),
            "invalid_rate": round(float(np.mean(~f["valid"])), 4),
            "disturbance_warn_rate": round(float(np.mean(f["disturbance"])), 4),
            "hrc_err_mean_unflagged": round(float(np.mean(err)), 3),
            "hrc_err_rmse_unflagged": round(float(np.sqrt(np.mean(err ** 2))), 3),
        }
        if exp == "slip":
            true_size = {"slip_0.5um_10s": 0.5, "slip_1um_10s": 1.0,
                         "slip_2um_10s": 2.0, "slip_1um_14s": 1.0}[name]
            true_time = 14.0 if name.endswith("14s") else 10.0
            sel = f["slip"]
            row["slip_size_err_um_rmse"] = round(float(np.sqrt(np.mean(
                (1000 * f["slip_size"][sel] - true_size) ** 2))), 3) if sel.any() else ""
            row["slip_time_err_s_rmse"] = round(float(np.sqrt(np.mean(
                (f["slip_time"][sel] - true_time) ** 2))), 3) if sel.any() else ""
        rows.append(row)
        summary[name] = row
        examples[name] = (meas[0], f)
        print(row)
    elapsed = time.time() - t0

    fields = sorted({k for r in rows for k in r},
                    key=lambda k: (k != "scenario", k))
    with open(RESULTS / "fault_trials.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    metrics = {
        "trials_per_scenario": N,
        "scenarios": len(SCENARIOS),
        "monte_carlo_elapsed_s": round(elapsed, 2),
        "nominal_false_invalid_rate": summary["nominal"]["invalid_rate"],
        "slip_0.5um_detection_rate": summary["slip_0.5um_10s"]["correct_flag_rate"],
        "slip_1um_detection_rate": summary["slip_1um_10s"]["correct_flag_rate"],
        "slip_2um_detection_rate": summary["slip_2um_10s"]["correct_flag_rate"],
        "slip_1um_14s_detection_rate": summary["slip_1um_14s"]["correct_flag_rate"],
        "stuck_detection_rate": summary["stuck_6s"]["correct_flag_rate"],
        "overload_detection_rate": summary["overload_165kgf"]["correct_flag_rate"],
        "vibration_false_invalid_rate": summary["vibration_1um"]["invalid_rate"],
        "thermal_false_invalid_rate": summary["thermal_quad"]["invalid_rate"],
        "stuck_hrc_err_mean_unflagged": summary["stuck_6s"]["hrc_err_mean_unflagged"],
        "overload_hrc_err_mean_unflagged": summary["overload_165kgf"]["hrc_err_mean_unflagged"],
        "slip_1um_hrc_err_mean_unflagged": summary["slip_1um_10s"]["hrc_err_mean_unflagged"],
    }
    (RESULTS / "day4_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))

    # ---- proof figure ----
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    fig.suptitle("EQ-004 Day 4 — fault scenarios + fault flags "
                 "(45 HRC synthetic benchmark)", fontsize=12)
    ax = axes[0, 0]
    for name, style in [("nominal", "-"), ("stuck_6s", "-"),
                        ("slip_2um_10s", "-"), ("overload_165kgf", "--")]:
        ax.plot(T, 1000 * examples[name][0], style, lw=1.2, label=name)
    ax.set_xlabel("time (s)"); ax.set_ylabel("measured depth (um)")
    ax.set_title("Depth channel: nominal vs injected faults")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = axes[0, 1]
    for name in ["nominal", "slip_1um_10s", "thermal_quad", "vibration_1um"]:
        z0 = np.abs(examples[name][1]["z_scan"][0])
        ax.plot(CAND, z0, lw=1.2, label=name)
    ax.axhline(4, color="r", ls="--", lw=1, label="flag threshold z=4")
    ax.set_xlabel("candidate slip time (s)"); ax.set_ylabel("|matched-filter z|")
    ax.set_title("Slip residual pattern (one trial each)")
    ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = axes[1, 0]
    labels = [r["scenario"].replace("_", "\n") for r in rows]
    rates = [100 * r["correct_flag_rate"] for r in rows]
    colors = ["tab:green" if EXPECTED[r["scenario"]] is None
              else "tab:blue" for r in rows]
    ax.bar(range(len(rows)), rates, color=colors)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("% correct (flagged fault / stayed valid)")
    ax.set_ylim(0, 105)
    ax.set_title(f"Detection over {N} trials/scenario "
                 f"({elapsed:.1f} s vectorised)")
    ax.grid(axis="y", alpha=0.3)

    ax = axes[1, 1]
    names = ["stuck_6s", "overload_165kgf", "slip_2um_10s",
             "slip_1um_10s", "nominal"]
    errs = [summary[n]["hrc_err_mean_unflagged"] for n in names]
    ax.barh(names, errs, color="tab:red")
    ax.set_xlabel("mean HRC error if the faulty reading were trusted")
    ax.set_title("Why flags matter: error hidden in unflagged readout")
    ax.grid(axis="x", alpha=0.3)
    for i, v in enumerate(errs):
        ax.text(v, i, f" {v:+.2f} HRC", va="center", fontsize=9)

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(RESULTS / "day4_fault_proof.png", dpi=150)
    print("wrote results/fault_trials.csv, day4_metrics.json, "
          "day4_fault_proof.png")


if __name__ == "__main__":
    main()
