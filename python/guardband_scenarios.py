"""Day 8: guard-banded range decision (ILAC-G8 style) for EQ-004.

Limit found Day 6/7: the binary 20-70 HRC range flag is a coin flip for
a specimen exactly at 20 or 70 HRC (~50% flag rate), and simple
acceptance (guard band w=0, "shared risk" in ILAC-G8 terms) accepts a
truly out-of-range specimen near the edge far too often. Day 7 put a
number on why: combined standard uncertainty u = 0.2068 HRC, dominated
by the calibration-block certificate term (0.1732 HRC, systematic),
not cycle repeatability (0.1129 HRC, random).

Change: three-zone guarded decision. Acceptance limits are pulled
inside the tolerance limits by guard band w = 1.645*u (one-sided 95%
target specific risk, cf. ILAC-G8 / JCGM 106 guarded acceptance):
  CONFIRMED_IN       reading in [20+w, 70-w]
  CONFIRMED_OUT      reading < 20-w or > 70+w
  BORDERLINE_RETEST  within w of a limit -> run 4 more cycles, decide
                     on the mean of 5 with w5 from u_mean, where
                     u_mean^2 = u_sys^2 + sigma_rep^2/5. Averaging
                     shrinks only the random term; the certificate
                     floor stays. A still-borderline mean is reported
                     as borderline (check with a block / other scale),
                     never forced into a binary verdict.

Acceptance criteria (stated before results):
1. False accept at true 19.9 and 70.1 HRC: guarded <= 2.5%,
   simple acceptance >= 25% (the defect being fixed).
2. True 45 HRC: retest rate < 0.1%, confirmed-in > 99.9%.
3. True 20.0 HRC: simple flag rate 40-60% (coin flip reproduced);
   guarded confirmed-in <= 8% (honest producer-side cost).
4. Guard width shrink from averaging 1 -> 5 cycles < 15%
   (systematic floor dominates; quantified, not assumed).
5. All Octave test files pass (checked separately).

Simulation: per session, systematic offset ~ N(0, u_sys) drawn once
(machine/block state), cycle noise ~ N(0, sigma_rep) per cycle.
40,000 sessions x 23 true levels, vectorised. Synthetic benchmark.
"""
import csv
import json
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SIGMA_REP = 0.1129          # Day 5/7 repeatability, single cycle
U_SYS = float(np.sqrt(0.1732**2 + 0.0039**2 + 0.0017**2))  # Day 7 budget
K = 1.645                   # one-sided 95% guard multiplier
LO, HI = 20.0, 70.0
N_SESS = 40000
TRUE_LEVELS = [18, 19, 19.5, 19.8, 19.9, 20, 20.1, 20.2, 20.5, 21, 25,
               45, 65, 69, 69.5, 69.8, 69.9, 70, 70.1, 70.2, 70.5, 71, 72]


def u_mean(n):
    return float(np.sqrt(U_SYS**2 + SIGMA_REP**2 / n))


def zones(reading, w):
    """0=confirmed out, 1=borderline, 2=confirmed in."""
    z = np.ones_like(reading, dtype=int)
    z[(reading >= LO + w) & (reading <= HI - w)] = 2
    z[(reading < LO - w) | (reading > HI + w)] = 0
    return z


