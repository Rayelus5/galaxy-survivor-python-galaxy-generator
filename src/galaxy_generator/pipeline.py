"""Pipeline de una galaxia: plan (rasgos y semilla) → campos → fenómenos → puntos braille → imagen."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

from galaxy_generator.background import background_field
from galaxy_generator.color import load_palette
from galaxy_generator.config import Config
from galaxy_generator.fields import build_params, galaxy_color, galaxy_field
from galaxy_generator.naming import designation, proper_name
from galaxy_generator.phenomena import galaxy_matter, glitch, light_layer
from galaxy_generator.plan import GalaxyPlan, find_galaxy, plan_collection
from galaxy_generator.render.braille import BrailleGrid, dither, to_text
from galaxy_generator.render.postfx import compose
from galaxy_generator.rng import sub_rng, sub_seed32, galaxy_seed
from galaxy_generator.stars import background_stars, galaxy_stars, glint_centers
from galaxy_generator.traits import TraitSampler


@dataclass
class GalaxyRender:
    galaxy_id: int
    seed: int
    traits: dict
    name: str
    designation: str
    image: Image.Image
    braille: str


def render_galaxy(cfg: Config, galaxy_id: int, master: int | None = None) -> GalaxyRender:
    """Una galaxia de la colección, tal como queda en el plan (DNA único, cuotas, barajado)."""
    return render_entry(cfg, find_galaxy(plan_collection(cfg, master), galaxy_id))


def render_entry(cfg: Config, entry: GalaxyPlan) -> GalaxyRender:
    image, braille = render_traits(cfg, entry.traits, entry.seed)
    return GalaxyRender(entry.galaxy_id, entry.seed, entry.traits, entry.name, entry.designation, image, braille)


def render_custom(cfg: Config, galaxy_id: int, fixed: dict, master: int | None = None) -> GalaxyRender:
    """Una pieza fuera del plan, con rasgos fijados (selecciones de muestra para revisar la estética)."""
    seed = galaxy_seed(cfg.master_seed if master is None else master, galaxy_id)
    traits = TraitSampler(cfg.traits).draw(sub_rng(seed, "traits"), fixed)
    image, braille = render_traits(cfg, traits, seed)
    return GalaxyRender(
        galaxy_id=galaxy_id,
        seed=seed,
        traits=traits,
        name=proper_name(sub_rng(seed, "name")),
        designation=designation(galaxy_id, cfg.collection["catalog"]["designation_format"]),
        image=image,
        braille=braille,
    )


def render_traits(cfg: Config, traits: dict, seed: int) -> tuple[Image.Image, str]:
    render = cfg.render
    bcfg = render["braille"]
    grid = BrailleGrid(render["width"], render["height"], bcfg["columns"])
    u, v = grid.dot_uv()
    palette = load_palette(cfg, traits["palette"])
    visuals = cfg.visuals
    density = visuals["star_density"][traits["star_density"]]
    bg_spec = visuals["background"][traits["background"]]
    phenomenon = traits.get("phenomenon", "none")
    ph_spec = visuals["phenomenon"].get(phenomenon, {})
    ph_rng = sub_rng(seed, "phenomenon")
    ph_seed = sub_seed32(seed, "phenomenon")

    # Qué galaxia es: rasgos → parámetros → campo de densidad (con la materia que añada el fenómeno).
    params = build_params(traits, seed, visuals, center=grid.snap(0.0, 0.0))
    matter = galaxy_matter(phenomenon, u, v, params, ph_spec, ph_rng, ph_seed)
    gal = galaxy_field(u, v, params, render["density_gain"], grid.uv_step, matter)
    t_bg, bg_color = background_field(u, v, traits["background"], bg_spec, palette,
                                      sub_seed32(seed, "background"), sub_rng(seed, "background"))
    light = light_layer(phenomenon, u, v, params, palette, ph_spec, ph_rng, grid, ph_seed)

    # Cómo se dibuja: tramado braille de la densidad combinada.
    t = np.maximum(gal.t, t_bg)
    weight = (gal.t / np.maximum(gal.t + t_bg, 1e-6))[..., None]   # mezcla suave galaxia/fondo
    color = galaxy_color(gal, palette) * weight + bg_color * (1 - weight)
    t_light = np.zeros_like(t) if light is None else light.t
    if light is not None:
        # La luz del fenómeno se impone donde es más intensa que lo que tiene debajo.
        w = (light.t ** 2 / np.maximum(light.t ** 2 + t ** 2, 1e-6))[..., None]
        color = color * (1 - w) + light.color * w
        t = np.maximum(t, light.t)
    # Sobre papel no hay glow que rellene: hacen falta más puntos de tinta para la misma presencia.
    t_dots = t ** 0.7 if palette.inverted else t
    on = dither(t_dots, bcfg["dither_jitter"], bcfg["min_density"], sub_rng(seed, "dither"))

    rng_stars = sub_rng(seed, "stars")
    far = background_stars(t.shape, bg_spec["stars"], palette, rng_stars)
    far.mask &= (gal.t < 0.1) & (t_light < 0.05)     # las estrellas de fondo no tapan la galaxia ni el fenómeno
    near = galaxy_stars(gal.t, gal.young, density["stars"], palette, rng_stars)
    for layer in (far, near):
        on |= layer.mask
        color = np.where(layer.mask[..., None], layer.color, color)

    dot_r = bcfg["dot_radius"] * grid.cell_w
    radius = np.full(t.shape, dot_r, dtype=np.float32)
    big_r = bcfg["glint_radius"] * grid.cell_w
    for row, col, big in glint_centers(gal.t, density["glints"], sub_rng(seed, "glints")):
        reach = 2 if big else 1
        cross = [(0, 0)] + [(d * s, 0) for s in (-1, 1) for d in range(1, reach + 1)] \
                         + [(0, d * s) for s in (-1, 1) for d in range(1, reach + 1)]
        for dy, dx in cross:
            y, x = row + dy, col + dx
            center = dy == 0 and dx == 0
            on[y, x] = True
            radius[y, x] = big_r
            if palette.inverted:
                color[y, x] = palette.accent
            else:
                color[y, x] = (palette.accent * 0.5 + 0.5) * (3.0 if center else 1.2 / max(abs(dx), abs(dy)))

    postfx = _postfx_for(cfg.postfx, palette.postfx)
    if phenomenon == "anomaly":
        color = np.array(color, dtype=np.float32)
        glitch(on, color, radius, palette, ph_spec, ph_rng, dot_r)
        postfx = _postfx_for(postfx, ph_spec.get("postfx", {}))

    dot_color = np.where(on[..., None], color, 0.0).astype(np.float32)
    dot_radius = np.where(on, radius, -1.0).astype(np.float32)
    image = compose(grid, dot_color, dot_radius, palette, postfx, sub_rng(seed, "postfx"))
    return image, to_text(on)


def _postfx_for(base: dict, override: dict) -> dict:
    """Post-procesado global con los ajustes propios de la paleta encima (por ejemplo, el efecto CRT)."""
    merged = {**base, **override}
    if "glow" in override:
        merged["glow"] = {**base["glow"], **override["glow"]}
    return merged
