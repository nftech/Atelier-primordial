# Case 02: Gray-Scott (not a Lenia: two substances)

Reference: J. E. Pearson, Complex Patterns in a Simple System, Science 261 (1993) 189, arXiv:patt-sol/9304003.

    dU/dt = Du lap(U) - U V^2 + F (1 - U)
    dV/dt = Dv lap(V) + U V^2 - (F + k) V

Forward Euler, time step 1. Finite differences on a 256 x 256 mesh for a system of size 2.5 x 2.5; the world wraps
around. Du = 2e-5, Dv = 1e-5. Start: U = 1, V = 0 everywhere, except a region set to U = 1/2, V = 1/4, then +-1 % noise.
Use F = 0.04, k = 0.06 (the user's choice of one point).
The paper says: U = 1, V = 0 is a steady state. From the equations: with no feed and no removal, U + V is conserved.
