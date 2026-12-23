"""Color: conversiones sRGB / lineal / OKLab, paletas con tabla de consulta y color de cuerpo negro.

Todo el render trabaja en RGB lineal; solo se codifica a sRGB al final.
"""

from __future__ import annotations

import numpy as np

LUT_SIZE = 1024

_M1 = np.array([
    [0.4122214708, 0.5363325363, 0.0514459929],
    [0.2119034982, 0.6806995451, 0.1073969566],
    [0.0883024619, 0.2817188376, 0.6299787005],
])
_M2 = np.array([
    [0.2104542553, 0.7936177850, -0.0040720468],
    [1.9779984951, -2.4285922050, 0.4505937099],
    [0.0259040371, 0.7827717662, -0.8086757660],
])
_M2_INV = np.array([
    [1.0, 0.3963377774, 0.2158037573],
    [1.0, -0.1055613458, -0.0638541728],
    [1.0, -0.0894841775, -1.2914855480],
])
_M1_INV = np.array([
    [4.0767416621, -3.3077115913, 0.2309699292],
    [-1.2684380046, 2.6097574011, -0.3413193965],
    [-0.0041960863, -0.7034186147, 1.7076147010],
])


def hex_to_srgb(code: str) -> np.ndarray:
    code = code.lstrip("#")
    return np.array([int(code[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0


def srgb_to_linear(c):
    c = np.asarray(c)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def hex_to_linear(code: str) -> np.ndarray:
    return srgb_to_linear(hex_to_srgb(code)).astype(np.float32)


def linear_to_oklab(rgb: np.ndarray) -> np.ndarray:
    return np.cbrt(rgb @ _M1.T) @ _M2.T


def oklab_to_linear(lab: np.ndarray) -> np.ndarray:
    return ((lab @ _M2_INV.T) ** 3) @ _M1_INV.T


def gradient_lut(stops_linear: list[np.ndarray], cyclic: bool = False, size: int = LUT_SIZE) -> np.ndarray:
    """Gradiente interpolado en OKLab (perceptualmente uniforme) y devuelto en RGB lineal."""
    labs = linear_to_oklab(np.array(stops_linear, dtype=np.float64))
    if cyclic:
        labs = np.vstack([labs, labs[:1]])
    n = len(labs) - 1
    x = np.linspace(0.0, 1.0, size) * n
    i = np.minimum(np.floor(x).astype(np.intp), n - 1)
    f = (x - i)[:, None]
    lab = labs[i] * (1 - f) + labs[i + 1] * f
    return np.clip(oklab_to_linear(lab), 0.0, None).astype(np.float32)


class Palette:
    def __init__(self, key: str, spec: dict, default_background: str, default_blackbody_mix: float):
        self.key = key
        self.mode = spec.get("mode", "normal")
        self.inverted = self.mode == "inverted"
        self.angular = self.mode == "angular"
        stops = [srgb_to_linear(hex_to_srgb(h)) for h in spec["stops"]]
        self.lut = gradient_lut(stops)
        self.lut_cyclic = gradient_lut(stops, cyclic=True)
        self.accent = hex_to_linear(spec["accent"])
        self.background = hex_to_linear(spec.get("background", default_background))
        self.blackbody_mix = float(spec.get("blackbody_mix", default_blackbody_mix))
        detail = spec.get("detail")
        self.detail = hex_to_linear(detail["color"]) if detail else None
        self.detail_regions = float(detail.get("regions", 0.0)) if detail else 0.0
        self.detail_halo = float(detail.get("halo", 0.0)) if detail else 0.0
        self.detail_stars = float(detail.get("stars", 0.0)) if detail else 0.0
        self.postfx = dict(spec.get("postfx", {}))

    def sample(self, x) -> np.ndarray:
        """Color del gradiente en x ∈ [0, 1] (densidad baja → alta)."""
        idx = np.rint(np.clip(x, 0.0, 1.0) * (LUT_SIZE - 1)).astype(np.intp)
        return self.lut[idx]

    def sample_cyclic(self, x) -> np.ndarray:
        """Color del gradiente cerrado en bucle (para la paleta angular)."""
        idx = np.rint(np.mod(x, 1.0) * (LUT_SIZE - 1)).astype(np.intp)
        return self.lut_cyclic[idx]


def luminance(rgb: np.ndarray) -> np.ndarray:
    """Luminancia relativa de un color lineal."""
    return rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def load_palette(cfg, key: str) -> Palette:
    render = cfg.render
    return Palette(key, cfg.palettes[key], render["background_color"], render.get("blackbody_mix", 0.3))


def blackbody_linear(temperature) -> np.ndarray:
    """Color aproximado de un cuerpo negro (aproximación de Tanner Helland), normalizado a su canal máximo."""
    t = np.asarray(temperature, dtype=np.float64) / 100.0
    r = np.where(t <= 66, 255.0, 329.698727446 * np.power(np.maximum(t - 60, 1e-6), -0.1332047592))
    g = np.where(
        t <= 66,
        99.4708025861 * np.log(t) - 161.1195681661,
        288.1221695283 * np.power(np.maximum(t - 60, 1e-6), -0.0755148492),
    )
    b = np.where(
        t >= 66, 255.0,
        np.where(t <= 19, 0.0, 138.5177312231 * np.log(np.maximum(t - 10, 1e-6)) - 305.0447927307),
    )
    rgb = np.clip(np.stack([r, g, b], axis=-1), 0, 255) / 255.0
    lin = srgb_to_linear(rgb)
    return (lin / np.maximum(lin.max(axis=-1, keepdims=True), 1e-6)).astype(np.float32)
