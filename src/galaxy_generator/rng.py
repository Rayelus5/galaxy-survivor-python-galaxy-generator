"""Semillas deterministas.

Cada galaxia deriva su semilla de la semilla maestra, y cada subsistema (rasgos, geometría, estrellas…)
deriva la suya de la de la galaxia. Así, cambiar un subsistema no altera el azar de los demás.
"""

from __future__ import annotations

import hashlib

import numpy as np


def derive_seed(*parts: object) -> int:
    """Semilla de 64 bits derivada de forma estable (SHA-256) de las partes dadas."""
    text = "\x1f".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def galaxy_seed(master: int, galaxy_id: int) -> int:
    # La etiqueta "token" forma parte del hash: cambiarla cambiaría todas las galaxias.
    return derive_seed("token", master, galaxy_id)


def sub_rng(seed: int, name: str) -> np.random.Generator:
    """Generador PCG64 independiente para un subsistema de la galaxia."""
    return np.random.Generator(np.random.PCG64(derive_seed(seed, name)))


def sub_seed32(seed: int, name: str) -> int:
    """Semilla de 32 bits para el ruido procedural."""
    return derive_seed(seed, name) & 0xFFFFFFFF
