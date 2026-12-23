"""Rejilla braille: posiciones de los puntos, tramado, rasterizado con antialiasing y exportación a texto.

Cada carácter braille es una celda de 2×4 puntos. Con 192 columnas en 2048 px hay 384×384 puntos,
separados 5,33 px. Los puntos se dibujan directamente (sin fuente), con el borde suavizado.
"""

from __future__ import annotations

from functools import cached_property

import numpy as np

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16

# Bit de cada punto dentro de la celda (fila 0-3, columna 0-1), según el estándar Unicode U+2800.
_BRAILLE_BITS = np.array([[0x01, 0x08], [0x02, 0x10], [0x04, 0x20], [0x40, 0x80]])


class BrailleGrid:
    def __init__(self, width: int, height: int, columns: int):
        self.width, self.height, self.columns = width, height, columns
        self.cell_w = width / columns
        self.cell_h = 2 * self.cell_w
        self.rows = int(height // self.cell_h)
        self.step = self.cell_w / 2                       # separación entre puntos (px)
        self.nx, self.ny = 2 * columns, 4 * self.rows
        self.oy = (height - self.rows * self.cell_h) / 2  # margen vertical si no encaja exacto

    def dot_uv(self) -> tuple[np.ndarray, np.ndarray]:
        """Centros de los puntos en coordenadas de pantalla [-1, 1] (forma ny × nx)."""
        x = (np.arange(self.nx) + 0.5) * self.step
        y = self.oy + (np.arange(self.ny) + 0.5) * self.step
        u = x / self.width * 2 - 1
        v = y / self.height * 2 - 1
        return np.meshgrid(u, v)

    @property
    def uv_step(self) -> float:
        return 2 * self.step / self.width

    def snap(self, u: float, v: float) -> tuple[float, float]:
        """Ajusta un punto de pantalla al centro del punto braille más cercano."""
        i = np.clip(np.floor((u + 1) / 2 * self.width / self.step), 0, self.nx - 1)
        j = np.clip(np.floor(((v + 1) / 2 * self.height - self.oy) / self.step), 0, self.ny - 1)
        return ((i + 0.5) * self.step / self.width * 2 - 1,
                (self.oy + (j + 0.5) * self.step) / self.height * 2 - 1)

    @cached_property
    def pixel_maps(self):
        """Para cada píxel: índice del punto más cercano y distancia a su centro."""
        px = np.arange(self.width) + 0.5
        py = np.arange(self.height) + 0.5
        ix = np.clip(np.floor(px / self.step).astype(np.intp), 0, self.nx - 1)
        dx = px - (ix + 0.5) * self.step
        iy_raw = np.floor((py - self.oy) / self.step)
        valid = (iy_raw >= 0) & (iy_raw < self.ny)
        iy = np.clip(iy_raw.astype(np.intp), 0, self.ny - 1)
        dy = py - self.oy - (iy + 0.5) * self.step
        dist = np.hypot(dx[None, :], dy[:, None]).astype(np.float32)
        return ix, iy, dist, valid

    def coverage(self, radius_px: np.ndarray) -> np.ndarray:
        """Cobertura (0–1) de cada píxel por su punto, con un píxel de borde suavizado."""
        ix, iy, dist, valid = self.pixel_maps
        radius = radius_px[iy[:, None], ix[None, :]]
        cov = np.clip(radius + 0.5 - dist, 0.0, 1.0)
        cov[~valid] = 0.0
        return cov

    def expand(self, per_dot: np.ndarray) -> np.ndarray:
        """Lleva un valor por punto (ny × nx × …) a cada píxel."""
        ix, iy, _, _ = self.pixel_maps
        return per_dot[iy[:, None], ix[None, :]]


def dither(t: np.ndarray, jitter: float, min_density: float, rng: np.random.Generator) -> np.ndarray:
    """Enciende cada punto si su densidad supera un umbral de Bayer 4×4 mezclado con algo de azar."""
    ny, nx = t.shape
    bayer = np.tile(BAYER4, (ny // 4 + 1, nx // 4 + 1))[:ny, :nx]
    threshold = (1 - jitter) * bayer + jitter * rng.random(t.shape)
    return (t > min_density) & (t * 1.1 > threshold)


def to_text(on: np.ndarray) -> str:
    """La imagen como texto braille Unicode: una línea por fila de celdas."""
    ny, nx = on.shape
    cells = on[: ny - ny % 4, : nx - nx % 2].reshape(ny // 4, 4, nx // 2, 2)
    codes = np.einsum("rjci,ji->rc", cells.astype(np.int64), _BRAILLE_BITS)
    return "\n".join("".join(chr(0x2800 + int(c)) for c in row) for row in codes)
