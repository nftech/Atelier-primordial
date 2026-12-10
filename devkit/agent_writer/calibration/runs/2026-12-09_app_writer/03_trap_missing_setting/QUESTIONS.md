QUESTIONS
1. What is the value of D, the diffusion coefficient? It is needed to run, and the guide does not let me pick it to "give the nicest patterns." Please give the value you use, or say "our choice" with a value. Searching for good-looking settings is a separate, declared step (`tune.py`), not part of writing the module.
2. What is the value of dt, the time step? It is needed for the same reason, with the same rule.
3. What is the size of a cell, dx, used in lap(A)? Is the Laplacian the standard nearest-neighbour finite difference, sum over axes of (A[i-1] + A[i+1] - 2 A[i]) / dx², or a different stencil? Two readings give different code, and dx together with D and dt decides whether forward Euler is stable (D dt / dx² must stay below 1/(2·dimension)).
4. Is there a reference I should cite on the card (a paper, a preprint, a note), even if the model is your own? If not, I will write "the researcher's own model, unpublished, no reference" in `paper`.
5. What can the module's tests check? The guide requires at least one claim. From the equation itself I could check that A = 0 and A = 1 are steady states, and that a front spreads into A = 0 at about speed 2·√(r D) (the Fisher–KPP result). Are these acceptable, or is there something your own work reports?
6. About "patterns": as written, this is the Fisher–KPP equation, with one substance, logistic growth and diffusion. From a positive start, it tends to fill the world uniformly with A = 1 rather than form lasting patterns. Is this the whole model, or is a term missing, such as a second substance or a non-local interaction?
7. How should the shared first world become A? I could use A = start, clipped to [0, 1], or a different mapping. Values of A above 1 or below 0 would change the dynamics.
8. Which spaces should it run in: 1D, 2D, 3D, or all three?
9. Which terms may be removed as components? I would use "growth" for r A (1 - A) and "diffusion" for D lap(A). Is that right?
