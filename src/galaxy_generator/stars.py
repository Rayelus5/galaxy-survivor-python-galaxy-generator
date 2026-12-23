"""Estrellas individuales: de fondo, resueltas dentro de la galaxia y brillantes en cruz (glints)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from galaxy_generator.color import Palette, blackbody_linear


@dataclass
class StarLayer:
    mask: np.ndarray     # puntos que se encienden obligatoriamente
    color: np.ndarray    # color lineal (HDR) de esos puntos


def background_stars(shape, probability: float, palette: Palette, rng: np.random.Generator) -> StarLayer:
    mask = rng.random(shape) < probability
    brightness = 0.35 + 0.9 * rng.random(shape) ** 6       # casi todas tenues, muy pocas brillantes
    temperature = rng.uniform(3200, 14000, shape)
    mix = min(1.0, palette.blackbody_mix * 2)
    color = palette.sample(0.85) * (1 - mix) + blackbody_linear(temperature) * mix
    return StarLayer(mask, (color * brightness[..., None]).astype(np.float32))


def galaxy_stars(t: np.ndarray, young: np.ndarray, probability: float, palette: Palette,
                 rng: np.random.Generator) -> StarLayer:
    """Estrellas resueltas: más en las zonas densas; azules en los brazos jóvenes, rojizas en el bulbo."""
    p = probability * np.clip(t * 2.2, 0, 1) ** 1.2
    mask = (rng.random(t.shape) < p) & (t < 0.85)
    temperature = 3300 + young * 15000 + rng.uniform(0, 1500, t.shape)
    base = palette.sample(np.clip(t + 0.3, 0, 1))
    color = base * (1 - palette.blackbody_mix) + blackbody_linear(temperature) * palette.blackbody_mix
    brightness = 1.1 + 0.8 * rng.random(t.shape)
    if palette.detail is not None and palette.detail_stars > 0:
        # Algunas estrellas resueltas toman el color secundario de la paleta.
        pick = rng.random(t.shape) < palette.detail_stars
        color = np.where(pick[..., None], palette.detail * 0.85, color)
    return StarLayer(mask, (color * brightness[..., None]).astype(np.float32))


def glint_centers(t: np.ndarray, count: int, rng: np.random.Generator, margin: int = 3) -> list[tuple[int, int, bool]]:
    """Posiciones (fila, columna, grande) de las estrellas brillantes: la mayoría sobre la galaxia."""
    ny, nx = t.shape
    inner = np.zeros_like(t, dtype=bool)
    inner[margin:ny - margin, margin:nx - margin] = True
    on_galaxy = np.flatnonzero(inner & (t > 0.12) & (t < 0.65))
    off_galaxy = np.flatnonzero(inner & (t < 0.03))
    picks = []
    n_bg = max(1, count // 4)
    for pool, n in ((on_galaxy, count - n_bg), (off_galaxy, n_bg)):
        if len(pool) and n > 0:
            chosen = rng.choice(pool, size=min(n, len(pool)), replace=False)
            picks.extend(int(i) for i in np.sort(chosen))
    return [(i // nx, i % nx, bool(rng.random() < 0.3)) for i in picks]
