#!/usr/bin/env python3
"""Auto-generate the daily report file from the latest telemetry.

Reads results/telemetry_core.csv, computes the metrics table, and writes
docs/reports/day-YYYY-MM-DD.md (Layer 1 daily record feeding the Layer 2
weekly lab notebook). Run after each stage build, before commit/push and
the LinkedIn post, so the report numbers always come from real run data.
"""
import csv
import datetime
import pathlib
import statistics

ROOT = pathlib.Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(ROOT / "results" / "telemetry_core.csv")))
t = [float(r["t_s"]) for r in rows]
load = [float(r["load_kgf"]) for r in rows]
corr = [float(r["depth_corr_mm"]) for r in rows]
datum = statistics.mean(c for ti, c in zip(t, corr) if 3 <= ti < 4)
residual = statistics.mean(c for ti, c in zip(t, corr) if ti >= 16) - datum
hrc = 100 - residual / 0.002
today = datetime.date.today().isoformat()

report = f"""# Daily report — {today} (EQ-004 Rockwell digital twin)

## Metrics (auto-filled from results/telemetry_core.csv)

| Quantity | Value |
|---|---|
| Telemetry rows | {len(rows)} |
| Cycle duration | {max(t):.1f} s |
| Preload / major load | {load[-1]:.0f} kgf / {max(load):.0f} kgf |
| Residual depth (drift-corrected) | {residual:.4f} mm |
| Hardness readout | {hrc:.2f} HRC |
| Reference specimen | 45 HRC (synthetic benchmark) |
| Readout error | {hrc - 45:+.2f} HRC |

## What changed today
<!-- filled by the daily automation: stage built, delta since last report -->

## Evidence
- Proof image: results/day1_proof_dashboard.png (or latest stage proof)
- Telemetry: results/telemetry_core.csv
- Commit: <!-- filled after push -->

## Honest limitation / failure found
<!-- filled by the daily automation -->

## Next step
<!-- filled by the daily automation -->
"""
out = ROOT / "docs" / "reports" / f"day-{today}.md"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(report)
print(f"Wrote {out}")
print(report)
