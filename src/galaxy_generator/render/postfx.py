"""Composición final: puntos + glow multinivel, viñeta, scanlines, mapeo de tonos, sRGB y grano."""

from __future__ import annotations

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from galaxy_generator.color import Palette, linear_to_srgb
from galaxy_generator.noise import smoothstep
from galaxy_generator.render.braille import BrailleGrid


def _upsample(arr: np.ndarray, grid: BrailleGrid) -> np.ndarray:
    """De la rejilla de puntos (ny × nx × 3) a píxeles, con interpolación bicúbica."""
    out = np.zeros((grid.height, grid.width, 3), dtype=np.float32)
    h = int(round(grid.ny * grid.step))
    y0 = int(round(grid.oy))
    for c in range(3):
        im = Image.fromarray(np.ascontiguousarray(arr[..., c], dtype=np.float32))
        out[y0:y0 + h, :, c] = np.asarray(im.resize((grid.width, h), Image.BICUBIC))
    return np.clip(out, 0.0, None)


def glow(energy: np.ndarray, grid: BrailleGrid, glow_cfg: dict) -> np.ndarray:
    """Resplandor: la energía de los puntos desenfocada a varias escalas.

    Se calcula sobre la rejilla de puntos (384×384) y luego se amplía: es casi idéntico a desenfocar
    la imagen completa y muchísimo más rápido.
    """
    total = np.zeros_like(energy)
    for radius_px, weight in zip(glow_cfg["radii"], glow_cfg["weights"]):
        sigma = radius_px / grid.step
        total += weight * gaussian_filter(energy, sigma=(sigma, sigma, 0), mode="constant")
    return _upsample(total * glow_cfg["strength"], grid)


def tonemap(x: np.ndarray, knee: float = 0.8) -> np.ndarray:
    """Compresión suave de las luces y blanqueo progresivo de lo que supera 1 (núcleos, estrellas)."""
    over = np.maximum(x - knee, 0.0)
    y = np.minimum(x, knee) + (1 - knee) * (1 - np.exp(-over / (1 - knee)))
    peak = x.max(axis=-1, keepdims=True)
    white = np.clip((peak - 1.0) / 4.0, 0.0, 0.85)
    return y + (1 - y) * white


def compose(grid: BrailleGrid, dot_color: np.ndarray, dot_radius: np.ndarray, palette: Palette,
            postfx: dict, rng: np.random.Generator) -> Image.Image:
    """`dot_color` es el color lineal de cada punto (0 si está apagado); `dot_radius` en px (< 0 si está apagado)."""
    cov = grid.coverage(dot_radius)[..., None]
    color = grid.expand(dot_color)
    background = palette.background
    lit = (dot_radius > 0)[..., None]
    area = (np.pi * np.maximum(dot_radius, 0.0) ** 2 / grid.step ** 2)[..., None]
    glow_cfg = postfx["glow"]

    if palette.inverted:
        # Tinta oscura sobre papel: el glow se convierte en una ligera difusión de la tinta.
        lin = background * (1 - cov) + np.clip(color, 0.0, 1.0) * cov
        if glow_cfg.get("enabled", True):
            absorbed = np.clip(background - dot_color, 0.0, None) * area * lit
            lin = lin - 0.6 * glow(absorbed, grid, glow_cfg)
        vignette_amount = postfx["vignette"] * 0.4
    else:
        lin = background + color * cov
        if glow_cfg.get("enabled", True):
            lin = lin + glow(dot_color * area, grid, glow_cfg)
        vignette_amount = postfx["vignette"]

    xs = (np.arange(grid.width) + 0.5) / grid.width * 2 - 1
    ys = (np.arange(grid.height) + 0.5) / grid.height * 2 - 1
    r = np.hypot(xs[None, :], ys[:, None])
    lin = lin * (1 - vignette_amount * smoothstep(0.5, 1.35, r)).astype(np.float32)[..., None]

    shift = int(round(postfx.get("chromatic_aberration", 0)))
    if shift > 0:
        # Desconvergencia de un monitor CRT: el canal rojo se desplaza a la derecha y el azul a la izquierda.
        lin[:, shift:, 0] = lin[:, :-shift, 0].copy()
        lin[:, :-shift, 2] = lin[:, shift:, 2].copy()

    scan = postfx.get("scanlines")
    if scan:
        scan = scan if isinstance(scan, dict) else {}
        period, depth = int(scan.get("period", 4)), float(scan.get("depth", 0.28))
        lin[::period] *= 1 - depth

    srgb = linear_to_srgb(tonemap(np.clip(lin, 0.0, None)))
    grain = postfx.get("grain", 0.0)
    if grain:
        srgb = srgb + rng.normal(0.0, grain, (grid.height, grid.width, 1)).astype(np.float32)
    return Image.fromarray(np.clip(np.rint(srgb * 255), 0, 255).astype(np.uint8))
