# Steer the birth · Coup de pouce (dev kit 1.2.4, kit 1.25.9)

*English first, français ensuite.*

It plugs into: **a glider**.

The round ball of a glider's matter does not take off: it has no side to lean to. Here it is leaned a little: its matter is multiplied by 1 + ε × (how far along a direction, from -1 to +1), each channel's total kept. How small a nudge makes it take off, and does it go the way of the nudge?

First run (Y015, 250 steps): ε = 0.000001 did not take off in that time; ε = 0.01 did, at 3.1 cells per 100 steps, exactly away from the heavier side (180°), the same for +x and -x. In that run the side of the nudge set the direction.

Saved in `coup_de_pouce/` of your data folder. It is built on the kit bench (`primordial/app/banc_kit.py`). The thresholds are proposals, written at the top of `coup_de_pouce.py`; a first run is a lead, not a result. Nothing here is declared alive.

**FR.** La boule ronde d'un planeur ne part pas. On la penche un peu (ε). Premier essai (Y015) : ε = 0,000001 ne suffit pas en 250 pas ; ε = 0,01 suffit, et le corps part exactement à l'opposé du côté le plus lourd (180°), pareil pour +x et −x. Les seuils sont des propositions ; un premier essai est une piste, pas un résultat.
