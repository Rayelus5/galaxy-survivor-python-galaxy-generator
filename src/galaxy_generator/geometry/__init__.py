"""Geometrías de galaxia: cada tipo convierte coordenadas en un campo de densidad."""

from galaxy_generator.geometry.common import Frame, GalaxyParams, make_frame
from galaxy_generator.geometry.elliptical import elliptical, lenticular
from galaxy_generator.geometry.irregular import dwarf, irregular
from galaxy_generator.geometry.merger import merger
from galaxy_generator.geometry.ring import ring
from galaxy_generator.geometry.spiral import barred_spiral, spiral

# Tipos con un solo disco. Las fusiones tienen su propia función (dos galaxias).
DISK_GEOMETRIES = {
    "spiral": spiral,
    "barred_spiral": barred_spiral,
    "elliptical": elliptical,
    "lenticular": lenticular,
    "irregular": irregular,
    "ring": ring,
    "dwarf": dwarf,
}

__all__ = ["DISK_GEOMETRIES", "Frame", "GalaxyParams", "make_frame", "merger"]
