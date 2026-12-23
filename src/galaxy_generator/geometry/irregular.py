"""Irregulares (nubes de ruido con regiones de formación estelar) y enanas (esferoidales o irregulares)."""

from __future__ import annotations

import numpy as np

from galaxy_generator.geometry.common import Frame, GalaxyParams, gaussian_blob
from galaxy_generator.noise import smoothstep, warped_fbm


def _knots(f: Frame, knots) -> np.ndarray:
    total = np.zeros_like(f.x)
    for kx, ky, radius, amp in knots:
        total += amp * gaussian_blob(f.x, f.y, kx, ky, radius)
    return total


def irregular(f: Frame, p: GalaxyParams, seed: int, amplitude: float = 1.0):
    e = p.extra
    w = warped_fbm(f.x * 1.8 + e["ox"], f.y * 1.8 + e["oy"], seed + 3, strength=0.7, octaves=5)
    envelope = np.exp(-((f.x - e["env_dx"]) ** 2 + (f.y - e["env_dy"]) ** 2) / (2 * e["env_radius"] ** 2))
    cloud = envelope * smoothstep(0.32, 0.8, w) ** 1.4 * (0.6 + 0.8 * w)
    knots = _knots(f, e["knots"])
    d = amplitude * (1.6 * cloud + knots)
    return d, np.clip(knots * 1.5 + cloud * 0.6, 0, 1)


def dwarf(f: Frame, p: GalaxyParams, seed: int):
    e = p.extra
    if e["kind"] == "irregular":
        return irregular(f, p, seed, amplitude=0.6)
    # Esferoidal enana: tenue y granulada, con las estrellas resueltas como protagonistas.
    w = warped_fbm(f.x * 2.0, f.y * 2.0, seed + 5, strength=0.4, octaves=4)
    d = 0.55 * np.exp(-(f.r / 0.5) ** 2) * (0.7 + 0.6 * w)
    return d, np.zeros_like(d)
