# Confirm this lead · Confirmer cette piste (dev kit 1.2.4, kit 1.25.9)

*English first, français ensuite.*

It plugs into: **another kit's run**.

A past run of Mass limits, Wound and heal, Steer the birth or Heartbeat is run twice more: at half the time step, and on a grid 1.5 times finer (about eight times longer). For each job the kit's yes-or-no is compared with the first run: holds, time (it changes at dt/2), space (it changes on the finer grid), artefact (both).

A lead that holds here is still a lead: the lab's daily run is the check that counts.

Saved in `confirmer/` of your data folder. It is built on the kit bench (`primordial/app/banc_kit.py`). The thresholds are proposals, written at the top of `confirmer.py`; a first run is a lead, not a result. Nothing here is declared alive.

**FR.** Un essai passé (Limites de masse, Blessure, Coup de pouce, Pouls) est refait à dt/2 puis sur une grille 1,5 fois plus fine. Pour chaque travail : tient, le pas de temps, la grille, ou artefact. Les seuils sont des propositions ; un premier essai est une piste, pas un résultat.
