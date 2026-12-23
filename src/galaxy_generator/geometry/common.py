"""Piezas comunes de la geometría: parámetros de la galaxia y sistema de coordenadas del disco."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class GalaxyParams:
    """Qué galaxia es, en números. Se construye a partir de los rasgos (fields.build_params)."""

    type: str
    size: float                      # radio en pantalla (1 = borde del lienzo)
    angle: float                     # ángulo de posición del eje mayor (rad)
    tilt: float                      # relación de ejes del disco (1 = de frente)
    cx: float = 0.0                  # centro en pantalla, coordenadas [-1, 1]
    cy: float = 0.0
    arms: int = 0
    gain: float = 1.0                # brillo global (rasgo Star Density)
    noise_seed: int = 0
    # disco y brazos
    disk_scale: float = 0.32
    pitch: float = 0.3               # tangente del ángulo de apertura de la espiral
    arm_sharpness: float = 3.0
    arm_amp: float = 1.3
    interarm: float = 0.15
    arm_warp: float = 0.4
    dust: float = 0.5
    dust_offset: float = 0.7
    # barra
    bar_length: float = 0.25
    bar_width: float = 0.05
    bar_amp: float = 0.85
    # núcleo
    core_kind: str = "bright"
    core: dict = field(default_factory=dict)
    core_scale: float = 1.0
    core_dir: float = 0.0            # dirección del segundo núcleo
    core_offset: tuple[float, float] = (0.0, 0.0)
    # parámetros propios de cada tipo
    extra: dict = field(default_factory=dict)


@dataclass
class Frame:
    """Coordenadas de cada punto respecto a la galaxia, en unidades de galaxia (radio visible ≈ 1)."""

    x: np.ndarray    # eje mayor del disco
    y: np.ndarray    # eje menor desproyectado (deshace la inclinación)
    r: np.ndarray
    th: np.ndarray
    yb: np.ndarray   # eje menor para el bulbo, que se aplana mucho menos que el disco
    rb: np.ndarray
    ys: np.ndarray   # eje menor sin desproyectar (carril de polvo en las galaxias de canto)


def make_frame(u, v, cx: float, cy: float, size: float, angle: float, tilt: float,
               bulge_tilt_floor: float = 0.65) -> Frame:
    su = (u - cx) / size
    sv = (v - cy) / size
    ca, sa = np.cos(angle), np.sin(angle)
    xs = ca * su + sa * sv
    ys = -sa * su + ca * sv
    y = ys / tilt
    yb = ys / max(tilt, bulge_tilt_floor)
    return Frame(
        x=xs, y=y, r=np.hypot(xs, y), th=np.arctan2(y, xs),
        yb=yb, rb=np.hypot(xs, yb), ys=ys,
    )


def gaussian_blob(x, y, cx: float, cy: float, radius: float) -> np.ndarray:
    return np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (radius * radius))
