"""Datos «científicos» de cada galaxia: atributos numéricos y coordenadas ficticias, coherentes con sus rasgos.

No cuentan para la rareza. Salen de su propia sub-semilla, así que no alteran nada del dibujo.
"""

from __future__ import annotations

import math

import numpy as np

from galaxy_generator.rng import sub_rng

MLY_TO_PARSEC = 1e6 / 3.2616
SUN_ABSOLUTE_MAGNITUDE = 4.83
LIGHT_PER_STAR = 0.3        # luminosidad media por estrella, en soles (la mayoría son enanas tenues)


def _log_uniform(rng: np.random.Generator, lo: float, hi: float) -> float:
    return float(math.exp(rng.uniform(math.log(lo), math.log(hi))))


def _round(value: float, decimals: int):
    """Redondeo para mostrar; los valores menores que 1 conservan dos decimales para no quedarse en 0."""
    if decimals == 0:
        return int(round(value))
    return round(value, decimals if value >= 1 else 2)


def numeric_attributes(traits: dict, seed: int, numeric_cfg: dict) -> dict[str, float]:
    """Valores de traits.yaml → numeric, por clave (distance_mly, age_gyr, star_count_billions, apparent_magnitude)."""
    rng = sub_rng(seed, "science")
    d_cfg = numeric_cfg["distance_mly"]
    distance = _log_uniform(rng, *d_cfg["range"])

    a_cfg = numeric_cfg["age_gyr"]
    age = float(rng.uniform(*a_cfg["ranges"][traits[a_cfg["by"]]]))

    s_cfg = numeric_cfg["star_count_billions"]
    star_range = s_cfg["ranges"][traits[s_cfg["by"]]]
    for override in s_cfg.get("overrides", []):
        if all(traits.get(k) == v for k, v in override["when"].items()):
            star_range = override["range"]
    stars = _log_uniform(rng, *star_range)

    # Cuantas más estrellas y más cerca, más brillante (magnitud menor): m = M + 5·log10(d / 10 pc).
    absolute = SUN_ABSOLUTE_MAGNITUDE - 2.5 * math.log10(stars * 1e9 * LIGHT_PER_STAR)
    apparent = absolute + 5 * math.log10(distance * MLY_TO_PARSEC / 10)

    values = {"distance_mly": distance, "age_gyr": age, "star_count_billions": stars, "apparent_magnitude": apparent}
    return {key: _round(value, int(numeric_cfg[key].get("decimals", 1))) for key, value in values.items()}


def sky_coordinates(seed: int, region: dict) -> tuple[float, float]:
    """Ascensión recta (horas) y declinación (grados) dentro de la región ficticia de la nebulosa."""
    rng = sub_rng(seed, "coordinates")
    return float(rng.uniform(*region["ra_hours"])), float(rng.uniform(*region["dec_degrees"]))


def format_coordinates(ra_hours: float, dec_degrees: float) -> str:
    """«RA 14h 22m 07s · Dec +38° 12′ 44″»."""
    total = int(round(ra_hours * 3600))
    h, m, s = total // 3600, total % 3600 // 60, total % 60
    sign = "+" if dec_degrees >= 0 else "−"
    arc = int(round(abs(dec_degrees) * 3600))
    d, am, asec = arc // 3600, arc % 3600 // 60, arc % 60
    return f"RA {h:02d}h {m:02d}m {s:02d}s · Dec {sign}{d:02d}° {am:02d}′ {asec:02d}″"


def format_distance(mly: float) -> str:
    if mly >= 1000:
        return f"{mly / 1000:.1f} billion light-years away"
    return f"{mly:.0f} million light-years away"


def format_age(gyr: float) -> str:
    if gyr < 1:
        return f"{gyr * 1000:.0f} million years old"
    return f"{gyr:.1f} billion years old"


def format_stars(billions: float) -> str:
    if billions < 1:
        return f"{billions * 1000:.0f} million stars"
    return f"{billions:.0f} billion stars" if billions >= 10 else f"{billions:.1f} billion stars"
