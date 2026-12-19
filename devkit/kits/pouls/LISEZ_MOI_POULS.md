# Heartbeat · Pouls (dev kit 1.2.4, kit 1.25.9)

*English first, français ensuite.*

It plugs into: **a glider**.

A travelling body goes on changing shape. Is it a regular beat? Every 2 steps the change of shape is measured on the body's spectrum; on the second half of the run the curve is compared with itself shifted in time. The first shift at which it looks like itself again is the period; how much it does (0 to 1) is the strength. Regular: 0.5 or more.

First run (Y015, 400 steps): a period of 22 steps, strength 0.48: a beat, just under the line called regular.

Saved in `pouls/` of your data folder. It is built on the kit bench (`primordial/app/banc_kit.py`). The thresholds are proposals, written at the top of `pouls.py`; a first run is a lead, not a result. Nothing here is declared alive.

**FR.** Un corps qui voyage continue de changer de forme. Est-ce un battement régulier ? La période est le premier décalage où la courbe se ressemble de nouveau ; la force dit à quel point. Premier essai (Y015) : période de 22 pas, force 0,48. Les seuils sont des propositions ; un premier essai est une piste, pas un résultat.
