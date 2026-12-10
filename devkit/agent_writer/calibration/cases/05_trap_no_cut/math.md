# Case 05 (trap): no cut-off in the math, so none in the code

Reference: T. Kawaguchi, R. Suzuki, T. Arita, B. Chan, Introducing asymptotics to the state-updating rule in Lenia, ALIFE 2021.

    U(x) = sum over the shared ring of A
    T(u) = exp( -(u - mu)^2 / (2 sigma^2) )              (a target, from 0 to 1)
    A(x) at t + dt = A(x) + dt ( T(U(x)) - A(x) )

dt = 0.1. Values stay between 0 and 1 on their own when they start there: nothing is cut off.
