"""Nombres propios y designaciones de catálogo."""

from __future__ import annotations

import numpy as np

SYLLABLES = [
    "ve", "la", "thra", "or", "in", "ux", "ka", "sel", "mir", "ae", "ty", "ro",
    "zen", "qua", "li", "dra", "em", "os", "vi", "na", "rei", "tha", "cor", "yl",
]


def proper_name(rng: np.random.Generator) -> str:
    count = 3 if rng.random() < 0.55 else 2
    parts: list[str] = []
    while len(parts) < count:
        syllable = SYLLABLES[int(rng.integers(len(SYLLABLES)))]
        if not parts or syllable != parts[-1]:      # sin sílabas repetidas seguidas («Lala», «Kaka»)
            parts.append(syllable)
    name = "".join(parts)
    return name[0].upper() + name[1:]


def unique_name(rng: np.random.Generator, taken: set[str], blocklist: set[str]) -> str:
    """Primer nombre de la secuencia de la semilla que no esté usado ni en la lista de bloqueo."""
    while True:
        name = proper_name(rng)
        if name not in taken and name.lower() not in blocklist:
            return name


def designation(galaxy_id: int, fmt: str = "GX-{id:04d}") -> str:
    return fmt.format(id=galaxy_id)
