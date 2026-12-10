"""The messenger RNA that matches a chain of amino acids: the standard genetic code, read backwards.

A chain read from its N end to its C end, one codon (three letters among A, C, G, U) per amino acid.
The code is redundant: most amino acids have several codons, so one chain matches many RNAs. `arnm` gives
one of them by a fixed choice (PROPOSAL: the first codon in alphabetical order), `how_many` says how many
there are, and `translate` reads an RNA back into a chain. With `frame=True` the RNA gets a start codon
(AUG) and a stop codon (UAA), as a real message has; the chain itself is not changed.
This describes the chains; it does not yet drive them: no RNA exists in the soup. Nothing is declared alive.
"""
import numpy as np

from .amino import AMINO

BASES = 'UCAG'
_AA = 'FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG'
CODE = {a + b + c: _AA[16 * i + 4 * j + k] for i, a in enumerate(BASES) for j, b in enumerate(BASES) for k, c in enumerate(BASES)}
CODONS = {}
for codon, aa in sorted(CODE.items()):
    CODONS.setdefault(aa, []).append(codon)
LETTER = [a[1] for a in AMINO]
START, STOP = 'AUG', 'UAA'


def sequences(soup, min_len=3):
    """Every chain of the soup with at least `min_len` residues, as letters from the N end to the C end."""
    typ, c_to, n_to = np.asarray(soup.typ), np.asarray(soup.c_to), np.asarray(soup.n_to)
    out = []
    for i in np.flatnonzero((n_to < 0) & (c_to >= 0)):
        seq, j, seen = [], int(i), 0
        while j >= 0 and seen <= len(typ):
            seq.append(LETTER[typ[j]])
            j, seen = int(c_to[j]), seen + 1
        if len(seq) >= min_len:
            out.append(''.join(seq))
    return out


def arnm(chain, frame=False):
    """One messenger RNA that codes for `chain` (letters), codon by codon."""
    body = ''.join(CODONS[a][0] for a in chain)
    return START + body + STOP if frame else body


def how_many(chain):
    """How many different RNAs code for this chain (an exact whole number)."""
    n = 1
    for a in chain:
        n *= len(CODONS[a])
    return n


def translate(rna):
    """Read an RNA three letters at a time, up to a stop codon: the chain it codes for."""
    out = []
    for i in range(0, len(rna) - 2, 3):
        a = CODE[rna[i:i + 3]]
        if a == '*':
            break
        out.append(a)
    return ''.join(out)


def report(soup, min_len=3, most=20):
    """The longest chains of the soup with their matching RNA: a list of dicts, longest first."""
    seqs = sorted(sequences(soup, min_len), key=lambda s: (-len(s), s))[:most]
    return [dict(chaine=s, longueur=len(s), arnm=arnm(s), arnm_complet=arnm(s, True), possibles=how_many(s)) for s in seqs]
