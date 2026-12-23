"""Ruido procedural determinista y vectorizado: ruido de valor, fBm, fBm con deformación y ruido celular."""

from __future__ import annotations

import numpy as np

_MASK32 = 0xFFFFFFFF


def _hash(ix: np.ndarray, iy: np.ndarray, seed: int) -> np.ndarray:
    """Hash entero de 32 bits por celda → float en [0, 1)."""
    h = ix.astype(np.uint32) * np.uint32(0x165667B1)
    h += iy.astype(np.uint32) * np.uint32(0x27D4EB2F)
    h += np.uint32((seed * 0x9E3779B1) & _MASK32)
    h ^= h >> np.uint32(15)
    h *= np.uint32(0x85EBCA77)
    h ^= h >> np.uint32(13)
    h *= np.uint32(0xC2B2AE3D)
    h ^= h >> np.uint32(16)
    return h * (1.0 / 4294967296.0)


def value_noise(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    fx0, fy0 = np.floor(x), np.floor(y)
    fx, fy = x - fx0, y - fy0
    ix, iy = fx0.astype(np.int64), fy0.astype(np.int64)
    ux = fx * fx * (3 - 2 * fx)
    uy = fy * fy * (3 - 2 * fy)
    a = _hash(ix, iy, seed)
    b = _hash(ix + 1, iy, seed)
    c = _hash(ix, iy + 1, seed)
    d = _hash(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm(x, y, seed: int, octaves: int = 5, lacunarity: float = 2.03, gain: float = 0.5) -> np.ndarray:
    """Movimiento browniano fraccional normalizado a [0, 1]."""
    total = np.zeros(np.broadcast(x, y).shape)
    amp, freq, norm = 0.5, 1.0, 0.0
    for i in range(octaves):
        total += amp * value_noise(x * freq + i * 17.13, y * freq - i * 11.71, seed + i * 1013)
        norm += amp
        amp *= gain
        freq *= lacunarity
    return total / norm


def warped_fbm(x, y, seed: int, strength: float = 0.5, octaves: int = 5) -> np.ndarray:
    """fBm con deformación de dominio: formas más orgánicas, como nubes o polvo."""
    qx = fbm(x + 1.7, y + 9.2, seed + 1, 4)
    qy = fbm(x + 8.3, y + 2.8, seed + 2, 4)
    return fbm(x + strength * (2 * qx - 1), y + strength * (2 * qy - 1), seed, octaves)


def worley(x, y, seed: int, jitter: float = 0.8) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Ruido celular: distancias al primer, segundo y tercer punto característico más cercanos.

    F2 − F1 ≈ 0 en los bordes entre celdas (filamentos); F3 − F1 ≈ 0 donde se cruzan tres celdas (nodos).
    """
    ix0, iy0 = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    f1 = np.full(np.shape(x), np.inf)
    f2, f3 = f1.copy(), f1.copy()
    margin = (1 - jitter) / 2
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = ix0 + dx, iy0 + dy
            px = cx + margin + jitter * _hash(cx, cy, seed)
            py = cy + margin + jitter * _hash(cx, cy, seed + 1)
            d = np.hypot(x - px, y - py)
            f3 = np.where(d < f2, f2, np.minimum(f3, d))
            f2 = np.where(d < f1, f1, np.minimum(f2, d))
            f1 = np.minimum(f1, d)
    return f1, f2, f3


def smoothstep(a: float, b: float, x) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)
