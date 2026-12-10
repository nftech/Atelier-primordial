"""For worker processes: take the same computing paths as the parent (1.19.0). Imports nothing of the lab, so it runs
before any module that would pick SciPy."""
import sys


def same_paths(no_scipy):
    if no_scipy:
        sys.modules['scipy'] = None
