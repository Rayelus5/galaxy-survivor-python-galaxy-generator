"""Rareza: puntuación por contenido de información, ranking, niveles y distribución esperada de los rasgos.

score = Σ −log₂(frecuencia real de cada valor en la colección). Un rasgo que la galaxia no tiene
(por ejemplo, Arms en una elíptica) cuenta como el valor «ausente», con su propia frecuencia:
así los tipos con menos rasgos no salen penalizados ni favorecidos.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

import numpy as np

from galaxy_generator.config import Config
from galaxy_generator.plan import GalaxyPlan
from galaxy_generator.rng import derive_seed
from galaxy_generator.traits import TraitSampler

ABSENT = "—"


@dataclass
class Rarity:
    galaxy_id: int
    score: float
    rank: int          # 1 = la más rara
    tier: str          # clave del nivel (common … legendary)


def trait_counts(cfg: Config, plan: list[GalaxyPlan]) -> dict[str, Counter]:
    order = cfg.traits["draw_order"]
    return {key: Counter(e.traits.get(key, ABSENT) for e in plan) for key in order}


def score_collection(cfg: Config, plan: list[GalaxyPlan]) -> dict[int, Rarity]:
    """Puntuación, puesto y nivel de cada galaxia. Empates: gana el número de galaxia más bajo."""
    counts = trait_counts(cfg, plan)
    n = len(plan)
    scores = {
        e.galaxy_id: sum(-math.log2(counts[key][e.traits.get(key, ABSENT)] / n) for key in counts)
        for e in plan
    }
    ordered = sorted(plan, key=lambda e: (-round(scores[e.galaxy_id], 9), e.galaxy_id))

    # Niveles desde el más raro: Legendary = el 3 % de arriba, etc. El más común se queda con el resto.
    tiers = cfg.collection["rarity"]["tiers"]
    bounds, start = [], 0
    for tier in reversed(tiers[1:]):
        size = round(tier["share"] * n)
        bounds.append((start, start + size, tier["key"]))
        start += size
    bounds.append((start, n, tiers[0]["key"]))

    result = {}
    for position, entry in enumerate(ordered):
        tier = next(key for lo, hi, key in bounds if lo <= position < hi)
        result[entry.galaxy_id] = Rarity(entry.galaxy_id, scores[entry.galaxy_id], position + 1, tier)
    return result


def expected_counts(cfg: Config, simulations: int = 20000) -> dict[str, dict[str, float]]:
    """Piezas esperadas de cada valor, simulando el sorteo con todas sus reglas (no basta con los pesos:
    las reglas y los rasgos condicionados cambian las proporciones). Las cuotas cuentan en número exacto."""
    sampler = TraitSampler(cfg.traits)
    total = int(cfg.collection["collection"]["total"])
    quotas = cfg.collection["rarity"].get("quotas", {})
    exclude = {trait: set(q["values"]) for trait, q in quotas.items()}
    rng = np.random.Generator(np.random.PCG64(derive_seed("expected", cfg.master_seed, simulations)))
    counts = {key: Counter() for key in sampler.order}
    for _ in range(simulations):
        traits = sampler.draw(rng, exclude=exclude)
        for key in sampler.order:
            counts[key][traits.get(key, ABSENT)] += 1
    expected = {key: {value: c / simulations * total for value, c in counter.items()}
                for key, counter in counts.items()}
    for trait, quota in quotas.items():
        for value, count in quota["values"].items():
            expected[trait][value] = float(count)
            expected[trait][quota["from"]] -= count
    return expected


def deviation_flag(real: int, expected: float, total: int, tolerance: float) -> bool:
    """True si la diferencia supera la tolerancia relativa y, además, el ruido normal del azar (3σ).

    Con pocas piezas esperadas (p. ej. 15), una desviación del 20 % es puro azar; por eso no basta
    con la tolerancia relativa."""
    if expected <= 0:
        return real > 0
    sigma = math.sqrt(expected * (1 - expected / total))
    return abs(real - expected) > max(tolerance * expected, 3 * sigma)
