"""Generación de la colección: imágenes, texto braille, metadatos y manifest.

Es reanudable: las imágenes que ya existen no se vuelven a dibujar. Si la configuración visual o el código han
cambiado desde la última vez (huella distinta), se detiene para no mezclar imágenes de versiones distintas.
"""

from __future__ import annotations

import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from galaxy_generator import __version__
from galaxy_generator.config import Config
from galaxy_generator.metadata import check_metadata, collection_metadata, galaxy_metadata, write_json
from galaxy_generator.pipeline import render_entry
from galaxy_generator.plan import GalaxyPlan, plan_collection
from galaxy_generator.fingerprint import file_sha256, fingerprint
from galaxy_generator.rarity import score_collection


def parse_ids(spec: str) -> list[int]:
    """«1-12,468,890» → [1, 2, …, 12, 468, 890]."""
    ids: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = (int(x) for x in part.split("-", 1))
            ids.extend(range(lo, hi + 1))
        elif part:
            ids.append(int(part))
    return ids


def _folders(cfg: Config) -> dict[str, Path]:
    out = cfg.output_dir
    folders = {name: out / name for name in ("images", "braille", "metadata", "reports")}
    for folder in folders.values():
        folder.mkdir(parents=True, exist_ok=True)
    return folders


def _render(job: tuple) -> tuple[int, float]:
    entry, images, braille, fmt = job
    start = time.perf_counter()
    result = render_entry(Config(), entry)
    result.image.save(Path(images) / f"{entry.galaxy_id}.{fmt}", compress_level=6)
    (Path(braille) / f"{entry.galaxy_id}.txt").write_text(result.braille, encoding="utf-8")
    return entry.galaxy_id, time.perf_counter() - start


def run_generate(cfg: Config, ids: list[int] | None = None, workers: int | None = None,
                 force: bool = False) -> None:
    folders = _folders(cfg)
    fmt = cfg.render["format"]
    state_path = folders["reports"] / "generation.json"
    current = fingerprint(cfg)
    if any(folders["images"].glob(f"*.{fmt}")):
        previous = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
        if previous.get("fingerprint") != current:
            if not force:
                raise SystemExit(
                    "La configuración visual o el código han cambiado desde que se generaron las imágenes de "
                    "output/images.\nPara no mezclar versiones, no continúo. Usa --force para borrarlas y "
                    "regenerar desde cero.")
            for name in ("images", "braille", "metadata"):
                for path in folders[name].iterdir():
                    if path.is_file():
                        path.unlink()
            print("Huella distinta: imágenes, texto braille y metadatos anteriores borrados.")
    write_json(state_path, {"fingerprint": current, "engine_version": __version__})

    plan = plan_collection(cfg)
    selected = plan if ids is None else [e for e in plan if e.galaxy_id in set(ids)]
    todo = [e for e in selected if not (folders["images"] / f"{e.galaxy_id}.{fmt}").exists()]
    print(f"{len(selected) - len(todo)} imágenes ya generadas · {len(todo)} por generar")

    if todo:
        workers = workers or max(1, (os.cpu_count() or 2) - 1)
        jobs = [(e, str(folders["images"]), str(folders["braille"]), fmt) for e in todo]
        start, done, step = time.perf_counter(), 0, max(1, len(todo) // 20)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for _ in pool.map(_render, jobs, chunksize=1):
                done += 1
                if done % step == 0 or done == len(todo):
                    elapsed = time.perf_counter() - start
                    left = elapsed / done * (len(todo) - done)
                    print(f"  {done}/{len(todo)} · {elapsed / 60:.1f} min · quedan unos {left / 60:.1f} min")

    write_outputs(cfg, plan)


def write_outputs(cfg: Config, plan: list[GalaxyPlan] | None = None) -> None:
    """Metadatos y manifest de todas las imágenes que existen."""
    folders = _folders(cfg)
    fmt = cfg.render["format"]
    plan = plan or plan_collection(cfg)
    rarity = score_collection(cfg, plan)
    done = [e for e in plan if (folders["images"] / f"{e.galaxy_id}.{fmt}").exists()]

    problems, galaxies = {}, []
    for e in done:
        r = rarity[e.galaxy_id]
        meta = galaxy_metadata(cfg, e, r)
        if issues := check_metadata(meta):
            problems[e.galaxy_id] = issues
        write_json(folders["metadata"] / f"{e.galaxy_id}.json", meta)
        image = folders["images"] / f"{e.galaxy_id}.{fmt}"
        galaxies.append({
            "id": e.galaxy_id, "generation_index": e.index, "seed": e.seed, "dna": e.dna,
            "designation": e.designation, "name": e.name, "traits": e.traits,
            "rarity": {"score": round(r.score, 6), "rank": r.rank, "tier": r.tier},
            "image": {"file": f"images/{image.name}", "sha256": file_sha256(image), "bytes": image.stat().st_size},
            "braille_sha256": file_sha256(folders["braille"] / f"{e.galaxy_id}.txt"),
        })
    write_json(folders["metadata"] / "collection.json", collection_metadata(cfg))
    write_json(folders["reports"] / "manifest.json", {
        "collection": cfg.collection["collection"]["name"],
        "master_seed": cfg.master_seed,
        "shuffle_seed": cfg.collection["seeds"]["shuffle"],
        "fingerprint": fingerprint(cfg),
        "engine_version": __version__,
        "galaxies": galaxies,
    })

    print(f"Metadatos: {len(done)} galaxias + collection.json en {folders['metadata']}")
    if problems:
        print(f"  ¡{len(problems)} JSON con problemas!")
        for number, issues in list(problems.items())[:10]:
            print(f"    #{number}: {'; '.join(issues)}")
    else:
        print("  Todos los JSON pasan la comprobación de estructura.")
