"""Muestras para revisar la estética: imágenes, texto braille, mosaico y prueba de avatar."""

from __future__ import annotations

import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from galaxy_generator.config import Config
from galaxy_generator.pipeline import render_custom, render_entry
from galaxy_generator.plan import plan_collection
from galaxy_generator.traits import TraitSampler

VOID = (5, 6, 10)
TEXT = (217, 222, 232)
DIM = (138, 147, 168)


def _job(job: tuple) -> dict:
    kind, payload, out_dir = job
    cfg = Config()
    start = time.perf_counter()
    if kind == "plan":
        result = render_entry(cfg, payload)
    else:
        galaxy_id, master, fixed = payload
        result = render_custom(cfg, galaxy_id, fixed, master)
    elapsed = time.perf_counter() - start
    out_dir = Path(out_dir)
    path = out_dir / f"{result.galaxy_id:04d}.png"
    result.image.save(path, compress_level=6)
    (out_dir / f"{result.galaxy_id:04d}.txt").write_text(result.braille, encoding="utf-8")
    return {
        "id": result.galaxy_id,
        "seed": result.seed,
        "designation": result.designation,
        "name": result.name,
        "traits": result.traits,
        "file": path.name,
        "seconds": round(elapsed, 2),
    }


def describe(cfg: Config, traits: dict) -> tuple[str, str]:
    """Dos líneas legibles con los rasgos, para el mosaico."""
    s = TraitSampler(cfg.traits)
    gtype = s.label("galaxy_type", traits["galaxy_type"])
    arms = f" · {traits['arms']} arms" if "arms" in traits else ""
    phenomenon = traits.get("phenomenon", "none")
    extra = "" if phenomenon == "none" else f" · {s.label('phenomenon', phenomenon)}"
    line1 = f"{gtype}{arms} · {s.label('palette', traits['palette'])}{extra}"
    line2 = " · ".join(s.label(k, traits[k]) for k in ("size", "inclination", "core", "star_density", "background")
                       if k in traits)
    return line1, line2


