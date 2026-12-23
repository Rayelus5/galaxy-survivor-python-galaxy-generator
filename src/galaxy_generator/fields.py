"""De los rasgos a los campos: parámetros de la galaxia, densidad, núcleo y color de cada punto."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from galaxy_generator.color import Palette, luminance
from galaxy_generator.geometry import DISK_GEOMETRIES, GalaxyParams, make_frame, merger
from galaxy_generator.noise import smoothstep
from galaxy_generator.rng import sub_rng, sub_seed32

DISK_TYPES = ("spiral", "barred_spiral", "lenticular")


@dataclass
class GalaxyField:
    t: np.ndarray        # densidad tonificada en [0, 1]
    young: np.ndarray    # 0 = población vieja (estrellas rojizas), 1 = joven (azuladas)
    theta: np.ndarray    # ángulo en el disco de la galaxia principal
    radius: np.ndarray   # radio en el disco de la galaxia principal


def build_params(traits: dict, seed: int, visuals: dict, center: tuple[float, float]) -> GalaxyParams:
    rng = sub_rng(seed, "geometry")
    gtype = traits["galaxy_type"]
    size = float(rng.uniform(*visuals["size"][traits["size"]]))
    if "inclination" in traits:
        tilt = float(rng.uniform(*visuals["inclination"][traits["inclination"]]))
    else:
        tilt = float(rng.uniform(*visuals["shape"][gtype]))
    p = GalaxyParams(
        type=gtype,
        size=size * (0.88 if gtype == "dwarf" else 1.0),
        angle=float(rng.uniform(0, np.pi)),
        tilt=tilt,
        cx=center[0],
        cy=center[1],
        arms=int(traits.get("arms", 0) or 0),
        gain=float(visuals["star_density"][traits["star_density"]]["gain"]),
        noise_seed=sub_seed32(seed, "noise"),
        disk_scale=float(rng.uniform(0.33, 0.43)),
        pitch=float(rng.uniform(0.2, 0.42)),
        arm_sharpness=float(rng.uniform(2.2, 4.5)),
        arm_amp=float(rng.uniform(1.1, 1.5)),
        interarm=float(rng.uniform(0.10, 0.20)),
        arm_warp=float(rng.uniform(0.25, 0.6)),
        dust=float(rng.uniform(0.35, 0.6)),
        dust_offset=float(rng.uniform(0.5, 0.9)),
        core_kind=traits["core"],
        core=dict(visuals["core"][traits["core"]]),
        core_scale=float(visuals["core_scale"][gtype]),
        core_dir=float(rng.uniform(0, 2 * np.pi)),
    )
    if gtype == "barred_spiral":
        p.bar_length = float(rng.uniform(0.2, 0.3))
        p.bar_width = float(rng.uniform(0.04, 0.06))
        p.bar_amp = float(rng.uniform(0.7, 1.0))
        p.pitch = float(rng.uniform(0.25, 0.5))
    elif gtype == "elliptical":
        shells = []
        if rng.random() < 0.35:
            shells = [(float(rng.uniform(0.35, 0.8)), float(rng.uniform(0, 2 * np.pi)))
                      for _ in range(int(rng.integers(2, 5)))]
        p.extra = {"amp": float(rng.uniform(2.0, 2.4)), "k": float(rng.uniform(3.6, 4.2)),
                   "exp": float(rng.uniform(0.55, 0.68)), "shells": shells}
    elif gtype == "lenticular":
        p.extra = {"lens_radius": float(rng.uniform(0.25, 0.4)),
                   "ring_amp": float(rng.uniform(0.0, 0.25)), "ring_radius": float(rng.uniform(0.5, 0.65))}
    elif gtype == "ring":
        p.extra = {"radius": float(rng.uniform(0.55, 0.7)), "width": float(rng.uniform(0.05, 0.08)),
                   "amp": float(rng.uniform(1.0, 1.4)), "spokes": int(rng.integers(5, 10)),
                   "spoke_amp": float(rng.uniform(0.04, 0.12))}
        p.core_offset = (float(rng.uniform(-0.08, 0.08)), float(rng.uniform(-0.05, 0.05)))
    elif gtype in ("irregular", "dwarf"):
        knots = [(float(rng.uniform(-0.5, 0.5)), float(rng.uniform(-0.4, 0.4)),
                  float(rng.uniform(0.03, 0.07)), float(rng.uniform(0.3, 0.9)))
                 for _ in range(int(rng.integers(3, 8)))]
        p.extra = {"ox": float(rng.uniform(-50, 50)), "oy": float(rng.uniform(-50, 50)),
                   "env_dx": float(rng.uniform(-0.15, 0.15)), "env_dy": float(rng.uniform(-0.15, 0.15)),
                   "env_radius": float(rng.uniform(0.38, 0.5)), "knots": knots,
                   "kind": "irregular" if (gtype == "irregular" or rng.random() < 0.4) else "spheroidal"}
    elif gtype == "merger":
        p.extra = {
            "a_offset": (-0.24, 0.05), "b_offset": (0.26, -0.07),
            "a_scale": float(rng.uniform(0.58, 0.66)), "b_scale": float(rng.uniform(0.42, 0.52)),
            "a_angle": float(rng.uniform(-0.6, 0.6)), "b_angle": float(rng.uniform(0.8, 2.4)),
            "b_tilt": float(rng.uniform(0.4, 0.9)),
            "a_pitch": float(rng.uniform(0.3, 0.45)), "b_pitch": float(rng.uniform(0.3, 0.5)),
            "b_kind": "elliptical" if rng.random() < 0.35 else "spiral",
            "b_amp": float(rng.uniform(0.8, 1.1)),
            # Cada cola sale por el lado opuesto a la otra galaxia y se curva: forma de S.
            "tail_a_angle": float(np.pi + rng.uniform(-0.5, 0.5)), "tail_sweep": float(rng.uniform(1.2, 1.9)),
            "tail_length": float(rng.uniform(0.6, 0.85)),
            # Brotes estelares: (recorrido 0 = cola A · 1 = cola B · 2 = puente, posición, brillo, radio).
            "bursts": [(int(rng.integers(0, 3)), float(rng.uniform(0.15, 0.85)),
                        float(rng.uniform(0.5, 1.0)), float(rng.uniform(0.012, 0.022)))
                       for _ in range(int(rng.integers(6, 11)))],
        }
    return p


def core_density(f, p: GalaxyParams) -> np.ndarray:
    c = p.core
    amp, rad = c["amplitude"] * p.core_scale, c["radius"]
    x, yb = f.x - p.core_offset[0], f.yb - p.core_offset[1]
    if p.core_kind == "double_nucleus":
        half = c["separation"] / 2
        dx, dy = half * np.cos(p.core_dir), half * np.sin(p.core_dir)
        d = amp * (np.exp(-((x - dx) ** 2 + (yb - dy) ** 2) / rad ** 2)
                   + 0.85 * np.exp(-((x + dx) ** 2 + (yb + dy) ** 2) / rad ** 2))
    else:
        rb = np.hypot(x, yb)
        d = amp * np.exp(-(rb / rad) ** 2) + 0.35 * amp * np.exp(-rb / (rad * 2.5))
    if p.core_kind == "quasar":
        d += c["point"] * np.exp(-(np.hypot(x, yb) / 0.012) ** 2)
    return d


def quasar_spikes(u, v, p: GalaxyParams, dot_step: float) -> np.ndarray:
    """Picos de difracción: cuatro líneas de un punto de grosor que salen del núcleo."""
    du, dv = u - p.cx, v - p.cy
    length = p.core["spikes"] * p.size
    width = dot_step * 0.65
    return 2.0 * (np.exp(-3 * np.abs(du) / length) * np.exp(-(dv / width) ** 2)
                  + np.exp(-3 * np.abs(dv) / length) * np.exp(-(du / width) ** 2))


def galaxy_field(u, v, p: GalaxyParams, density_gain: float, dot_step: float, extra=None) -> GalaxyField:
    """`extra` = (densidad, juventud) de materia añadida por un fenómeno (satélite, cúmulos globulares)."""
    seed = p.noise_seed
    if p.type == "merger":
        d, young, f = merger(u, v, p, seed)
    else:
        f = make_frame(u, v, p.cx, p.cy, p.size, p.angle, p.tilt)
        d, young = DISK_GEOMETRIES[p.type](f, p, seed)
        if p.type in DISK_TYPES and p.tilt < 0.3:
            # Galaxia de canto: carril de polvo oscuro a lo largo del disco.
            lane = np.exp(-(f.ys / (0.03 + 0.04 * p.tilt)) ** 2)
            d *= 1 - 0.75 * lane * (0.4 + 0.6 * smoothstep(0.0, 0.12, np.abs(f.x)))
    d = d + core_density(f, p)
    if extra is not None:
        d = d + extra[0]
        young = young + extra[1]
    if p.core_kind == "quasar":
        d += quasar_spikes(u, v, p, dot_step)
    d *= p.gain
    d *= 1 - smoothstep(0.9, 1.05, np.hypot(u, v))   # nada toca el borde del lienzo
    t = 1 - np.exp(-density_gain * d)
    return GalaxyField(t=t, young=np.clip(young, 0, 1), theta=f.th, radius=f.r)


def galaxy_color(field: GalaxyField, palette: Palette) -> np.ndarray:
    """Color lineal de cada punto de la galaxia (puede superar 1 en el núcleo: brillo HDR)."""
    t = field.t
    if palette.angular:
        hue = field.theta / (2 * np.pi) + field.radius * 0.9
        base = palette.sample_cyclic(hue) * (0.35 + 0.65 * t)[..., None]
        white = (t ** 3 * 0.8)[..., None]
        color = base * (1 - white) + white
    elif palette.inverted:
        color = palette.sample(0.45 + 0.55 * t)      # sobre papel, la tinta tenue tiene que seguir viéndose
    else:
        color = palette.sample(0.12 + 0.88 * t)
    if palette.detail is not None:
        # Color secundario en las regiones de formación estelar y en el halo exterior,
        # con el mismo brillo que el color base.
        w = palette.detail_regions * smoothstep(0.2, 0.6, field.young) * (1 - smoothstep(0.7, 0.9, t))
        w = np.maximum(w, palette.detail_halo * (1 - smoothstep(0.08, 0.4, t)))
        tint = palette.detail * (luminance(color) / luminance(palette.detail))[..., None]
        color = color * (1 - w[..., None]) + tint * w[..., None]
    if not palette.inverted:
        color = color * (1 + 1.5 * smoothstep(0.85, 1.0, t))[..., None]
    return color.astype(np.float32)
