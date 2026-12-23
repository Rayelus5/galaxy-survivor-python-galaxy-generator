"""Galaxias anulares: anillo con nudos de formación estelar, radios tenues y núcleo desplazado."""

from __future__ import annotations

import numpy as np

from galaxy_generator.geometry.common import Frame, GalaxyParams
from galaxy_generator.noise import fbm, smoothstep


def ring(f: Frame, p: GalaxyParams, seed: int):
    e = p.extra
    n = fbm(f.x * 3.5 + 2.0, f.y * 3.5 - 1.0, seed + 7, 5)
    band = np.exp(-((f.r - e["radius"]) / e["width"]) ** 2)
    knots = band * (0.25 + 1.5 * n ** 1.6)
    spokes = ((1 + np.cos(e["spokes"] * f.th + 3 * (n - 0.5))) * 0.5) ** 10
    spokes *= smoothstep(0.12, 0.3, f.r) * (1 - smoothstep(e["radius"] - 0.14, e["radius"] - 0.03, f.r))
    inner = 0.12 * np.exp(-f.r / 0.25)
    d = e["amp"] * knots + e["spoke_amp"] * spokes + inner
    d *= 1 - smoothstep(e["radius"] + 0.15, e["radius"] + 0.35, f.r)
    return d, knots * n
