# Vesicle to dish · Vésicule en boîte (dev kit 1.2.3, kit 1.25.7)

*English first, français ensuite.*

Find a body with a membrane in a world that runs, cut it out, and let it grow alone in a dish of its own.

1. Open the live world (or start a dish), then **Look**. The world is asked between two of its steps, also while it
   is paused. Its bodies are listed; the **candidate vesicles** come first, marked ★: a body with a membrane (one
   channel on its surface, another inside), with organelles (enclosed pieces of another channel) or hollow (a closed
   shell). A body that goes right across the world is the sea, not a vesicle: it comes last.
2. Choose a line: that body is lit in the 3D view, the rest faded. The tool says how far it spans and the box it
   needs. **The box is cut for the body**, not the body for the box: twice the body across, rounded up to a length
   the engine handles fast, and what a step of it costs on this computer once it has been measured (Clouds tab,
   « Measure this computer »). You can force a side instead.
3. **Send this body alone to a dish.** A copy leaves, taken at the step of the look: its matter and its rules, each
   cell keeping its own rule, with a few cells around it (its thin edge) and never a cell of another body. It arrives
   in an open box on the bench (Petri tab), where every tool of a dish works on it: 3D view, pipette, save, video,
   « Test its robustness ». The world it came from goes on, untouched.
4. **The vesicles sent** are followed: every few seconds, how many bodies, a membrane or not, how many organelles,
   how much of the matter is left. A change that holds for three looks is written down and shown in purple.

Saved in `vesicule/` of your data folder: `envois.csv`, `suivi.csv`, `evenements.txt`.

How to read it: « membrane », « organelle », « vesicle » are proposals of words on proposals of thresholds
(`primordial/organites.py`), to look with. A body that keeps its membrane alone, for long, at a finer grid, would be
worth a careful study; this tool only gets it into a dish. Nothing here is declared alive.

**FR.** Trouver un corps à membrane dans un monde qui tourne, le découper, le laisser grandir seul. **Regarder** :
les corps sont listés, les vésicules candidates (★ : une membrane, des organites ou un creux) en premier ; un corps
qui traverse tout le monde est la mer, pas une vésicule. Choisissez une ligne : le corps est éclairé, l'outil dit sa
taille et la boîte qu'il lui faut. **La boîte est taillée pour le corps**, pas l'inverse (deux fois le corps, et ce
qu'un pas coûte sur cet ordinateur une fois mesuré). **Envoyer** : une copie part, prise au pas du regard, avec ses
règles, quelques cases autour, jamais un autre corps ; elle arrive dans une boîte en espace ouvert sur la paillasse.
Le monde d'origine continue. Les vésicules envoyées sont suivies : corps, membrane, organites, matière ; ce qui
change et tient trois regards est noté en violet. Les mots et les seuils sont des propositions ; rien n'est déclaré
vivant.
