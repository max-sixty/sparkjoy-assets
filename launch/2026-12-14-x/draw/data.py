"""Reads what the launch thread's charts draw, the way model/docs.py does, and caches it so that
redrawing them doesn't read the sessions again. Run from phone.py."""

import argparse
import os
import pickle
import sys
import tempfile
from pathlib import Path

REPO = Path(os.environ.get("SPARKJOY_REPO", Path.home() / "workspace/sparkjoy"))
sys.path.insert(0, str(REPO / "model"))

import docs
import fit
import numpy as np

CACHE = Path(tempfile.gettempdir()) / "sparkjoy-launch-data.pkl"


def load():
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    S, _, _ = fit.read(
        argparse.Namespace(since=docs.SINCE, until=docs.UNTIL, projects=fit.PROJECTS)
    )
    ttl = fit.usual(s.ttl for s in S)
    c = fit.prices(fit.MODEL, ttl)
    p = fit.measure(S, ttl, c)
    parts = docs.context.measure(S, p)
    # windows() needs resamples only for the intervals it reports, which the charts don't draw.
    _, charted = docs.windows(S, p, [np.arange(len(S))])
    data = {"S": S, "p": p, "c": c, "parts": parts, "charted": charted}
    CACHE.write_bytes(pickle.dumps(data))
    return data
