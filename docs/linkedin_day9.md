# LinkedIn Day 9 episode (31 Dec 2026) — EQ-004

My own test failed today — and the failure was the discovery.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. In EEE 301/351, my lecturer Pipeloluwa Olayiwola assigned me EQ-004: a digital twin of a Rockwell hardness tester. Day 9: I finally modelled the machine itself — frame compliance and temperature — the two physics terms I had been postponing since Week 1.

My hypothesis sounded airtight. The frame deflects under load, but the datum is set at preload and the readout happens at preload, so the deflection should cancel. I wrote the test to prove it. The test failed: +0.79 HRC of bias at a frame compliance of 0.1 µm/kgf. The leak was the first two seconds — the preload ramp, where load rises while my estimator's elastic shape is still zero. Least squares quietly spread that segment into the hardness residual.

Then it got more interesting. Frame hysteresis — deflection that doesn't recover on unload — turns out to be mathematically unidentifiable in a single cycle: its shape is exactly residual minus elastic. No algorithm can separate it; only calibration against a reference block can. And at 10% hysteresis my old estimator showed near-zero bias, +0.05, because two errors were cancelling. A dangerous near-zero is worse than an honest error.

Temperature was the real threat. A steady warming ramp is absorbed by drift correction. But an exponential thermal transient — the frame warming toward ambient, half a kelvin over the cycle — leaked +0.48 HRC, and +0.97 at one kelvin. That bias changes every cycle, so calibration cannot absorb it. For labs across Africa working without climate control, starting here in Nigeria, that is not a footnote. It is the measurement.

The fix: an extended estimator with two extra basis shapes — one that absorbs compliance exactly, one for the thermal transient. Over 4,000 simulated cycles per scenario, compliance and thermal bias fell to ~0.00, combined RMSE from 0.72 to 0.24 HRC. The honest cost: noise sigma rose from 0.114 to 0.160 HRC. Better physics is not free; you pay in variance, and you should only pay when the effect is real.

Honest limits: the compliance and thermal magnitudes are labelled assumptions, not yet measured on a real tester, and the benchmark is synthetic. Next: fold this into the final lab report and uncertainty budget.

Metrology engineers: when your readings drift between morning and afternoon, do you log frame temperature — or just recalibrate and hope?

Code and data are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 9 commit + data links (filled after push).

Posted: https://www.linkedin.com/feed/update/urn:li:activity:7544477334376976384/ (proof image attached, first comment with commit 4e46ed0/data links; lecturer named, not tagged). Checks 31 Dec before posting: Day 8 77 impressions/1 reaction/own comment only; Day 7 137/7/own comments only; Day 6 512/9 — lecturer comment "where did you get the data to test with" already replied to previously, no new reply. No new unanswered genuine comments. Engagement: liked + specific comments on 3 posts (Fayiz Umar warehouse digital twin; Muhammad Abubakar control valve misconceptions; amir mohammad zamanpour valve sizing IEC 60534).
