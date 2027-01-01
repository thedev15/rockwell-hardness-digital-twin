# LinkedIn Day 10 episode (1 Jan 2027) — EQ-004

Better physics is not free. Today I stopped paying for it on every cycle.

I'm Precious, a 300-level Computer Engineering student at Obafemi Awolowo University. In EEE 301/351, my lecturer Pipeloluwa Olayiwola assigned me EQ-004: a digital twin of a Rockwell hardness tester. Day 10, and a new year — so I went back to Day 9's uncomfortable trade-off.

Yesterday's extended estimator removes frame-compliance and temperature bias. But it charges for that insurance on every single cycle: noise sigma up 41%, from 0.114 to 0.160 HRC, even when the machine is perfectly behaved. The old estimator is precise but leaks +0.48 HRC when the frame warms by half a kelvin during the test. Fixed choice meant guessing the machine's state before measuring it. That is not engineering; that is gambling with better vocabulary.

So the twin now decides per cycle, from the signal itself. Two nested models — simple and extended — and the extra physics must earn its parameters through an F-test before it is allowed to touch the reading. I tested three selection rules honestly over 4,000 simulated cycles per scenario, with acceptance criteria written before the results. BIC, my first choice, failed: too conservative at this sample size. AIC failed the other way: it cried wolf on 14.6% of clean cycles. The F-test at 1% passed everything.

The numbers: on clean cycles, RMSE 0.118 HRC instead of 0.162 — precision kept, false alarms under 1%. With a 0.5 K thermal transient, bias fell from +0.48 to +0.015 HRC. On a mixed population — half clean, half disturbed, the real operator situation — the adaptive twin beat both fixed estimators: RMSE 0.169 against 0.398 and 0.175. The operator panel now shows which model was chosen and the evidence for it. A lab in Nigeria, or anywhere in Africa, that cannot climate-control the room or recalibrate before every batch does not need a more expensive machine first. It needs the machine to know when it is the problem.

Honest limits: small temperature transients sit in a transition zone where no selection rule beats simply knowing the machine's state, the benchmark is still synthetic, and frame hysteresis remains invisible to a single cycle. Next: real reference-block data if I can get a departmental tester session, and a live recording of the operator panel.

Metrology and instrumentation engineers: does your equipment tell you which model it used for a reading — or do you just get a number?

Code and data are open: https://github.com/thedev15/rockwell-hardness-digital-twin

#DigitalTwin #MaterialsScience #Instrumentation #Semiconductor #EEE301 #ElectricalAndElectronicEngineering

First comment: Day 10 commit + data links (filled after push).

Posted: https://www.linkedin.com/posts/precious-ayomide-46b9b5436_digitaltwin-materialsscience-instrumentation-share-7544840064787202048-J4Hv/ (proof image attached, first comment with commit 447f997/data links; lecturer named, not tagged). Checks 1 Jan before posting: Day 9 102 impressions/3 reactions, Day 8 85/1, Day 7 139/7 — own comments only, no new genuine comments, no new lecturer comment. Engagement: liked + specific comments on 3 posts (Precious Owolabi, Samuel Angre, Ebuka Charles).
