"""Espirales y espirales barradas: brazos en espiral logarítmica r = r0 · e^(θ·pitch)."""

from __future__ import annotations

import numpy as np

from galaxy_generator.geometry.common import Frame, GalaxyParams
from galaxy_generator.noise import fbm, smoothstep


def spiral(f: Frame, p: GalaxyParams, seed: int, barred: bool = False):
    warp = (fbm(f.x * 1.6 + 3.1, f.y * 1.6 - 7.4, seed + 11, 4) - 0.5) * 2 * p.arm_warp
    r0 = p.bar_length * 0.95 if barred else 0.06
    phase = p.arms * (f.th + warp - np.log((f.r + 0.015) / r0) / p.pitch)
    arm = ((1 + np.cos(phase)) * 0.5) ** p.arm_sharpness
    if barred:
        arm *= smoothstep(p.bar_length * 0.55, p.bar_length * 1.15, f.r)

    clump = fbm(f.x * 4.5, f.y * 4.5, seed + 23, 5)
    # Bandas de polvo en el borde interior de los brazos.
    dust = ((1 + np.cos(phase - p.dust_offset)) * 0.5) ** 14 * smoothstep(0.08, 0.25, f.r)
    # Los brazos se apagan más despacio que el disco: llegan más lejos y contrastan con el espacio entre ellos.
    disk = np.exp(-f.r / p.disk_scale)
    arm_envelope = np.exp(-f.r / (p.disk_scale * 1.3))
    d = (disk * p.interarm + arm_envelope * p.arm_amp * arm * (0.35 + 1.15 * clump)) * (1 - p.dust * dust)

    if barred:
        bar = np.exp(-(f.x / p.bar_length) ** 2 - (f.y / p.bar_width) ** 2)
        d += p.bar_amp * bar * (0.75 + 0.5 * clump)

    d *= 1 - smoothstep(0.82, 1.08, f.r)
    young = arm * clump * smoothstep(0.12, 0.35, f.r)
    return d, young


def barred_spiral(f: Frame, p: GalaxyParams, seed: int):
    return spiral(f, p, seed, barred=True)
