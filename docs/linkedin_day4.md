# LinkedIn Day 4 episode (26 Dec 2026) — EQ-004

Yesterday my twin learned to estimate its own drift. Today I caught it doing something worse: always giving an answer, even when the test itself was broken.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. For EEE 301/351, my lecturer Pipeloluwa Olayiwola assigned me EQ-004: a digital twin of a Rockwell hardness tester, the depth-based hardness cycle.

Day 4 was fault day. I injected three failures into the twin: a depth sensor that freezes mid-cycle, a major load 10% too high, and a sudden 1 µm sensor slip — the blind spot from yesterday, which quietly biased the reading by 0.47 HRC while looking almost normal.

Then I built the gatekeeper. Every cycle is now screened before its number is trusted: overload checked against the ±1% force tolerance used in machine verification, a stuck sensor caught by its frozen signal, and the slip hunted by its residual pattern — the shape of the error, not its size — while making sure vibration and thermal drift are not falsely accused.

Evidence, 2,000 trials per scenario: the 1 µm slip is now caught 100% of the time, stuck sensor 100%, overload 100%. Without flags, those readings would have been wrong by −0.47, +49.8 and −2.7 HRC — and trusted. Honest limits: a smaller 0.5 µm slip is caught 74% of the time, a late slip during recovery 71%, and about 1 good cycle in 87 is falsely rejected. That trade-off is stated, not hidden.

Why it matters beyond my grade: labs across Africa run instruments between calibrations. Knowing which readings to throw away before they reach a customer is capability we can build now, starting here in Nigeria. A small pilot is simple: flagged cycles re-tested on a reference block should fail, unflagged ones should pass.

The specimen is a clearly labelled synthetic benchmark — no real reference-block claim. Tomorrow: repeatability statistics, and how rejecting flagged cycles changes the distribution we report.

Engineers who run instruments: would you rather your machine occasionally reject a good test, or occasionally pass a bad one quietly?

Code, trials and reports are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 4 commit https://github.com/thedev15/rockwell-hardness-digital-twin/commit/44fb6ea6f762945cee3c3798025da11ff0629194 · 18,000-trial data: results/fault_trials.csv · daily report: docs/reports/day-2026-12-26.md · proof: results/day4_fault_proof.png

Posted: https://www.linkedin.com/feed/update/urn:li:activity:7542667774708404224/
