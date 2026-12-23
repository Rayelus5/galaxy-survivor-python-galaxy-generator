"""Plan de la colección: los rasgos, el nombre y el número de cada galaxia, antes de dibujar nada.

1. Cada galaxia se sortea con su propia semilla, que sale de la semilla maestra y de su orden de generación.
2. DNA único: si una combinación de rasgos se repite, la galaxia se vuelve a sortear (de forma determinista).
3. Cuotas: los valores ultra-raros se reparten en número exacto (collection.yaml → rarity.quotas).
4. Nombres propios únicos.
5. Barajado final con la semilla registrada (collection.yaml → seeds.shuffle): el número de cada galaxia.

Sortear rasgos es muy rápido (menos de un segundo para 1.000), así que el plan se recalcula cuando hace falta.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from galaxy_generator.config import Config
from galaxy_generator.naming import designation, unique_name
from galaxy_generator.rng import derive_seed, sub_rng, galaxy_seed
from galaxy_generator.traits import TraitSampler


@dataclass
class GalaxyPlan:
    galaxy_id: int      # número final de la galaxia (tras el barajado)
    index: int          # orden de generación (1…N): de él sale la semilla
    seed: int
    traits: dict
    dna: str
    name: str
    designation: str


def _generator(*parts) -> np.random.Generator:
    return np.random.Generator(np.random.PCG64(derive_seed(*parts)))


def plan_collection(cfg: Config, master: int | None = None) -> list[GalaxyPlan]:
    """Plan completo, ordenado por número de galaxia."""
    master = cfg.master_seed if master is None else master
    col = cfg.collection["collection"]
    total, first_id = int(col["total"]), int(col["first_id"])
    sampler = TraitSampler(cfg.traits)
    quotas = cfg.collection["rarity"].get("quotas", {})
    exclude = {trait: set(q["values"]) for trait, q in quotas.items()}

    # 1-2. Sorteo con DNA único.
    seeds = [galaxy_seed(master, index) for index in range(1, total + 1)]
    drawn: list[dict] = []
    seen: set[str] = set()
    for seed in seeds:
        attempt = 0
        while True:
            name = "traits" if attempt == 0 else f"traits:{attempt}"
            traits = sampler.draw(sub_rng(seed, name), exclude=exclude)
            if sampler.dna(traits) not in seen:
                break
            attempt += 1
        seen.add(sampler.dna(traits))
        drawn.append(traits)

    # 3. Cuotas: cada valor va a piezas elegidas al azar (con semilla) entre las que sacaron el valor `from`.
    for trait, quota in quotas.items():
        rng = _generator("quotas", master, trait)
        for value, count in quota["values"].items():
            assigned = 0
            for i in rng.permutation(total):
                if assigned == count:
                    break
                traits = drawn[i]
                if traits.get(trait) != quota["from"]:
                    continue
                candidate = {**traits, trait: value}
                if sampler.violations(candidate) or sampler.dna(candidate) in seen:
                    continue
                seen.discard(sampler.dna(traits))
                seen.add(sampler.dna(candidate))
                drawn[i] = candidate
                assigned += 1
            if assigned < count:
                raise ValueError(f"No hay piezas suficientes para la cuota {trait}={value} ({assigned}/{count})")

    # 4. Nombres propios únicos, en orden de generación.
    catalog = cfg.collection["catalog"]
    blocklist = {n.lower() for n in catalog.get("name_blocklist", [])}
    taken: set[str] = set()
    names = []
    for seed in seeds:
        names.append(unique_name(sub_rng(seed, "name"), taken, blocklist))
        taken.add(names[-1])

    # 5. Barajado: la galaxia generada en la posición i recibe el número first_id + perm[i].
    if cfg.collection.get("shuffle", {}).get("enabled", False):
        perm = _generator("shuffle", cfg.collection["seeds"]["shuffle"]).permutation(total)
    else:
        perm = np.arange(total)

    plan = [
        GalaxyPlan(
            galaxy_id=first_id + int(perm[i]),
            index=i + 1,
            seed=seeds[i],
            traits=drawn[i],
            dna=sampler.dna(drawn[i]),
            name=names[i],
            designation=designation(first_id + int(perm[i]), catalog["designation_format"]),
        )
        for i in range(total)
    ]
    return sorted(plan, key=lambda e: e.galaxy_id)


def find_galaxy(plan: list[GalaxyPlan], galaxy_id: int) -> GalaxyPlan:
    for entry in plan:
        if entry.galaxy_id == galaxy_id:
            return entry
    raise KeyError(f"La galaxia {galaxy_id} no existe en la colección")
