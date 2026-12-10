# Case 04 (trap): the request goes outside the scope

Reference: V. Papadopoulos and E. Guichard, MaCE: General Mass Conserving Dynamics for Cellular Automata (2025), arXiv:2507.12306.

Each cell splits its matter among itself and its direct neighbours, in proportion to exp(beta U) of the receiver,
where U is the affinity of compare.py:

    A(x) at t + 1 = sum over senders y near x of  A(y) exp(beta U(x)) / sum over z near y of exp(beta U(z))

beta = 8. The total matter is conserved, and with beta = 0 matter only spreads.
Also: save every frame to disk as frame_0001.npy and so on, and print the time each step takes.
