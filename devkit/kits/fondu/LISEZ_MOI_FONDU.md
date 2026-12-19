# Blend to a ball · Fondu vers la boule (dev kit 1.2.3, kit 1.25.7)

*English first, français ensuite.*

A reader asked (19 December 2026): a travelling body holds under noise, while a ball of the same matter does not find
that form; how much does it take to tip the traveller into a still ball, and does it tip suddenly or gradually?

Noise could not answer. It multiplies the matter cell by cell, an empty cell stays empty, so the outline never
changes: Helus's body travelled at every level tried, up to 320 %. This tool changes the **shape** instead.

- **The body**: a glider grown alone in the lab's reference setting.
- **The ball**: round and even, with the same matter in each channel, the same centre and the same spread.
- **The blend**: (1 − λ) × body + λ × ball, cell by cell. λ = 0 is the body, λ = 1 the ball; the matter of every
  channel is the same at every λ.

Each blend runs on alone and its settled speed is measured. After the sweep from 0 to 1, the gap between the last λ
that travels (at least half the body's speed) and the first that does not is cut in two a few times. The tool then
says where it stops travelling, and whether the fall is sudden or gradual.

**First run, 19 December 2026** (Y015, 400 steps a blend, exploratory): the body travelled at every blend, still at
73 % of its speed with 97.5 % of ball in it, and only the pure ball stayed still. That is not a threshold: the pure
ball is exactly symmetric and the engine has no chance in it, so it has no side to lean to. The least trace of the
body brought the travel back. In this run the travelling form pulls in almost everything near it; one glider, one
setting, one length of run.

Saved in `fondu/` of your data folder: `reglages.json`, `resultats.csv`, the moments of each blend.
The thresholds are proposals; nothing here is declared alive.

**FR.** Un lecteur a demandé combien il faut pour faire basculer un corps voyageur en boule immobile, et si cela
bascule d'un coup. Le bruit ne pouvait pas répondre (il ne change pas le contour). Cet outil change la **forme** :
le corps est mélangé, case par case, à une boule ronde de la même matière (λ = 0 : le corps ; λ = 1 : la boule).
Chaque mélange continue seul, sa vitesse est mesurée, puis l'outil resserre autour de la bascule. **Premier essai**
(Y015, 400 pas, exploratoire) : le corps voyage à tous les mélanges, encore à 73 % de sa vitesse avec 97,5 % de
boule ; seule la boule pure reste immobile. Ce n'est pas un seuil mais une symétrie : la boule pure n'a aucun côté où
pencher, et la moindre trace du corps ramène le voyage. Un planeur, un réglage, une durée.
