"""Fusiones: dos galaxias en interacción con colas de marea y un puente de estrellas entre ellas."""

from __future__ import annotations

import numpy as np

from galaxy_generator.geometry.common import GalaxyParams, make_frame
from galaxy_generator.geometry.spiral import spiral
from galaxy_generator.geometry.elliptical import elliptical
from galaxy_generator.noise import fbm


def _stream(u, v, points: np.ndarray, widths: np.ndarray, amps: np.ndarray) -> np.ndarray:
    """Densidad de una corriente de estrellas definida por una polilínea con ancho y brillo variables."""
    out = np.zeros_like(u)
    for (px, py), w, a in zip(points, widths, amps):
        np.maximum(out, a * np.exp(-((u - px) ** 2 + (v - py) ** 2) / (2 * w * w)), out=out)
    return out


def _tail(origin, start_angle: float, sweep: float, length: float, size: float, ca: float, sa: float,
          steps: int = 140):
    s = np.linspace(0.0, 1.0, steps)
    rho = (0.12 + length * s) * size
    phi = start_angle + sweep * s
    lx, ly = rho * np.cos(phi), rho * np.sin(phi) * 0.75
    points = np.stack([origin[0] + ca * lx - sa * ly, origin[1] + sa * lx + ca * ly], axis=1)
    widths = (0.025 + 0.06 * s) * size
    amps = 0.6 * (1 - s) ** 0.9 + 0.06
    return points, widths, amps


def component_centers(p: GalaxyParams) -> tuple[tuple[float, float], tuple[float, float]]:
    """Centros en pantalla de la galaxia principal (A) y de la secundaria (B)."""
    ca, sa = np.cos(p.angle), np.sin(p.angle)

    def place(offset):
        ox, oy = offset[0] * p.size, offset[1] * p.size
        return p.cx + ca * ox - sa * oy, p.cy + sa * ox + ca * oy

    return place(p.extra["a_offset"]), place(p.extra["b_offset"])


def merger(u, v, p: GalaxyParams, seed: int):
    """Devuelve densidad, juventud y el sistema de coordenadas de la galaxia principal."""
    e = p.extra
    ca, sa = np.cos(p.angle), np.sin(p.angle)
    a_pos, b_pos = component_centers(p)

    fa = make_frame(u, v, a_pos[0], a_pos[1], p.size * e["a_scale"], p.angle + e["a_angle"], p.tilt)
    pa = GalaxyParams(**{**p.__dict__, "arms": 2, "pitch": e["a_pitch"], "arm_warp": 0.7})
    d_a, young_a = spiral(fa, pa, seed)

    fb = make_frame(u, v, b_pos[0], b_pos[1], p.size * e["b_scale"], p.angle + e["b_angle"], e["b_tilt"])
    if e["b_kind"] == "elliptical":
        pb = GalaxyParams(**{**p.__dict__, "extra": {"amp": 1.6, "k": 3.3, "exp": 0.6, "shells": []}})
        d_b, young_b = elliptical(fb, pb, seed + 101)
    else:
        pb = GalaxyParams(**{**p.__dict__, "arms": 2, "pitch": e["b_pitch"], "arm_warp": 0.8})
        d_b, young_b = spiral(fb, pb, seed + 101)
    # Núcleo de la segunda galaxia (el de la principal lo añade el rasgo Core).
    d_b = d_b + 0.7 * np.exp(-(np.hypot(fb.x, fb.yb) / 0.08) ** 2)

    tail_a = _tail(a_pos, e["tail_a_angle"], e["tail_sweep"], e["tail_length"], p.size, ca, sa)
    tail_b = _tail(b_pos, e["tail_a_angle"] + np.pi, e["tail_sweep"], e["tail_length"] * 0.85, p.size, ca, sa)
    s = np.linspace(0.0, 1.0, 60)[:, None]
    bend = np.array([-(b_pos[1] - a_pos[1]), b_pos[0] - a_pos[0]]) * 0.25
    bridge_pts = (1 - s) * np.array(a_pos) + s * np.array(b_pos) + np.sin(np.pi * s) * bend
    bridge = (bridge_pts, np.full(60, 0.03 * p.size), np.full(60, 0.22))

    streams = np.zeros_like(u)
    for points, widths, amps in (tail_a, tail_b, bridge):
        np.maximum(streams, _stream(u, v, points, widths, amps), out=streams)
    # Las colas se rompen en grumos, como corrientes de estrellas reales.
    streams *= 0.3 + 1.2 * fbm(u * 7.0, v * 7.0, seed + 31, 5) ** 1.5

    # Brotes de formación estelar que dispara la colisión: cúmulos jóvenes en las colas y el puente.
    paths = (tail_a[0], tail_b[0], bridge_pts)
    bursts = np.zeros_like(u)
    for path, pos, amp, radius in e["bursts"]:
        bx, by = paths[path][int(pos * (len(paths[path]) - 1))]
        r = radius * p.size
        bursts += amp * np.exp(-((u - bx) ** 2 + (v - by) ** 2) / (r * r))

    # Halo común: la luz difusa de las dos galaxias ya mezcladas.
    mx, my = (a_pos[0] + b_pos[0]) / 2, (a_pos[1] + b_pos[1]) / 2
    halo = 0.12 * np.exp(-((u - mx) ** 2 + (v - my) ** 2) / (0.5 * p.size) ** 2)

    d = d_a + d_b * e["b_amp"] + streams + bursts + halo
    young = np.clip(young_a + young_b + streams * 0.8 + bursts * 1.5, 0, 1)
    return d, young, fa
