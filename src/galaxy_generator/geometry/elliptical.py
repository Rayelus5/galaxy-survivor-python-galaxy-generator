"""Elípticas (perfil tipo Sérsic, a veces con conchas) y lenticulares (bulbo + disco sin brazos)."""

from __future__ import annotations

import numpy as np

from galaxy_generator.geometry.common import Frame, GalaxyParams
from galaxy_generator.noise import fbm, smoothstep


def elliptical(f: Frame, p: GalaxyParams, seed: int):
    e = p.extra
    n = fbm(f.x * 2.2, f.y * 2.2, seed + 5, 4)
    d = e["amp"] * np.exp(-e["k"] * f.r ** e["exp"]) * (0.9 + 0.2 * n)
    # Conchas de marea: arcos tenues que dejan las fusiones antiguas.
    for radius, phase in e.get("shells", []):
        side = smoothstep(-0.2, 0.6, np.cos(f.th - phase))
        d += 0.09 * np.exp(-((f.r - radius) / 0.022) ** 2) * side * (0.6 + 0.8 * n)
    d *= 1 - smoothstep(0.85, 1.1, f.r)
    return d, np.zeros_like(d)


def lenticular(f: Frame, p: GalaxyParams, seed: int):
    e = p.extra
    n = fbm(f.x * 2.6, f.y * 2.6, seed + 9, 4)
    disk = 0.85 * np.exp(-f.r / p.disk_scale) * (0.92 + 0.16 * n)
    lens = 0.32 * np.exp(-(f.r / e["lens_radius"]) ** 4)
    ring = e["ring_amp"] * np.exp(-((f.r - e["ring_radius"]) / 0.05) ** 2) * (0.7 + 0.6 * n)
    d = (disk + lens + ring) * (1 - smoothstep(0.82, 1.05, f.r))
    return d, np.zeros_like(d)
