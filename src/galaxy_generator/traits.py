"""Sorteo ponderado de rasgos con requisitos y reglas de compatibilidad (config/traits.yaml)."""

from __future__ import annotations

import hashlib

import numpy as np


def _matches(condition: dict | None, chosen: dict) -> bool:
    """True si cada rasgo de la condición ya está elegido con uno de los valores permitidos."""
    if not condition:
        return True
    return all(chosen.get(key) in allowed for key, allowed in condition.items())


class TraitSampler:
    def __init__(self, traits_cfg: dict):
        self.order: list[str] = traits_cfg["draw_order"]
        self.traits: dict = traits_cfg["traits"]
        self.rules: list[dict] = traits_cfg.get("rules", [])

    def _forced(self, key: str, chosen: dict) -> str | None:
        for rule in self.rules:
            force = rule.get("force")
            if force and key in force["set"] and all(chosen.get(k) == v for k, v in force["when"].items()):
                return force["set"][key]
        return None

    def _forbidden(self, key: str, value: str, chosen: dict) -> bool:
        """Un valor está prohibido si completa todas las condiciones de alguna regla `forbid`."""
        for rule in self.rules:
            forbid = rule.get("forbid")
            if not forbid or key not in forbid or value not in forbid[key]:
                continue
            others = {k: v for k, v in forbid.items() if k != key}
            if all(chosen.get(k) in allowed for k, allowed in others.items()):
                return True
        return False

    def allowed_values(self, key: str, chosen: dict) -> list[str]:
        values = self.traits[key]["values"]
        return [
            v for v, spec in values.items()
            if _matches(spec.get("requires"), chosen) and not self._forbidden(key, v, chosen)
        ]

    def draw(self, rng: np.random.Generator, fixed: dict | None = None,
             exclude: dict | None = None) -> dict[str, str]:
        """Sortea todos los rasgos en el orden de `draw_order`.

        `fixed` fija valores concretos (selecciones de muestra o piezas especiales). Los rasgos fijados
        cuentan para las reglas de los que se sortean, aunque vayan después en el orden.
        `exclude` quita valores del sorteo al azar (los que se reparten por cuota).
        """
        fixed = {k: str(v) for k, v in (fixed or {}).items()}
        exclude = exclude or {}
        chosen: dict[str, str] = {}
        for key in self.order:
            spec = self.traits[key]
            context = {**fixed, **chosen}
            if not _matches(spec.get("requires"), context):
                continue
            if key in fixed:
                value = fixed[key]
                if value not in spec["values"]:
                    raise ValueError(f"Valor desconocido para {key}: {value}")
            elif (forced := self._forced(key, context)) is not None:
                value = forced
            else:
                candidates = [v for v in self.allowed_values(key, context) if v not in exclude.get(key, ())]
                if not candidates:
                    raise ValueError(f"Ningún valor de {key} es compatible con {context}")
                weights = np.array([spec["values"][v]["weight"] for v in candidates], dtype=np.float64)
                value = candidates[int(rng.choice(len(candidates), p=weights / weights.sum()))]
            chosen[key] = value
        return chosen

    def violations(self, chosen: dict) -> list[str]:
        """Lista legible de las reglas que incumple una combinación (para validar valores fijados)."""
        problems = []
        for key, value in chosen.items():
            spec = self.traits[key]
            if not _matches(spec.get("requires"), chosen):
                problems.append(f"{key} no aplica con {spec.get('requires')}")
            if not _matches(spec["values"][value].get("requires"), chosen):
                problems.append(f"{key}={value} requiere {spec['values'][value]['requires']}")
            if self._forbidden(key, value, chosen):
                problems.append(f"{key}={value} está prohibido en esta combinación")
        for rule in self.rules:
            force = rule.get("force")
            if force and all(chosen.get(k) == v for k, v in force["when"].items()):
                for k, v in force["set"].items():
                    if k in chosen and chosen[k] != v:
                        problems.append(f"{k} debería ser {v} cuando {force['when']}")
        return problems

    def label(self, key: str, value: str) -> str:
        return self.traits[key]["values"][value].get("name", value)

    def dna(self, traits: dict) -> str:
        """Huella de la combinación de rasgos: SHA-256 de una cadena canónica en el orden de sorteo."""
        canonical = "|".join(f"{key}={traits[key]}" for key in self.order if key in traits)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
