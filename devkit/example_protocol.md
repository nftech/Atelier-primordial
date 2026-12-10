# Example protocol — MaCE: does a sharper share make more bodies?

Written before anything runs. Copy this file and fill in your own.

**Question (Q1).** In MaCE (2D, 64 × 64, ring radius 8, mu 0.26, sigma 0.07), after 200 steps, are there more
separate bodies with beta = 8 than with beta = 4?

**Arms.** beta4, beta8. Everything else identical.

**Starts.** 10, drawn from master seed 20261209. Each start runs in both arms (paired).

**Measure.** `bodies`: pieces holding at least twice the world's average matter, at step 200 (compare.py `bodies`).

**Test.** Exact two-sided sign-flip test on the 10 paired differences (beta8 − beta4). One confirmatory test,
so Holm changes nothing. Yes if p < 0.05 and the mean difference is above 0.

**Blind.** The worlds are run under codes; the measures are computed from the records alone and frozen before
the key is opened.

**What each answer means.** Yes: a sharper share fragments matter into more bodies in this setting. No: not shown
at this size and length.

**Limits.** One size, one length, one setting of mu and sigma; the teaching version of MaCE in compare.py, not the
authors' code.
