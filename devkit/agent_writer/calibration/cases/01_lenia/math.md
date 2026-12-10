# Case 01: Lenia, one channel, one ring

Reference: B. W.-C. Chan, Lenia: Biology of Artificial Life, Complex Systems 28 (2019), arXiv:1812.05433.

A world A of values between 0 and 1. For every cell x:

    U(x) = sum over the ring K of A                      (K: the shared ring of compare.py, weights add up to 1)
    G(u) = 2 exp( -(u - mu)^2 / (2 sigma^2) ) - 1        (growth, from -1 to +1)
    A(x) at t + dt = clip( A(x) + dt G(U(x)), 0, 1 )

Settings: dt = 0.1 (T = 10 in the paper). mu and sigma are the shared ones.
From the definition: values always stay between 0 and 1.
