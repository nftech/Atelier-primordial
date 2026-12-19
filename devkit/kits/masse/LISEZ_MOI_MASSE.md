# Mass limits · Limites de masse (dev kit 1.2.4, kit 1.25.9)

*English first, français ensuite.*

It plugs into: **a glider**.

The glider's starting ball is given × 0.5, × 1, × 2 … of its matter, every cell alike, and run alone. For each: does it travel, how fast, how many bodies at the end. It says the range over which it travels.

First run (Y015, 300 steps): × 0.5 travels at 2.0 cells per 100 steps, × 1 at 6.4, × 2 does not travel (one body, not split).

Saved in `masse/` of your data folder. It is built on the kit bench (`primordial/app/banc_kit.py`). The thresholds are proposals, written at the top of `masse.py`; a first run is a lead, not a result. Nothing here is declared alive.

**FR.** La boule de départ reçoit plus ou moins de matière. Premier essai (Y015) : × 0,5 voyage à 2,0, × 1 à 6,4, × 2 ne voyage pas (un seul corps, pas de division). Les seuils sont des propositions ; un premier essai est une piste, pas un résultat.
