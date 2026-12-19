# Noise and speed · Bruit et vitesse (dev kit 1.2.2, kit 1.25.7)

*English first, français ensuite.*

Does a shaken glider travel faster? Noise is not part of the engine: no simulation uses it. It is a test, added once
to a body. Seb saw bodies travel a bit faster with random noise in all channels, and an exploratory run on Helus
violacula's body (19 December 2026, 2 runs a level) went about half again as far with 20 to 40 % noise as with 2 %.

This kit asks it cleanly. The same glider, in the same position, grows alone (300 steps by default) in the lab's
reference setting, then runs on: once untouched (the reference), then several times with noise added at that step,
each draw from its own seed. The noise is Study 9's: each cell's matter times (1 + noise × a normal draw), never below
0, each channel's matter brought back to what it was. An empty cell stays empty, so the outline does not change.
« In » puts the noise in all the channels or in one only, to see which carries the effect.

It shows each run's settled speed (cells per 100 steps, over the second half of the run) beside the reference's, and
how many draws were faster. Saved in `bruit/` of your data folder: `resultats.csv`, `reglages.json`, the moments.

How to read it: with 6 draws, « 6 of 6 faster » is a hint; with 20, it starts to mean something. Try 0 % first: every
draw must then equal the reference exactly (the engine has no chance in it). Exploratory; nothing here is declared alive.

**FR.** Un planeur secoué va-t-il plus vite ? Le bruit n'est pas dans le moteur : c'est un test, ajouté une fois à un
corps. Le même planeur, à la même place, grandit seul puis continue : une fois tel quel (la référence), puis plusieurs
fois avec du bruit (celui de l'étude 9 : chaque case fois (1 + bruit × un tirage normal), jamais sous 0, la matière de
chaque canal remise à sa valeur ; une case vide reste vide). « Dans » met le bruit dans tous les canaux ou un seul.
Montrés : la vitesse établie de chaque course à côté de celle de la référence, et combien de tirages vont plus vite.
Essayez d'abord 0 % : chaque tirage doit alors égaler exactement la référence. Exploratoire.