def main():
    t0 = time.time()
    rng = np.random.default_rng(20261230)
    w1, w5 = K * u_mean(1), K * u_mean(5)
    rows = []
    for true in TRUE_LEVELS:
        sys_off = rng.normal(0, U_SYS, N_SESS)
        cycles = true + sys_off[:, None] + rng.normal(
            0, SIGMA_REP, (N_SESS, 5))
        first = cycles[:, 0]
        simple_in = (first >= LO) & (first <= HI)
        z1 = zones(first, w1)
        final = z1.copy()
        retest = z1 == 1
        if retest.any():
            final[retest] = zones(cycles[retest].mean(axis=1), w5)
        rows.append({
            "true_hrc": true,
            "simple_in_pct": 100 * simple_in.mean(),
            "guarded_confirmed_in_pct": 100 * (final == 2).mean(),
            "guarded_borderline_pct": 100 * (final == 1).mean(),
            "guarded_confirmed_out_pct": 100 * (final == 0).mean(),
            "retest_rate_pct": 100 * retest.mean(),
        })
    elapsed = time.time() - t0
    by = {r["true_hrc"]: r for r in rows}

    with open("results/guardband_trials.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)

    metrics = {
        "day": 8, "date": "2026-12-30",
        "sigma_rep_hrc": SIGMA_REP, "u_sys_hrc": round(U_SYS, 4),
        "u_single_hrc": round(u_mean(1), 4), "u_mean5_hrc": round(u_mean(5), 4),
        "guard_w_single_hrc": round(w1, 4), "guard_w_mean5_hrc": round(w5, 4),
        "guard_shrink_1_to_5_pct": round(100 * (1 - w5 / w1), 1),
        "sessions_per_level": N_SESS, "levels": len(TRUE_LEVELS),
        "elapsed_s": round(elapsed, 2),
        "false_accept_19p9_simple_pct": round(by[19.9]["simple_in_pct"], 2),
        "false_accept_19p9_guarded_pct": round(
            by[19.9]["guarded_confirmed_in_pct"], 2),
        "false_accept_70p1_simple_pct": round(by[70.1]["simple_in_pct"], 2),
        "false_accept_70p1_guarded_pct": round(
            by[70.1]["guarded_confirmed_in_pct"], 2),
        "true20_simple_in_pct": round(by[20]["simple_in_pct"], 2),
        "true20_guarded_in_pct": round(by[20]["guarded_confirmed_in_pct"], 2),
        "true20_borderline_final_pct": round(
            by[20]["guarded_borderline_pct"], 2),
        "true20_retest_pct": round(by[20]["retest_rate_pct"], 2),
        "true45_retest_pct": round(by[45]["retest_rate_pct"], 4),
        "true45_confirmed_in_pct": round(
            by[45]["guarded_confirmed_in_pct"], 4),
        "true20p5_guarded_in_pct": round(
            by[20.5]["guarded_confirmed_in_pct"], 2),
        "true21_guarded_in_pct": round(by[21]["guarded_confirmed_in_pct"], 2),
    }
    with open("results/day8_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    # Proof plot: edge behaviour + guard-width floor.
    edge = [r for r in rows if r["true_hrc"] <= 21]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    x = [r["true_hrc"] for r in edge]
    ax[0].plot(x, [r["simple_in_pct"] for r in edge], "o-",
               label="simple acceptance (Day 6 flag)")
    ax[0].plot(x, [r["guarded_confirmed_in_pct"] for r in edge], "s-",
               label="guarded, sequential mean-of-5 (Day 8)")
    ax[0].plot(x, [r["guarded_borderline_pct"] for r in edge], "^--",
               label="still borderline after retest")
    ax[0].axvline(20, color="grey", lw=1)
    ax[0].set_xlabel("true hardness (HRC, synthetic)")
    ax[0].set_ylabel("% of sessions")
    ax[0].set_title("Soft-edge decision: coin flip -> guarded zones")
    ax[0].legend(fontsize=8); ax[0].grid(alpha=0.3)
    ns = np.arange(1, 21)
    ax[1].plot(ns, [K * u_mean(int(n)) for n in ns], "o-",
               label="guard width w = 1.645*u_mean")
    ax[1].axhline(K * U_SYS, color="r", ls="--",
                  label=f"certificate floor 1.645*u_sys = {K*U_SYS:.3f}")
    ax[1].set_xlabel("cycles averaged")
    ax[1].set_ylabel("guard width w (HRC)")
    ax[1].set_title("Averaging cannot beat the reference block")
    ax[1].legend(fontsize=8); ax[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig("results/day8_guardband_proof.png", dpi=150)

    print(json.dumps(metrics, indent=2))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
