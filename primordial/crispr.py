"""CRISPR-Cas9 on the lab's sequences, as a model on letters: nothing here is a laboratory protocol.

The gene of a chain is the DNA copy of its messenger RNA (U becomes T), with its complementary strand.
Cas9 carries a guide of 20 letters. It cuts where the DNA matches the guide and is followed at once by
the three letters N-G-G (the PAM; N is any letter), on either strand; the cut falls 3 letters before the PAM.
What the repair does is the edit (the three classic outcomes):
  knock_out   a few letters are lost at the cut: the reading frame shifts (or, by threes, residues are lost)
  insert      letters are added at the cut
  replace     the stretch around the cut is rewritten from a template (a chosen change of the chain)
`translate` reads the edited gene back into a chain, so the effect on the chain is seen directly.
Simplifications (PROPOSALS): the match must be exact (no off-target cuts), the repair is the one asked for.
"""
from . import arnm

PAIR = {'A': 'T', 'T': 'A', 'C': 'G', 'G': 'C'}
GUIDE = 20


def gene(chain, frame=True):
    """The coding DNA strand of a chain (start and stop codons included when frame is True)."""
    return arnm.arnm(chain, frame).replace('U', 'T')


def reverse(dna):
    return ''.join(PAIR[b] for b in reversed(dna))


def translate(dna):
    """The chain a gene codes for: from its first ATG when there is one, else from its first letter."""
    start = dna.find('ATG')
    rna = dna[max(start, 0):].replace('T', 'U')
    return arnm.translate(rna)


def sites(dna, strand_too=True):
    """Every place Cas9 could cut: (guide, cut position on the given strand, strand '+' or '-')."""
    out = []
    for s, seq in (('+', dna),) + ((('-', reverse(dna)),) if strand_too else ()):
        for i in range(len(seq) - GUIDE - 2):
            if seq[i + GUIDE + 1:i + GUIDE + 3] == 'GG':
                cut = i + GUIDE - 3
                out.append((seq[i:i + GUIDE], cut if s == '+' else len(dna) - cut, s))
    return out


def find(dna, guide):
    """Where this guide makes Cas9 cut (positions on the given strand); empty when it matches nowhere."""
    return [cut for g, cut, _ in sites(dna) if g == guide.upper().replace('U', 'T')]


def knock_out(dna, cut, lost=1):
    return dna[:cut] + dna[cut + lost:]


def insert(dna, cut, letters):
    return dna[:cut] + letters + dna[cut:]


def replace(dna, cut, template, before=None):
    """Rewrite the stretch around the cut: `before` letters upstream of the cut (default: half the template)."""
    before = len(template) // 2 if before is None else before
    start = max(0, cut - before)
    return dna[:start] + template + dna[start + len(template):]


def edit(chain, guide=None, how='knock_out', **kw):
    """The whole path for a chain: its gene, the cut, the repair, the new chain.
    guide None: the first site found. Returns a dict, or None when Cas9 finds no place to cut."""
    dna = gene(chain)
    all_sites = sites(dna)
    if guide is None and all_sites:
        guide = all_sites[0][0]
    cuts = find(dna, guide) if guide else []
    if not cuts:
        return None
    cut = cuts[0]
    new = dict(knock_out=knock_out, insert=insert, replace=replace)[how](dna, cut, **kw)
    return dict(chaine=chain, gene=dna, guide=guide, coupe=cut, sites=len(all_sites), reparation=how,
                gene_modifie=new, chaine_modifiee=translate(new)[1:], chaine_avant=translate(dna)[1:])
