# LinkedIn Day 8 episode (30 Dec 2026) — EQ-004

My digital twin was flipping a coin at the edge of the scale — and calling it a measurement.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. In EEE 301/351, my lecturer Pipeloluwa Olayiwola assigned me EQ-004: a digital twin of a Rockwell hardness tester. Day 8, and today I fixed the most dishonest line in my own code.

The HRC scale is valid from 20 to 70. My Day 6 range flag was binary: inside or outside. But a specimen truly at 20.0 HRC flagged "in range" 50.1% of the time in simulation — a coin flip dressed as a verdict. Worse, a specimen truly at 19.9, outside the scale, was accepted 32.0% of the time. In metrology this is called simple acceptance, or shared risk. A QC lab shipping against a hardness spec pays for that risk twice: soft batches accepted become failures, good batches rejected become scrap.

So today the twin learned guarded acceptance, the ILAC-G8 way: pull the acceptance limits inside the tolerance limits by a guard band, w = 1.645 × u, where u = 0.21 HRC is yesterday's combined uncertainty. Three zones now, not two: CONFIRMED_IN, CONFIRMED_OUT, and BORDERLINE_RETEST — because "I don't know yet, run four more cycles" is a more honest answer than a forced yes or no.

Over 920,000 simulated sessions: false acceptance at true 19.9 HRC fell from 32.0% to 2.3%. At true 20.0, the twin now says "borderline" 86% of the time instead of flipping a coin. At 45 HRC nothing changes — zero retests, 100% confirmed. And the humbling part: averaging five cycles shrinks the guard band only from 0.340 to 0.297 HRC, because the dominant uncertainty is the reference blocks' certificate, and averaging cannot beat your reference.

That is the product lesson too: labs across Africa, starting in Nigeria, don't only need instruments — they need defensible decisions at the edge of a spec, documented before anyone measures. The decision rule is software. It can travel before the machine does.

Honest limits: the benchmark is synthetic, guarding costs the producer (a true 20.5 specimen confirms in only 89% of sessions), and a borderline result still needs a block check or a different scale — not a verdict from me.

Engineers who state conformity for a living: do you guard-band, or is shared risk still the norm in your lab?

Code and data are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 8 commit + data links (filled after push).

Posted: https://www.linkedin.com/feed/update/urn:li:share:7544114496202522624/ (proof image attached, first comment with commit 38d79fb/data links; lecturer named, not tagged). Checks 30 Dec before posting: Day 7 128 impressions/7 reactions/2 own comments; Day 6 443/9/3 — lecturer comment "Is your data real or synthetic?" already replied to publicly (synthetic, generated in Octave), no new reply; Day 1 479/11/3 — lecturer comment already replied to previously. No new unanswered genuine comments. Engagement: liked + specific comments on 3 posts (Radoslav Stefanik SCADA digital twin; Corey Phung niobium phosphide interconnects; Ahmed Mokhtar XRF spectral overlaps).
