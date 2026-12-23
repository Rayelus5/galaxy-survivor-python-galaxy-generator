import hashlib

import numpy as np
import pytest

from galaxy_generator.config import Config
from galaxy_generator.pipeline import render_custom, render_galaxy
from galaxy_generator.render.braille import to_text


@pytest.fixture(scope="module")
def small_cfg():
    # Versión reducida (256 px, 24 columnas) para que los tests sean rápidos.
    return Config().with_render(width=256, height=256, braille={"columns": 24})


def _digest(image) -> str:
    return hashlib.sha256(image.tobytes()).hexdigest()


def test_render_is_deterministic(small_cfg):
    a = render_galaxy(small_cfg, 5)
    b = render_galaxy(small_cfg, 5)
    assert a.traits == b.traits
    assert _digest(a.image) == _digest(b.image)
    assert a.braille == b.braille


def test_different_galaxies_differ(small_cfg):
    assert _digest(render_galaxy(small_cfg, 1).image) != _digest(render_galaxy(small_cfg, 2).image)


def test_image_size_and_content(small_cfg):
    image = render_custom(small_cfg, 3, {"galaxy_type": "spiral", "size": "large", "phenomenon": "none"}).image
    assert image.size == (256, 256)
    pixels = np.asarray(image)
    assert pixels.max() > 120          # hay galaxia
    assert pixels.mean() < 120         # el fondo sigue siendo oscuro


def test_braille_text_shape():
    on = np.zeros((8, 4), dtype=bool)
    on[0, 0] = on[3, 1] = True        # punto 1 de la primera celda y punto 8 de la misma celda
    lines = to_text(on).split("\n")
    assert len(lines) == 2 and len(lines[0]) == 2
    assert lines[0][0] == chr(0x2800 + 0x01 + 0x80)
    assert lines[1] == chr(0x2800) * 2


def test_palette_postfx_overrides_global():
    from galaxy_generator.pipeline import _postfx_for
    base = {"glow": {"enabled": True, "strength": 1.0}, "scanlines": False, "chromatic_aberration": 0}
    merged = _postfx_for(base, {"scanlines": {"period": 2}, "glow": {"strength": 1.3}})
    assert merged["scanlines"] == {"period": 2}
    assert merged["glow"] == {"enabled": True, "strength": 1.3}
    assert base["glow"]["strength"] == 1.0          # la configuración global no se modifica


def test_crt_palette_is_deterministic(small_cfg):
    fixed = {"palette": "amber_crt", "galaxy_type": "spiral"}
    a = render_custom(small_cfg, 8, fixed)
    b = render_custom(small_cfg, 8, fixed)
    assert _digest(a.image) == _digest(b.image)


def test_worley_distances_are_ordered():
    from galaxy_generator.noise import worley
    x, y = np.meshgrid(np.linspace(0, 4, 50), np.linspace(0, 4, 50))
    f1, f2, f3 = worley(x, y, seed=3)
    assert np.all(f1 <= f2) and np.all(f2 <= f3)


@pytest.mark.parametrize("phenomenon", ["supernova", "satellite_galaxy", "globular_cluster", "comet",
                                        "relativistic_jets", "pulsar", "einstein_ring", "anomaly"])
def test_every_phenomenon_renders_deterministically(small_cfg, phenomenon):
    fixed = {"phenomenon": phenomenon, "galaxy_type": "spiral", "palette": "andromeda_blue"}
    if phenomenon == "relativistic_jets":
        fixed["core"] = "quasar"
    a = render_custom(small_cfg, 21, fixed)
    b = render_custom(small_cfg, 21, fixed)
    assert a.traits["phenomenon"] == phenomenon
    assert _digest(a.image) == _digest(b.image) and a.braille == b.braille


def test_phenomenon_changes_the_image(small_cfg):
    base = {"galaxy_type": "elliptical", "palette": "monochrome"}
    plain = render_custom(small_cfg, 30, {**base, "phenomenon": "none"})
    lensed = render_custom(small_cfg, 30, {**base, "phenomenon": "einstein_ring"})
    assert _digest(plain.image) != _digest(lensed.image)
