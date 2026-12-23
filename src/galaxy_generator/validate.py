"""Validación de la colección generada.

Cada comprobación devuelve errores (hay que corregirlos) y avisos (hay que revisarlos). El resultado se imprime
y se guarda en output/reports/validation.json. El comando termina con código 1 si hay algún error.
"""

from __future__ import annotations

import json
import random
import time
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from galaxy_generator.config import Config
from galaxy_generator.metadata import check_metadata, galaxy_metadata
from galaxy_generator.pipeline import render_entry
from galaxy_generator.plan import plan_collection
from galaxy_generator.fingerprint import file_sha256, fingerprint
from galaxy_generator.rarity import deviation_flag, expected_counts, score_collection, trait_counts
from galaxy_generator.traits import TraitSampler


class Report:
    def __init__(self):
        self.sections: list[dict] = []

    def section(self, title: str, errors: list[str], warnings: list[str] | None = None, info: str = ""):
        self.sections.append({"title": title, "errors": errors, "warnings": warnings or [], "info": info})

    @property
    def error_count(self) -> int:
        return sum(len(s["errors"]) for s in self.sections)


def _limit(items: list[str], n: int = 8) -> list[str]:
    return items if len(items) <= n else items[:n] + [f"… y {len(items) - n} más"]


def run_validate(cfg: Config, samples: int | None = None) -> int:
    v = cfg.collection.get("validation", {})
    out = cfg.output_dir
    fmt = cfg.render["format"]
    total = int(cfg.collection["collection"]["total"])
    first = int(cfg.collection["collection"]["first_id"])
    ids = list(range(first, first + total))
    report = Report()
    start = time.perf_counter()

    plan = plan_collection(cfg)
    by_id = {e.galaxy_id: e for e in plan}
    rarity = score_collection(cfg, plan)
    sampler = TraitSampler(cfg.traits)

    # 1. Archivos completos y numeración sin huecos.
    errors = []
    for folder, ext in (("images", fmt), ("braille", "txt"), ("metadata", "json")):
        present = {int(p.stem) for p in (out / folder).glob(f"*.{ext}") if p.stem.isdigit()}
        missing = sorted(set(ids) - present)
        extra = sorted(present - set(ids))
        if missing:
            errors.append(f"{folder}: faltan {len(missing)} (p. ej. {missing[:5]})")
        if extra:
            errors.append(f"{folder}: sobran {len(extra)} (p. ej. {extra[:5]})")
    report.section("Archivos y numeración", errors, info=f"{total} galaxias, del {ids[0]} al {ids[-1]}")
    complete = not errors

    # 2. La versión de las imágenes es la de la configuración y el código actuales.
    state = out / "reports" / "generation.json"
    current = fingerprint(cfg)
    saved = json.loads(state.read_text(encoding="utf-8")).get("fingerprint") if state.exists() else None
    report.section("Huella de generación",
                   [] if saved == current else ["las imágenes se generaron con otra configuración o código: "
                                                "regenera con generate --force"])

    # 3. Metadatos: estructura y coherencia con el plan.
    errors = []
    for galaxy_id in ids:
        path = out / "metadata" / f"{galaxy_id}.json"
        if not path.exists():
            continue
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"#{galaxy_id}: JSON no válido ({exc})")
            continue
        errors.extend(f"#{galaxy_id}: {p}" for p in check_metadata(meta))
        expected = galaxy_metadata(cfg, by_id[galaxy_id], rarity[galaxy_id])
        if meta != expected:
            errors.append(f"#{galaxy_id}: no coincide con el plan actual (vuelve a ejecutar generate)")
    report.section("Metadatos", _limit(errors))

    # 4. DNA únicos y reglas.
    dnas = Counter(e.dna for e in plan)
    duplicated = [d for d, n in dnas.items() if n > 1]
    violations = [f"#{e.galaxy_id}: {'; '.join(p)}" for e in plan if (p := sampler.violations(e.traits))]
    report.section("DNA y reglas", [f"{len(duplicated)} DNA repetidos"] * bool(duplicated) + _limit(violations))

    # 5. Distribución dentro de la tolerancia.
    counts = trait_counts(cfg, plan)
    expected = expected_counts(cfg)
    tolerance = float(cfg.collection["rarity"]["tolerance"])
    warnings = [f"{key} = {value}: {counts[key][value]} (esperado: unos {exp:.0f})"
                for key, values in expected.items() for value, exp in values.items()
                if deviation_flag(counts[key][value], exp, total, tolerance)]
    report.section("Distribución de rasgos", [], warnings)

    if not complete:
        report.section("Imágenes", ["la colección está incompleta: ejecuta generate antes de validar las imágenes"])
        return _finish(cfg, report, start)

    # 6. Imágenes: formato, tamaño, histograma de luminancia y casi-duplicados.
    errors, warnings = [], []
    max_mb = float(v.get("max_image_mb", 10))
    hashes, sizes, perceptual = [], [], {}
    for galaxy_id in ids:
        path = out / "images" / f"{galaxy_id}.{fmt}"
        sizes.append(path.stat().st_size)
        with Image.open(path) as im:
            if im.format != fmt.upper() or im.size != (cfg.render["width"], cfg.render["height"]) or im.mode != "RGB":
                errors.append(f"#{galaxy_id}: {im.format} {im.size} {im.mode} (se esperaba {fmt.upper()} "
                              f"{cfg.render['width']}×{cfg.render['height']} RGB)")
            small = np.asarray(im.resize((256, 256), Image.BILINEAR), dtype=np.float32) / 255
        luma = small @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        lit = float((luma > 0.08).mean())
        burnt = float((luma > 0.98).mean())
        if lit < float(v.get("min_lit_fraction", 0.01)):
            warnings.append(f"#{galaxy_id}: casi vacía ({lit:.1%} de píxeles con luz)")
        if burnt > float(v.get("max_burnt_fraction", 0.03)):
            warnings.append(f"#{galaxy_id}: quemada ({burnt:.1%} de píxeles al blanco)")
        if path.stat().st_size > max_mb * 1e6:
            warnings.append(f"#{galaxy_id}: {path.stat().st_size / 1e6:.1f} MB (más de {max_mb:g} MB)")
        gray = np.asarray(Image.fromarray((luma * 255).astype(np.uint8)).resize((17, 16), Image.BILINEAR),
                          dtype=np.int16)
        perceptual[galaxy_id] = (gray[:, 1:] > gray[:, :-1]).ravel()        # dHash de 256 bits
        hashes.append(file_sha256(path))
    keys = list(perceptual)
    bits = np.array([perceptual[k] for k in keys])
    threshold = int(v.get("near_duplicate_bits", 12))
    near = []
    for i in range(len(keys)):
        distance = (bits[i + 1:] != bits[i]).sum(axis=1)
        near.extend(f"#{keys[i]} y #{keys[i + 1 + j]} ({int(distance[j])} bits)" for j in np.flatnonzero(distance <= threshold))
    if near:
        warnings.append(f"{len(near)} parejas visualmente muy parecidas (dHash ≤ {threshold} de 256 bits): "
                        + ", ".join(near[:6]))
    report.section("Imágenes", _limit(errors), _limit(warnings, 12),
                   info=f"{sum(sizes) / 1e9:.2f} GB en total · {np.mean(sizes) / 1e6:.1f} MB de media · "
                        f"máximo {max(sizes) / 1e6:.1f} MB")

    # 7. El manifest coincide con los archivos.
    errors = []
    manifest_path = out / "reports" / "manifest.json"
    if not manifest_path.exists():
        errors.append("falta manifest.json: ejecuta generate")
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        listed = {g["id"]: g["image"]["sha256"] for g in manifest["galaxies"]}
        bad = [i for i, h in zip(ids, hashes) if listed.get(i) != h]
        if bad:
            errors.append(f"{len(bad)} imágenes no coinciden con el manifest (p. ej. {bad[:5]})")
    report.section("Manifest", errors)

    # 8. Determinismo: se vuelven a dibujar galaxias al azar y se comparan con lo guardado.
    count = samples if samples is not None else int(v.get("determinism_samples", 5))
    chosen = sorted(random.SystemRandom().sample(ids, min(count, len(ids))))
    errors = []
    for galaxy_id in chosen:
        image = render_entry(cfg, by_id[galaxy_id]).image
        path = out / "reports" / f"_determinism_{galaxy_id}.{fmt}"
        image.save(path, compress_level=6)
        if file_sha256(path) != hashes[ids.index(galaxy_id)]:
            errors.append(f"#{galaxy_id}: el render no coincide byte a byte con la imagen guardada")
        path.unlink()
    report.section("Determinismo", errors, info=f"galaxias comprobadas: {', '.join(map(str, chosen))}")

    return _finish(cfg, report, start)


def _finish(cfg: Config, report: Report, start: float) -> int:
    path = cfg.output_dir / "reports" / "validation.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"errors": report.error_count, "sections": report.sections},
                               indent=2, ensure_ascii=False), encoding="utf-8")
    for s in report.sections:
        status = "ERROR" if s["errors"] else ("AVISO" if s["warnings"] else "OK")
        print(f"[{status:5}] {s['title']}" + (f" · {s['info']}" if s["info"] else ""))
        for line in s["errors"]:
            print(f"        ✗ {line}")
        for line in s["warnings"]:
            print(f"        ! {line}")
    print(f"\n{report.error_count} errores · {time.perf_counter() - start:.0f} s · informe en {path}")
    return 1 if report.error_count else 0
