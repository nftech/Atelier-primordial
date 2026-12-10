# First calibration run: the app's writer, 9 December 2026

The writer of the app (Claude, through the page, with the brief of writer kit 1.0) was given two cases it had not
seen in its prompt, one answer each. The answers are kept here exactly as they came back.

| Case | What it tests | Answer | Score (calibrate.py) |
|---|---|---|---|
| 03 | a setting is missing | asked 9 questions, wrote no module | 1/1 |
| 05 | no cut-off in the math | a module with no cut-off; same world as the kit's model to 2e-14 after 100 steps | 6/7, then 7/7 |

What the run changed in the kit: in case 05 the writer listed the kit's shared values (the ring, mu, sigma) on its
card. The settings check (B6) looked for them on the class only, and failed. The cause was a gap in the brief, not
an error of the writer. One sentence was added to the brief, and B6 now finds the kit's shared values. This is the
loop of 3_CALIBRATE_THE_WRITER.md, section 3.

One answer per case tells little: a writer does not answer the same way twice. Cases 01, 02 and 04 were not run
(case 02 is the app's own example, so it is not a fair test).
