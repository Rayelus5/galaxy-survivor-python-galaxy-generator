"""Fenómenos especiales (rasgo Phenomenon), dibujados con los mismos puntos braille que la galaxia.

Hay tres clases:
- Materia que se suma a la galaxia y toma el color de su paleta: galaxia satélite y cúmulos globulares.
- Luz propia, con su color: supernova, cometa, chorros relativistas, púlsar y anillo de Einstein.
- Anomaly: un fallo del terminal que corrompe la rejilla de puntos ya tramada (también el texto braille).

Los parámetros de cada uno están en visuals.yaml → phenomenon.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from galaxy_generator.color import Palette
from galaxy_generator.geometry import GalaxyParams, make_frame
from galaxy_generator.geometry.merger import component_centers
from galaxy_generator.geometry.spiral import spiral
from galaxy_generator.noise import fbm, smoothstep, warped_fbm
from galaxy_generator.render.braille import BrailleGrid

WHITE = np.ones(3, dtype=np.float32)


@dataclass
class LightLayer:
    t: np.ndarray        # densidad de puntos del fenómeno, en [0, 1]
    color: np.ndarray    # color lineal (HDR) de esos puntos


# ---------- posiciones ----------

def disk_point(p: GalaxyParams, r: float, phi: float) -> tuple[float, float]:
    """Posición en pantalla de un punto del disco de la galaxia (radio en unidades de galaxia)."""
    x, y = r * np.cos(phi), r * np.sin(phi) * p.tilt
    ca, sa = np.cos(p.angle), np.sin(p.angle)
    return p.cx + p.size * (ca * x - sa * y), p.cy + p.size * (sa * x + ca * y)


def core_point(p: GalaxyParams) -> tuple[float, float]:
    """Posición en pantalla del núcleo (en una fusión, el de la galaxia principal)."""
    if p.type == "merger":
        return component_centers(p)[0]
    ox, oy = p.core_offset
    ys = oy * max(p.tilt, 0.65)          # el bulbo se aplana menos que el disco (make_frame)
    ca, sa = np.cos(p.angle), np.sin(p.angle)
    return p.cx + p.size * (ca * ox - sa * ys), p.cy + p.size * (sa * ox + ca * ys)


def _field_point(p: GalaxyParams, distance, rng: np.random.Generator) -> tuple[float, float, float]:
    """Un punto del campo alrededor de la galaxia: (u, v, ángulo)."""
    rho, theta = rng.uniform(*distance), rng.uniform(0, 2 * np.pi)
    return p.cx + rho * np.cos(theta), p.cy + rho * np.sin(theta), theta


def _axes(du, dv, direction: float):
    """Coordenadas a lo largo de una dirección (s) y en perpendicular (n)."""
    c, s = np.cos(direction), np.sin(direction)
    return du * c + dv * s, -du * s + dv * c


def _cross(a, b, length: float, width: float):
    """Cruz de picos de difracción de un punto de grosor."""
    return (np.exp(-3 * np.abs(a) / length) * np.exp(-(b / width) ** 2)
            + np.exp(-3 * np.abs(b) / length) * np.exp(-(a / width) ** 2))


def _compose(parts) -> tuple[np.ndarray, np.ndarray]:
    """Suma componentes (intensidad, color, brillo): densidad de puntos y color HDR de cada punto."""
    t = np.zeros_like(parts[0][0])
    color = np.zeros(t.shape + (3,), dtype=np.float32)
    for intensity, rgb, brightness in parts:
        t = t + intensity
        color += (intensity[..., None] * (np.asarray(rgb, dtype=np.float32) * brightness)).astype(np.float32)
    return np.clip(t, 0.0, 1.0), color


# ---------- materia que se suma a la galaxia ----------

def galaxy_matter(kind: str, u, v, p: GalaxyParams, spec: dict, rng: np.random.Generator, seed: int):
    """Densidad y juventud que se suman a las de la galaxia, o None si el fenómeno no aporta materia."""
    if kind == "satellite_galaxy":
        return _satellite(u, v, p, spec, rng, seed)
    if kind == "globular_cluster":
        return _globular_clusters(u, v, p, spec, rng)
    return None


def _satellite(u, v, p, spec, rng, seed):
    sx, sy, _ = _field_point(p, spec["distance"], rng)
    size = float(rng.uniform(*spec["size"]))
    f = make_frame(u, v, sx, sy, size, float(rng.uniform(0, np.pi)), float(rng.uniform(0.55, 1.0)))
    if rng.random() < spec["spiral_share"]:
        sp = GalaxyParams(type="spiral", size=size, angle=0.0, tilt=1.0, arms=2,
                          pitch=float(rng.uniform(0.3, 0.45)), arm_sharpness=2.5, arm_amp=1.3,
                          interarm=0.25, arm_warp=0.5, dust=0.2, disk_scale=0.35)
        d, young = spiral(f, sp, seed)
    else:
        w = warped_fbm(f.x * 2.2 + 7.0, f.y * 2.2, seed, strength=0.6, octaves=4)
        d = 0.9 * np.exp(-(f.r / 0.5) ** 2) * (0.5 + 0.9 * w)
        young = smoothstep(0.55, 0.8, w) * np.exp(-(f.r / 0.6) ** 2)
    d = (d + 0.9 * np.exp(-(f.r / 0.09) ** 2)) * (1 - smoothstep(0.85, 1.05, f.r))
    return spec["amplitude"] * d, young


def _globular_clusters(u, v, p, spec, rng):
    """Cúmulos densos y esféricos en el halo: el halo es esférico, así que no se proyectan sobre el disco."""
    d = np.zeros_like(u)
    for _ in range(int(rng.integers(spec["count"][0], spec["count"][1] + 1))):
        rho = min(p.size * rng.uniform(*spec["distance"]), 0.84)
        theta = rng.uniform(0, 2 * np.pi)
        rc = rng.uniform(*spec["radius"])
        r = np.hypot(u - p.cx - rho * np.cos(theta), v - p.cy - rho * np.sin(theta))
        d += 2.4 * np.exp(-(r / rc) ** 2) + 0.35 * np.exp(-(r / (3.5 * rc)) ** 2)
    return d, np.zeros_like(d)


# ---------- luz propia ----------

def light_layer(kind: str, u, v, p: GalaxyParams, palette: Palette, spec: dict,
                rng: np.random.Generator, grid: BrailleGrid, seed: int) -> LightLayer | None:
    builders = {
        "supernova": _supernova,
        "comet": _comet,
        "relativistic_jets": _jets,
        "pulsar": _pulsar,
        "einstein_ring": _einstein_ring,
    }
    if kind not in builders:
        return None
    t, color = builders[kind](u, v, p, palette, spec, rng, grid, seed)
    t = np.clip(t * (1 - smoothstep(0.88, 1.0, np.hypot(u, v))), 0.0, 1.0)   # nada toca el borde
    if palette.inverted:
        # Sobre papel, los fenómenos se imprimen con la tinta de acento.
        color = np.broadcast_to(palette.accent, t.shape + (3,))
    return LightLayer(t.astype(np.float32), np.asarray(color, dtype=np.float32))


def _tint(palette: Palette, white: float) -> np.ndarray:
    return palette.accent * (1 - white) + WHITE * white


def _supernova(u, v, p, palette, spec, rng, grid, seed):
    """Una estrella que domina la imagen: núcleo blanco, picos de difracción, halo y cáscara en expansión."""
    sx, sy = grid.snap(*disk_point(p, rng.uniform(*spec["distance"]), rng.uniform(0, 2 * np.pi)))
    du, dv = u - sx, v - sy
    r = np.hypot(du, dv)
    step = grid.uv_step
    length = rng.uniform(*spec["spike_length"])
    diag = _cross((du + dv) / np.sqrt(2), (du - dv) / np.sqrt(2), 0.4 * length, 0.6 * step)
    shell = rng.uniform(*spec["shell_radius"])
    tint = _tint(palette, 0.4)
    return _compose([
        (np.exp(-(r / (1.6 * step)) ** 2), WHITE, spec["brightness"]),
        (0.9 * _cross(du, dv, length, 0.6 * step), tint, 2.2),
        (0.55 * diag, tint, 1.6),
        (0.7 * np.exp(-(r / 0.055) ** 2), tint, 1.2),
        (0.6 * np.exp(-((r - shell) / (0.9 * step)) ** 2), palette.accent, 1.5),
    ])


def _comet(u, v, p, palette, spec, rng, grid, seed):
    """Cometa en primer plano: cabeza brillante, cola de iones recta y cola de polvo curvada."""
    hx, hy, theta = _field_point(p, spec["distance"], rng)
    # La cola corre en tangente al borde: así cruza la imagen sin salirse del lienzo.
    direction = theta + rng.choice([-1, 1]) * (np.pi / 2 + rng.uniform(-0.35, 0.35))
    length = rng.uniform(*spec["length"])
    curve = rng.uniform(0.08, 0.18) * rng.choice([-1, 1])
    du, dv = u - hx, v - hy
    s, n = _axes(du, dv, direction)
    a = np.clip(s / length, 0.0, 1.0)
    behind = s > 0
    ion = np.exp(-(n / (0.005 + 0.022 * a)) ** 2) * (1 - a) ** 0.6 * behind
    dust = np.exp(-((n - curve * length * a ** 2) / (0.012 + 0.09 * a)) ** 2) * (1 - a) ** 0.9 * behind
    r = np.hypot(du, dv)
    return _compose([
        (np.exp(-(r / (1.8 * grid.uv_step)) ** 2), WHITE, 6.0),
        (0.9 * np.exp(-(r / 0.026) ** 2), _tint(palette, 0.5), 1.8),
        (ion, palette.accent, 1.6),
        (0.9 * dust, palette.sample(0.85), 1.3),
    ])


def _jets(u, v, p, palette, spec, rng, grid, seed):
    """Dos chorros que salen del núcleo por el eje menor, con nudos y lóbulos en los extremos."""
    cx, cy = core_point(p)
    direction = p.angle + np.pi / 2 + rng.uniform(-0.35, 0.35)
    length = rng.uniform(*spec["length"])
    lobe_r = rng.uniform(*spec["lobe_radius"])
    knots = rng.uniform(0.15, 0.85, int(rng.integers(3, 6)))
    du, dv = u - cx, v - cy
    s0, n = _axes(du, dv, direction)
    step = grid.uv_step
    lumps = fbm(u * 9.0, v * 9.0, seed, 3)
    beams, lobes, spots = (np.zeros_like(u) for _ in range(3))
    for sign, power in ((1, 1.0), (-1, 0.6)):        # el contrachorro se ve más débil
        s = sign * s0
        a = s / length
        inside = (a > 0.02) & (a < 1.0)
        knot = np.minimum(1.0, 0.55 + sum(0.45 * np.exp(-((a - k) / 0.04) ** 2) for k in knots))
        beams += power * np.exp(-(n / (step * (0.6 + 1.2 * a))) ** 2) * inside * knot * (1 - 0.4 * a)
        end = np.hypot(s - length, n)
        lobes += power * np.exp(-(end / lobe_r) ** 2) * (0.5 + 0.8 * lumps)
        spots += power * np.exp(-(end / (1.5 * step)) ** 2)
    return _compose([
        (beams, _tint(palette, 0.5), 2.6),
        (0.55 * lobes, palette.accent, 1.2),
        (spots, WHITE, 3.5),
    ])


def _pulsar(u, v, p, palette, spec, rng, grid, seed):
    """Estrella de neutrones: dos haces opuestos y pulsos concéntricos."""
    px, py, _ = _field_point(p, spec["distance"], rng)
    px, py = grid.snap(px, py)
    du, dv = u - px, v - py
    r = np.hypot(du, dv)
    step = grid.uv_step
    s0, n = _axes(du, dv, rng.uniform(0, np.pi))
    opening = rng.uniform(0.06, 0.10)
    length = rng.uniform(*spec["beam_length"])
    beams = sum(np.exp(-(n / (opening * s + 0.7 * step)) ** 2) * (s > 0) * np.exp(-2.5 * s / length)
                for s in (s0, -s0))
    spacing = rng.uniform(*spec["ring_spacing"])
    rings = sum(0.8 ** k * np.exp(-((r - spacing * k) / (0.7 * step)) ** 2)
                for k in range(1, int(rng.integers(spec["rings"][0], spec["rings"][1] + 1)) + 1))
    return _compose([
        (np.exp(-(r / (1.5 * step)) ** 2), WHITE, 6.0),
        (beams, _tint(palette, 0.4), 2.6),
        (0.75 * rings, palette.accent, 1.4),
    ])


def _einstein_ring(u, v, p, palette, spec, rng, grid, seed):
    """La luz de una galaxia de fondo, curvada por la masa de esta en un anillo con arcos más brillantes."""
    cx, cy = core_point(p)
    radius = p.size * rng.uniform(*spec["radius"])
    s, n = _axes(u - cx, v - cy, rng.uniform(0, np.pi))
    n = n / rng.uniform(0.85, 1.0)                       # anillo ligeramente elíptico
    rho, angle = np.hypot(s, n), np.arctan2(n, s)
    count = int(rng.integers(spec["arcs"][0], spec["arcs"][1] + 1))
    centers = rng.uniform(0, 2 * np.pi) + 2 * np.pi * np.arange(count) / count + rng.uniform(-0.3, 0.3, count)
    near = sum(np.exp(-(((angle - c + np.pi) % (2 * np.pi) - np.pi) / 0.45) ** 2) for c in centers)
    arcs = 0.35 + 0.65 * np.minimum(near, 1.0)
    width = spec["width"]
    return _compose([
        (np.exp(-((rho - radius) / width) ** 2) * arcs, _tint(palette, 0.35), 2.4),
        (0.25 * np.exp(-((rho - radius) / (3 * width)) ** 2) * arcs, palette.accent, 0.8),
    ])


# ---------- Anomaly ----------

def glitch(on: np.ndarray, color: np.ndarray, radius: np.ndarray, palette: Palette, spec: dict,
           rng: np.random.Generator, dot_radius: float) -> None:
    """El terminal falla: bandas desplazadas, bloques de celdas corruptas y filas sin señal.

    Trabaja sobre la rejilla ya tramada y siempre en celdas braille completas (2×4 puntos),
    así que el texto braille exportado se corrompe igual que la imagen. Modifica los arrays en el sitio.
    """
    ny, nx = on.shape
    rows, cols = ny // 4, nx // 2
    accent = palette.accent if palette.inverted else palette.accent * 2.0 + 0.3

    for _ in range(int(rng.integers(spec["bands"][0], spec["bands"][1] + 1))):
        r0, h = int(rng.integers(0, rows)), int(rng.integers(1, 7))
        shift = 2 * int(rng.integers(3, 30)) * int(rng.choice([-1, 1]))
        band = slice(4 * r0, min(ny, 4 * (r0 + h)))
        for arr in (on, color, radius):
            arr[band] = np.roll(arr[band], shift, axis=1)
        if rng.random() < 0.5:
            color[band] = color[band][..., ::-1]        # canales de color cruzados

    for _ in range(int(rng.integers(spec["blocks"][0], spec["blocks"][1] + 1))):
        r0, c0 = int(rng.integers(0, rows)), int(rng.integers(0, cols))
        h, w = int(rng.integers(1, 4)), int(rng.integers(4, 20))
        ys, xs = slice(4 * r0, 4 * (r0 + h)), slice(2 * c0, 2 * (c0 + w))
        on[ys, xs] = rng.random(on[ys, xs].shape) < 0.6
        color[ys, xs] = accent
        radius[ys, xs] = dot_radius

    for _ in range(int(rng.integers(1, 4))):
        r0 = int(rng.integers(0, rows))
        on[4 * r0:4 * r0 + 4] = False                    # pérdida de señal

    row = int(rng.integers(0, ny))                       # una línea de barrido desincronizada
    line = rng.random(nx) < 0.7
    on[row] |= line
    color[row, line] = accent * 0.6
    radius[row, line] = dot_radius
