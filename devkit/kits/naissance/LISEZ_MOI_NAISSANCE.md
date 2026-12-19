# Birth clock · Horloge des naissances (dev kit 1.2.3, kit 1.25.8)

*English first, français ensuite.*

From the starting ball to the body that travels: how many steps? Seb's eye says about 60, with no noise, and that
the body runs slowly while the shape takes its place. This tool puts clocks on it, species by species.

Each glider ticked starts from its own ball, in the lab's reference setting (the ball, the seed and the rules of the
tournament). Every 5 steps:

- **the shape**: how much it changed in 5 steps, in %. It is measured on the body's spectrum (the size of each wave
  it is made of), which does not see where the body is, so travelling does not count as a change of shape;
- **the speed**: cells per 100 steps, over the last 10 steps.

Three clocks come out (proposals of tests):

| Clock | Test |
|---|---|
| the calm | the ball has relaxed: the first low point of the curve of the shape's change |
| take-off | the first step from which the body travels (0.5 cell per 100 steps or more), for good |
| speed settled | the first step from which the speed stays at 80 % or more of its final value |

A travelling body does not then keep a fixed shape: it goes on changing as it travels, and the table gives how much
(% in 5 steps at the end of the run). So there is no « shape taken for good » to time; the calm is the moment the
eye reads as « the shape takes its place ».

**First run, 19 December 2026** (400 steps, the first five gliders of the list, exploratory): the calm at about step
55 and take-off at steps 60 and 65 for the two fastest (speed settled at 135 and 220), take-off at 120 for a third;
two of the five did not travel within 400 steps. That agrees with « about 60 steps » for the ones that take off
early. One ball and one seed a species: the time of this birth, not of every birth.

Saved in `naissance/` of your data folder: `reglages.json`, a csv per glider, `naissances.csv`, the moments.
Nothing here is declared alive.

**FR.** De la boule de départ au corps qui voyage : combien de pas ? Chaque planeur coché part de sa boule, dans le
réglage de référence du labo. Tous les 5 pas : **la forme** (combien elle a changé, mesurée sur le spectre du corps,
qui ne voit pas où il est : voyager ne compte pas) et **la vitesse**. Trois horloges (des propositions) :
**l'accalmie** (la boule s'est posée : premier creux de la courbe), **le décollage** (il voyage, pour de bon) et **la
vitesse établie** (80 % de sa valeur finale). Un corps qui voyage ne garde pas une forme fixe : il continue de
changer, et la table dit de combien. **Premier essai** (400 pas, cinq planeurs) : accalmie vers le pas 55, décollage
aux pas 60 et 65 pour les deux plus rapides, 120 pour un troisième ; deux sur cinq ne voyagent pas en 400 pas. Cela
rejoint « environ 60 pas ». Une boule, une graine par espèce.
