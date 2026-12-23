"""Metadatos de las galaxias: un JSON por galaxia (ficha, rasgos, rareza y datos científicos) y el del catálogo."""

from __future__ import annotations

import json
import re
from pathlib import Path

from galaxy_generator.config import Config
from galaxy_generator.plan import GalaxyPlan
from galaxy_generator.rarity import Rarity
from galaxy_generator.science import (format_age, format_coordinates, format_distance, format_stars,
                                      numeric_attributes, sky_coordinates)
from galaxy_generator.traits import TraitSampler


def _galaxy_sentence(traits: dict, phrases: dict) -> str:
    """«A large, tilted barred spiral with two arms and a quasar core, adrift in the deep void.»"""
    adjectives = [phrases["size"][traits["size"]]]
    if "inclination" in traits:
        adjectives.append(phrases["inclination"][traits["inclination"]])
    head = f"{', '.join(adjectives)} {phrases['galaxy_type'][traits['galaxy_type']]}"
    article = "An" if head[0].lower() in "aeiou" else "A"
    features = ([phrases["arms"][traits["arms"]]] if "arms" in traits else []) + [phrases["core"][traits["core"]]]
    return f"{article} {head} with {' and '.join(features)}, {phrases['background'][traits['background']]}."


def description(cfg: Config, entry: GalaxyPlan, science: dict) -> str:
    texts = cfg.descriptions
    phrases = texts["phrases"]
    phenomenon = phrases["phenomenon"][entry.traits.get("phenomenon", "none")]
    ra, dec = sky_coordinates(entry.seed, texts["sky_region"])
    return texts["galaxy_description"].format(
        designation=entry.designation,
        proper_name=entry.name,
        galaxy=_galaxy_sentence(entry.traits, phrases),
        phenomenon=f"{phenomenon} " if phenomenon else "",
        coordinates=format_coordinates(ra, dec),
        distance=format_distance(science["distance_mly"]),
        age=format_age(science["age_gyr"]),
        stars=format_stars(science["star_count_billions"]),
        magnitude=f"{science['apparent_magnitude']:.1f}",
    ).strip()


def galaxy_metadata(cfg: Config, entry: GalaxyPlan, rarity: Rarity) -> dict:
    sampler = TraitSampler(cfg.traits)
    science = numeric_attributes(entry.traits, entry.seed, cfg.traits["numeric"])
    background = cfg.palettes[entry.traits["palette"]].get("background", cfg.render["background_color"])
    tier = next(t["name"] for t in cfg.collection["rarity"]["tiers"] if t["key"] == rarity.tier)
    return {
        "id": entry.galaxy_id,
        "designation": entry.designation,
        "name": entry.name,
        "description": description(cfg, entry, science),
        "image": f"images/{entry.galaxy_id}.{cfg.render['format']}",
        "background_color": background.lstrip("#").upper(),
        "rarity": {"tier": tier, "rank": rarity.rank, "score": round(rarity.score, 3)},
        "traits": {cfg.traits["traits"][key]["label"]: sampler.label(key, entry.traits[key])
                   for key in sampler.order if key in entry.traits},
        "science": science,
    }


def collection_metadata(cfg: Config) -> dict:
    col = cfg.collection["collection"]
    return {
        "name": col["name"],
        "description": cfg.descriptions["collection_description"].strip(),
        "author": col["author"],
        "total": int(col["total"]),
    }


def check_metadata(meta: dict) -> list[str]:
    """Problemas de estructura del JSON de una galaxia (lista vacía si está bien)."""
    problems = [f"falta «{key}» o está vacío"
                for key in ("id", "designation", "name", "description", "image", "rarity", "traits", "science")
                if not meta.get(key)]
    if not re.fullmatch(r"[0-9A-F]{6}", str(meta.get("background_color", ""))):
        problems.append("«background_color» debe ser un color hex de 6 cifras, sin #")
    problems += [f"«{k}» debe ser un texto no vacío" for k, v in meta.get("traits", {}).items()
                 if not isinstance(v, str) or not v]
    problems += [f"«{k}» debe ser un número" for k, v in meta.get("science", {}).items()
                 if not isinstance(v, (int, float))]
    return problems


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
