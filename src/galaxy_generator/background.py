"""Fondos: vacío, campo estelar, polvo nebular, red cósmica y fondo de microondas. Todo en puntos braille."""

from __future__ import annotations

import numpy as np

from galaxy_generator.color import Palette
from galaxy_generator.noise import fbm, smoothstep, warped_fbm, worley


def background_field(u, v, kind: str, spec: dict, palette: Palette, seed: int, rng: np.random.Generator):
    """Devuelve (densidad de puntos del fondo en [0, 1], color lineal por punto).

    Las texturas usan muchos puntos tenues: la densidad decide cuántos se encienden y `brightness`
    cuánto brillan. Así una nebulosa se lee como una nube suave y no como puntos sueltos.
    """
    level, brightness = spec.get("level", 0.0), spec.get("brightness", 0.0)
    shape = u.shape
    t = np.zeros(shape)
    color = np.zeros(shape + (3,), dtype=np.float32)

    if kind == "nebular_dust":
        n = warped_fbm(u * 1.1 + 4.0, v * 1.1 - 3.0, seed, strength=0.9, octaves=6)
        t = level * smoothstep(0.40, 0.80, n) ** 1.2
        warm = smoothstep(0.5, 0.8, n)[..., None]
        color = palette.sample(0.45 + 0.4 * n) * (1 - 0.35 * warm) + palette.accent * 0.35 * warm
    elif kind == "cosmic_web":
        # Red de filamentos: bordes de celdas de Voronoi deformadas, con cúmulos donde se cruzan.
        wu = u + 0.25 * (fbm(u * 1.4 + 3.0, v * 1.4, seed + 1, 4) - 0.5)
        wv = v + 0.25 * (fbm(u * 1.4, v * 1.4 - 3.0, seed + 2, 4) - 0.5)
        web, nodes = np.zeros(shape), np.zeros(shape)
        for scale, width, amp in ((1.7, 0.045, 1.0), (4.2, 0.04, 0.4)):
            k = seed + int(scale * 10)
            f1, f2, f3 = worley(wu * scale + 11.0, wv * scale - 7.0, k)
            # Unos filamentos se desvanecen y otros engordan: así la red no parece un panal regular.
            strength = amp * smoothstep(0.3, 0.62, fbm(u * 1.3 + scale, v * 1.3, k + 5, 3))
            w = width * (0.55 + 0.9 * fbm(u * 2.5, v * 2.5 + scale, k + 6, 3))
            web = np.maximum(web, strength * np.exp(-((f2 - f1) / w) ** 2))
            nodes = np.maximum(nodes, strength * np.exp(-((f3 - f1) / (w * 2)) ** 2))
        # Los filamentos se rompen en cuentas, como cadenas de galaxias.
        beads = 0.15 + 1.1 * smoothstep(0.25, 0.75, fbm(u * 8.0 + 5.0, v * 8.0, seed + 3, 4))
        t = level * np.clip((0.7 * web + 0.5 * nodes) * beads, 0.0, 1.0)
        hot = nodes[..., None]
        color = palette.sample(0.55 + 0.3 * web) * (1 + 1.6 * hot) * (1 - 0.4 * hot) + palette.accent * 0.4 * hot
    elif kind == "cmb":
        n = fbm(u * 2.4, v * 2.4, seed, 6)
        t = level * (0.35 + 0.65 * n)
        warm = smoothstep(0.38, 0.62, n)[..., None]
        color = palette.sample(np.full(shape, 0.55)) * (1 - warm) + palette.accent * warm
    color = np.asarray(color, dtype=np.float32) * brightness

    for _ in range(int(spec.get("distant_galaxies", 0))):
        cx, cy = rng.uniform(-0.92, 0.92, 2)
        a = rng.uniform(0.010, 0.022)
        b = a * rng.uniform(0.35, 0.8)
        ang = rng.uniform(0, np.pi)
        du, dv = u - cx, v - cy
        x = du * np.cos(ang) + dv * np.sin(ang)
        y = -du * np.sin(ang) + dv * np.cos(ang)
        blob = 0.45 * np.exp(-(x / a) ** 2 - (y / b) ** 2)
        color = np.where((blob > t)[..., None], palette.sample(0.7) * 0.7, color)
        t = np.maximum(t, blob)

    return t.astype(np.float32), color.astype(np.float32)
