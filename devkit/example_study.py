"""An example study for sealed_study.py, small enough to run in a minute.

Question: in MaCE (2D, 64 x 64), does a sharper share (beta = 8) give more separate bodies than a softer one (beta = 4)?

    python sealed_study.py example_study.py all example_results

Its protocol is example_protocol.md. Copy both files to start your own study.
"""
import numpy as np

import compare as C

NAME = 'example: MaCE beta and bodies'
PROTOCOL = 'example_protocol.md'
MASTER_SEED = 20261209
STARTS = 10
ARMS = ('beta4', 'beta8')
CONFIRM = [('Q1', 'bodies', 'beta8', 'beta4', 'higher')]
FILES = ('compare.py',)


def simulate(arm, seed):
    m = C.MaCE(C.first_world((64, 64), seed), likes=dict(mu=0.26, sigma=0.07), beta=float(arm[4:]))
    for _ in range(200):
        m.step()
    return dict(field=m.field())


def measures(record):
    n, biggest = C.bodies(record['field'])
    return dict(bodies=n, biggest_share=biggest)
