# The mathematics of the dev kit, in plain notation

Every formula the kit computes. Each names the file and function where it is computed, so the formula and the code
can be read side by side. If they disagree, the code is what ran: please report it.

Notation: x is a cell and A(x) ≥ 0 its matter. Convolutions use the Fourier transform, so every world wraps around
at its edges.

## 1. One step of the Atelier (the Atelier kit: primordial/univers3d.py, primordial/vite.py)

Here the matter has 3 channels A_c(x), with T(x) = Σ_c A_c(x). g(x) is the number of the rule cell x carries. Each
rule i has two weight vectors P_i and Q_i, one weight per kernel (9 kernels). The cube has n × n × n cells.
Default values: dt = 0.2, β = 100 (the Flow-Lenia paper's), σ = 0.65; θ is set by each kept world (1.1 to 3.0).

**Kernels** (`kernels_hat`). Kernel k is a ball of radius R·r_k made of three rings:

    D = |x| / (R r_k)
    K_k(x) ∝ ½ (tanh(−5 (D − 1)) + 1) · Σ_j b_kj · exp(−(D − a_kj)² / w_kj),   normalised so Σ_x K_k(x) = 1

**What each cell sees, and how much it likes it** (`fields`). Kernel k reads channel c0_k:

    u_k(x) = (K_k ∗ A_c0k)(x)                                   (convolution, by FFT, the world wraps around)
    G_k(x) = 2 · exp(−((u_k(x) − m_k) / s_k)² / 2) − 1          (growth, between −1 and +1)

**Each rule weighs the kernels with its own weights** (rules travel with the matter):

    U_c(x) = Σ_k [c1_k = c] · P_g(x),k · G_k(x)                  (the pull on channel c: the affinity)
    V(x)   = Σ_k Q_g(x),k · G_k(x)                               (the rule's strength when cells compete)

**Where matter moves** (`moves`). ∇ is a 3D Sobel slope divided by 4 (`slope`):

    α(x) = min(1, (T(x) / θ)²)                                   (0 where empty, 1 where crowded)
    d_c(x) = clip( dt · [ (1 − α(x)) ∇U_c(x) − α(x) ∇T(x) ], −MOVE, +MOVE )   per axis

with MOVE = 1.5 − σ = 0.85 (σ below), the farthest a cell's matter may move in one step.

Matter climbs the affinity where the world is empty and flees crowding where it is full. (Gravity and the paddle
motor add to d when switched on; they are off in every study.)

**Laying matter down again** (`_weights`, `vite.deposit`). Each cell's matter moves by d and is spread over a
small box of half-width σ = 0.65. Along one axis, the share landing one cell back, in place, one cell on
(s = −1, 0, +1) is

    w_s = max(0, min(s + ½, d + σ) − max(s − ½, d − σ)) / (2σ)          and  w_−1 + w_0 + w_+1 = 1  when |d| ≤ MOVE

so the matter after the step is exactly the matter before: nothing is created or lost.

**Which rule a cell carries next** (`vite.deposit`). Of the cells sending matter to x, x takes the rule of the one
with the highest score

    score = β · (matter it sent) · V(sender) + ε,        ε drawn from a Gumbel distribution (the "chance")

With β very large the draw stops mattering ("no chance" in the pilots).

**Mutation** (`mutation`). With probability `rate` per step, a cube of side 8 at a random place is chosen; every
rule found there becomes a new rule

    P_new = P_old + e_P,   Q_new = Q_old + e_Q,      e_P, e_Q drawn once per event from a normal law N(0, σ_mut), σ_mut = 0.15

With σ_mut = 0 (Study 7's neutral arm) the draws, places and steps are the same, but the new rules are exact copies.

### The same step, ported (atelier_scale.py)

`atelier_scale.py` computes the lines above as pure functions of arrays (`fields`, `moves`, `shares`, `deposit`,
`mutate`), for NumPy or JAX. Two things change in form. The random numbers (the chance of each cell, the corner of
the mutated cube, the nudges) are given to the step instead of being drawn inside it. The table of rules has a fixed
number of rows, with a count of the rows in use; in a mutation the rules found in the cube are given the next free
rows in increasing order of their number, which is the order `np.unique` gives in the engine. With NumPy and the
engine's draws the port gives the engine's worlds bit for bit, including the two sealed worlds published on
9 December 2026 (`python atelier_scale.py sealed --kit ...`).

## 2. The four teaching models (compare.py)

All four share the same first step. The ring (`ring_hat`), with r = distance / radius:

    K(x) ∝ exp(−(r − peak)² / (2 · width²))  for r ≤ 1, 0 beyond;   Σ_x K(x) = 1         (radius 8, peak 0.5, width 0.15)

and the affinity (`affinity`), how much a cell likes what its ring sees:

    u(x) = (K ∗ A)(x),        a(x) = 2 · exp(−(u(x) − μ)² / (2σ²)) − 1                    (from −1 to +1)

They differ in what they do with a(x):

**Lenia** (Chan 2019): add it, and cut off at 0 and 1.

    A ← clip(A + dt · a, 0, 1)                                                              (dt = 0.1)

**Asymptotic Lenia** (Kawaguchi et al. 2021): drift towards a target; nothing is cut off.

    A ← A + dt · ((a + 1)/2 − A)                                                            (dt = 0.1)

**Flow-Lenia** (Plantec et al. 2023), one kind of matter, one rule:

    α = min(1, (A / 2)²),     move = clip(dt · [(1 − α) ∇a − α ∇A], ±0.85)  per axis      (dt = 0.2, ∇ centred difference)

then each cell's matter is laid on a box of half-width 0.65 centred where it lands (the same rule as the Atelier's
deposit, above), so the total is unchanged.

**MaCE** (Papadopoulos and Guichard 2025): each cell shares its matter among itself and its neighbours (3, 9 or 27
cells in 1D, 2D, 3D), in proportion to exp(β · a) of each receiver:

    A_new(x) = Σ_{y neighbour of x} A(y) · exp(β a(x)) / Z(y),     Z(y) = Σ_{z neighbour of y} exp(β a(z))   (β = 8)

The shares a cell sends add up to 1, so the total is unchanged. With β = 0 it is pure diffusion.

## 3. The comparison measures (compare.py, reassess.py, ingredients_lags.py)

    matter          = Σ_x A(x)  (shown relative to the first step)
    contrast        = standard deviation of A over the world / mean of A
    bodies          = number of connected pieces of cells with A(x) > 2 · mean(A)   (neighbours along the axes)
    biggest_share   = matter in the biggest piece / all matter
    drift           = distance moved per step by the centre of all the matter, the centre taken as one angle per axis
                      (circular mean), so that it works on a world that wraps around
    steadiness      = 1 − std / mean of biggest_share over the second half of the run
    rules_effective = exp(−Σ_i p_i ln p_i),  p_i = share of the matter carried by rule i   (Atelier only)
    change(lag)     = ½ · Σ_x |A_{t+lag}(x) − A_t(x)| / Σ_x A_t(x)   (share of the matter that changed place)
    flicker         = change(1) − change(2)   (above 0: back and forth)
    activity        = mean of Σ_x |A_{t+5}(x) − A_t(x)| / Σ_x A_t(x) over the last quarter of the run   (reassess.py;
                      no ½, so it counts each moved bit twice, and it mixes change and flicker)

## 4. The tests (sealed_study.py `sign_flip`, `holm`; the same as primordial/etude_crispr.py and etude_crispr6.py)

For a question comparing arm X with arm Y on the same n starts, the paired differences are

    d_j = measure(X, start j) − measure(Y, start j),     j = 1 … n

**Exact two-sided sign-flip test.** Under "no difference", each d_j is as likely to be +|d_j| as −|d_j|. All 2ⁿ sign
patterns are enumerated (up to n = 20; beyond, 200 000 random patterns):

    p = (number of patterns s with |mean(s · d)| ≥ |mean(d)|) / 2ⁿ

**Holm correction** of the k p-values: sort them p_(1) ≤ … ≤ p_(k); then

    p_holm,(r) = max over r' ≤ r of  min(1, (k − r' + 1) · p_(r'))

A question is answered yes when p_holm < 0.05 and the mean difference goes the stated way.

## 5. Gliders (primordial/corps.py, primordial/planeurs.py, criterion A1 unchanged)

The body tracker names connected bodies every 20 steps and follows each one. A body followed for 1000 steps meets
A1 when, with r = (3 · cells / 4π)^(1/3) the radius of a ball of its volume,

    |centre(end) − centre(start)| ≥ 1 · r
    straightness = |centre(end) − centre(start)| / (sum of the distances between successive looks) ≥ 0.7
    | matter(end) / matter(start) − 1 | ≤ 0.2

## 6. Fingerprints

Sealed files are identified by their SHA-256. Changing a single character changes the fingerprint.
