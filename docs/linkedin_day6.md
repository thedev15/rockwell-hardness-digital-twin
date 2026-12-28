# LinkedIn Day 6 episode (28 Dec 2026) — EQ-004

My twin passed every test I gave it — because I was grading it with its own answer key. Today I broke that circularity, and one hidden error ate the entire accuracy budget.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. For EEE 301/351, my lecturer Pipeloluwa Olayiwola assigned me EQ-004: a digital twin of a Rockwell hardness tester, the depth-based hardness cycle.

Until yesterday I had tested three hardness levels with a model that matched my estimator exactly, so bias near zero was partly built in. Today: the full HRC scale, 20 to 70, 110,000 cycles, with imperfections injected that the estimator does not know about — a worn cone geometry, sensor gain error, slow viscoelastic recovery after unloading, stiffer elastic recovery.

Evidence: nominal linearity slope 1.00001, scatter flat at about 0.11 HRC at every level. But a cone that indents just 1% too deep biases readings by −0.79 HRC at 20 HRC — over half the ISO ±1.5 HRC bias budget — shrinking to −0.30 at 70, because proportional depth errors grow where the indent is deeper. Worst of all, a 4-micrometre recovery tail my model doesn't contain biased every single level by −1.49 HRC: the whole budget, perfectly repeatable, so yesterday's repeatability statistics could never see it. Elastic recovery 30% stiffer than assumed? Harmless — my estimator fits that coefficient from the signal. A model absorbs what it parameterises and is blind to what it does not.

The defence is the one real labs use: two certified blocks bracketing the working range. Calibrating against 25 and 65 HRC blocks cut the cone-error machine's worst bias from 0.79 to 0.007 HRC. But calibration transfers the blocks' own error — with block certificates off by 0.3 HRC, up to 0.38 HRC of bias came back. And readings outside 20–70 HRC are now flagged instead of reported, because the scale itself does not apply there.

Why it matters beyond my grade: a small lab in Africa may not afford a new tester, but two reference blocks and this calibration discipline are within reach — accuracy as a workflow, not just a purchase, starting here in Nigeria. That is the pilot this twin now demonstrates in software.

Tomorrow: a milestone recording of the whole twin working end to end, then the final lab report.

Engineers who verify instruments: what is the error your repeatability checks cannot see — and how did you finally catch it?

Code, trials and reports are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 6 commit https://github.com/thedev15/rockwell-hardness-digital-twin/commit/3dbe065f316cdd3fa1acfb28ce368a3e63390c7b · 110,000-cycle data: results/validation_trials.csv · daily report: docs/reports/day-2026-12-28.md · proof: results/day6_validation_proof.png

Posted: https://www.linkedin.com/feed/update/urn:li:activity:7543392090743939073/ (proof attached, first comment with commit/data links; lecturer named, not tagged; LinkedIn collapsed blank lines, wording exact). Proof commit be4670e. Checks 28 Dec: Day 1 469 impressions/11 reactions, no new lecturer comment beyond "DM me on WhatsApp lets discuss"; Day 4 119/4, Day 5 122/7, own comments only. Engagement: liked + specific comments on 3 digital-twin posts (Manish Gurnani, Senal Dharmasiri, Kerolos Gerges).
