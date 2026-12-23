"""Carga de la configuración YAML del proyecto."""

from __future__ import annotations

import copy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


class Config:
    """Toda la configuración del proyecto, leída de `config/*.yaml`."""

    def __init__(self, root: Path | str = ROOT):
        self.root = Path(root)
        cfg_dir = self.root / "config"
        self.collection = _load(cfg_dir / "collection.yaml")
        self.traits = _load(cfg_dir / "traits.yaml")
        self.palettes = _load(cfg_dir / "palettes.yaml")["palettes"]
        self.visuals = _load(cfg_dir / "visuals.yaml")
        self.descriptions = _load(cfg_dir / "descriptions.yaml")
        showcase = cfg_dir / "showcase.yaml"
        samples = _load(showcase) if showcase.exists() else {}
        self.showcase = samples.get("showcase", [])
        self.showcase_phenomena = samples.get("phenomena", [])

    @property
    def render(self) -> dict:
        return self.collection["render"]

    @property
    def postfx(self) -> dict:
        return self.collection["postfx"]

    @property
    def master_seed(self) -> int:
        return int(self.collection["seeds"]["master"])

    @property
    def output_dir(self) -> Path:
        return self.root / self.collection["output"]["dir"]

    def with_render(self, **overrides) -> "Config":
        """Copia con parámetros de render cambiados (p. ej. tamaño reducido para tests)."""
        clone = copy.deepcopy(self)
        braille = overrides.pop("braille", {})
        clone.collection["render"].update(overrides)
        clone.collection["render"]["braille"].update(braille)
        return clone