def contact_sheet(cfg: Config, items: list[dict], folder: Path, tile: int = 512, cols: int = 4) -> Path:
    """Mosaico con nombre y rasgos. Con muchas piezas, las teselas y los textos se hacen más pequeños."""
    compact = tile < 400
    rows = math.ceil(len(items) / cols)
    pad, label_h = (10, 50) if compact else (16, 70)
    sheet = Image.new("RGB", (cols * tile + (cols + 1) * pad, rows * (tile + label_h) + (rows + 1) * pad), VOID)
    draw = ImageDraw.Draw(sheet)
    title_font = ImageFont.load_default(size=13 if compact else 17)
    small_font = ImageFont.load_default(size=10 if compact else 13)
    for i, item in enumerate(items):
        x = pad + (i % cols) * (tile + pad)
        y = pad + (i // cols) * (tile + label_h + pad)
        with Image.open(folder / item["file"]) as im:
            sheet.paste(im.resize((tile, tile), Image.LANCZOS), (x, y))
        line1, line2 = describe(cfg, item["traits"])
        tag = f" · {item['tag']}" if item.get("tag") else ""
        draw.text((x, y + tile + 6), f"{item['designation']} · {item['name']}{tag}", font=title_font, fill=TEXT)
        if compact:
            draw.text((x, y + tile + 24), line1, font=small_font, fill=DIM)
        else:
            draw.text((x, y + tile + 31), line1, font=small_font, fill=TEXT)
            draw.text((x, y + tile + 49), line2, font=small_font, fill=DIM)
    path = folder / "contact_sheet.png"
    sheet.save(path)
    return path


def avatar_sheet(items: list[dict], folder: Path, sizes=(96, 48), cols: int = 8) -> Path:
    """Prueba de miniatura: cada pieza recortada en círculo a 96 y 48 px."""
    pad = 14
    rows = math.ceil(len(items) / cols)
    row_h = sum(sizes) + pad * 2
    sheet = Image.new("RGB", (cols * (max(sizes) + pad) + pad, rows * row_h + pad), VOID)
    for size in sizes:
        mask = Image.new("L", (size * 4, size * 4), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
        mask = mask.resize((size, size), Image.LANCZOS)
        for i, item in enumerate(items):
            x = pad + (i % cols) * (max(sizes) + pad) + (max(sizes) - size) // 2
            y = pad + (i // cols) * row_h + (0 if size == sizes[0] else sizes[0] + pad)
            with Image.open(folder / item["file"]) as im:
                sheet.paste(im.resize((size, size), Image.LANCZOS), (x, y), mask)
    path = folder / "avatar_check.png"
    sheet.save(path)
    return path


def run_preview(cfg: Config, count: int = 16, seed: int | None = None, showcase: bool = False,
                phenomena: bool = False, rarest: int = 0, workers: int | None = None) -> Path:
    """Muestras fijas (showcase, fenómenos) o galaxias reales del plan de la colección (las primeras N
    o las N más raras)."""
    master = cfg.master_seed if seed is None else seed
    tags: dict[int, str] = {}
    if showcase or phenomena:
        entries = cfg.showcase if showcase else cfg.showcase_phenomena
        folder = cfg.output_dir / "previews" / ("showcase" if showcase else "phenomena")
        defaults = {"phenomenon": "none"} if showcase else {}
        jobs = [("custom", (int(e["id"]), master, {**defaults, **e["traits"]})) for e in entries]
        sampler = TraitSampler(cfg.traits)
        for e in entries:
            for problem in sampler.violations({**defaults, **e["traits"]}):
                print(f"  Aviso en la muestra {e['id']}: {problem}")
    else:
        plan = plan_collection(cfg, master)
        if rarest:
            from galaxy_generator.rarity import score_collection
            rarity = score_collection(cfg, plan)
            tier_names = {t["key"]: t["name"] for t in cfg.collection["rarity"]["tiers"]}
            plan = sorted(plan, key=lambda e: rarity[e.galaxy_id].rank)[:rarest]
            tags = {e.galaxy_id: f"{tier_names[rarity[e.galaxy_id].tier]} #{rarity[e.galaxy_id].rank}" for e in plan}
            folder = cfg.output_dir / "previews" / f"rarest_{master}"
        else:
            plan = plan[:count]
            folder = cfg.output_dir / "previews" / f"seed_{master}"
        jobs = [("plan", entry) for entry in plan]
    folder.mkdir(parents=True, exist_ok=True)

    workers = workers or max(1, min(len(jobs), (os.cpu_count() or 2) - 1))
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        items = list(pool.map(_job, [(*job, str(folder)) for job in jobs]))
    total = time.perf_counter() - start
    for item in items:
        item["tag"] = tags.get(item["id"], "")

    (folder / "index.json").write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    if len(items) > 24:
        contact_sheet(cfg, items, folder, tile=256, cols=10)
    else:
        contact_sheet(cfg, items, folder)
    avatar_sheet(items, folder)
    per_image = sum(i["seconds"] for i in items) / len(items)
    print(f"{len(items)} muestras en {total:.1f} s ({per_image:.2f} s por imagen y proceso, {workers} procesos).")
    print(f"Carpeta: {folder}")
    return folder


def run_sheet(cfg: Config, tile: int = 80, cols: int = 40, order: str = "id") -> Path:
    """Mosaico de toda la colección generada (output/images), por número de galaxia o por rareza."""
    fmt = cfg.render["format"]
    folder = cfg.output_dir / "images"
    plan = plan_collection(cfg)
    if order == "rarity":
        from galaxy_generator.rarity import score_collection
        rarity = score_collection(cfg, plan)
        plan = sorted(plan, key=lambda e: rarity[e.galaxy_id].rank)
    rows = math.ceil(len(plan) / cols)
    sheet = Image.new("RGB", (cols * tile, rows * tile), VOID)
    missing = 0
    for i, entry in enumerate(plan):
        path = folder / f"{entry.galaxy_id}.{fmt}"
        if not path.exists():
            missing += 1
            continue
        with Image.open(path) as im:
            im.draft("RGB", (tile * 2, tile * 2))
            sheet.paste(im.resize((tile, tile), Image.LANCZOS), ((i % cols) * tile, (i // cols) * tile))
    out = cfg.output_dir / "previews" / f"collection_sheet_{order}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"Mosaico: {out}" + (f" (faltan {missing} imágenes)" if missing else ""))
    return out
