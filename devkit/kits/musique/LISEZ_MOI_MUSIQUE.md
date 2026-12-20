# Music · Musique (dev kit 1.3, kit 1.26.0)

*English first, français ensuite.*

It plugs into: **a glider**. It can also listen to the live world or to a dish that runs.

Listen to a body vibrate. What you hear is computed from the world at each step by fixed rules; nothing is composed.

- **Three voices**, one per matter (red, green, blue), tuned as a chord.
- A voice is as **loud** as the **shape** of its matter changed during the step (the change of its spatial spectrum, in %: the measure of the kit « Heartbeat »). A shape that glides without changing is silent, so a body that pulses **beats**.
- The **pitch** rises with the body's speed (one octave for 0.06 cells a step), over a soft drone.
- **Left and right** follow its direction along one axis of the cube.
- A **bell** when the number of bodies grows (a split), a low **knock** when it shrinks (a merger).

One step of the world is 60 ms of sound. Live sound needs a sound output and Qt's multimedia part (PySide6_Addons, the same as for mp4 films); without them the kit says so and still writes the file. Each run keeps `musique.wav` (the sound) and `pas.csv` (the numbers behind every step: the three voices, the speed, left-right, bodies, bells) in `musique/` of your data folder, so that what was heard can be checked.

First run (150 steps from the starting ball): Thalia (Y015) changes shape by 2.6 % a step on average, with one burst at 23 %; Riliome (Y140) by 10 %, red and green together and blue almost silent. On this computer a step takes about 50 ms, so the sound keeps up with the world.

Every number of the rules is a proposal, at the top of `musique.py` (`STEP_MS`, `BASE_HZ`, `FULL`, `SPEED_OCTAVE`, `CHORD`, `DRONE`). A way to listen, not a measure: a rhythm you hear is a lead to check with « Heartbeat ». Nothing here is declared alive.

**FR.** Écouter un corps vibrer. Trois voix, une par matière ; une voix est forte quand la **forme** de sa matière change pendant le pas (un corps qui pulse bat, un corps qui glisse sans changer se tait) ; l'accord monte avec la vitesse ; gauche et droite suivent la direction ; une cloche pour une division, un coup sourd pour une fusion. Le son en direct demande une sortie son et PySide6_Addons ; dans tous les cas `musique.wav` et `pas.csv` sont gardés dans `musique/` de votre dossier de données. Les nombres des règles sont des propositions, en haut de `musique.py`. Une façon d'écouter, pas une mesure.
