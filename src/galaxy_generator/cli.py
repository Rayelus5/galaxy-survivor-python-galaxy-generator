"""Línea de comandos: python -m galaxy_generator <comando>."""

from __future__ import annotations

import argparse
import sys

from galaxy_generator.config import Config


def main(argv: list[str] | None = None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    parser = argparse.ArgumentParser(prog="galaxy_generator", description="Galaxy Survivor | Python Galaxy Generator.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("preview", help="genera muestras, su mosaico y la prueba de avatar")
    p.add_argument("--count", type=int, default=16, help="número de muestras aleatorias (por defecto 16)")
    p.add_argument("--seed", type=int, default=None, help="semilla de las muestras (por defecto, la maestra)")
    p.add_argument("--showcase", action="store_true", help="usa la selección fija de config/showcase.yaml")
    p.add_argument("--phenomena", action="store_true", help="dos ejemplos de cada fenómeno (config/showcase.yaml)")
    p.add_argument("--rarest", type=int, default=0, metavar="N", help="las N galaxias más raras de la colección")
    p.add_argument("--workers", type=int, default=None, help="procesos en paralelo")

    r = sub.add_parser("render", help="renderiza una galaxia concreta en output/previews/galaxies")
    r.add_argument("--id", type=int, required=True)

    q = sub.add_parser("rarity", help="sortea la colección completa: rareza, niveles e informe de distribución")
    q.add_argument("--simulations", type=int, default=20000, help="sorteos para calcular lo esperado")

    g = sub.add_parser("generate", help="genera la colección (reanudable): imágenes, metadatos y manifest")
    g.add_argument("--ids", default=None, help="solo estas galaxias, p. ej. 1-12,468 (por defecto, todas)")
    g.add_argument("--workers", type=int, default=None, help="procesos en paralelo")
    g.add_argument("--force", action="store_true", help="borra lo generado si la configuración ha cambiado")

    val = sub.add_parser("validate", help="todas las comprobaciones de la colección generada")
    val.add_argument("--samples", type=int, default=None, help="galaxias que se vuelven a dibujar (determinismo)")

    sh = sub.add_parser("sheet", help="mosaico de toda la colección")
    sh.add_argument("--tile", type=int, default=80, help="lado de cada miniatura en px")
    sh.add_argument("--order", choices=["id", "rarity"], default="id", help="por número o por rareza")

    args = parser.parse_args(argv)
    cfg = Config()

    if args.command == "preview":
        from galaxy_generator.preview import run_preview
        run_preview(cfg, count=args.count, seed=args.seed, showcase=args.showcase, phenomena=args.phenomena,
                    rarest=args.rarest, workers=args.workers)
    elif args.command == "render":
        from galaxy_generator.pipeline import render_galaxy
        result = render_galaxy(cfg, args.id)
        folder = cfg.output_dir / "previews" / "galaxies"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{args.id:04d}.png"
        result.image.save(path, compress_level=6)
        print(f"{result.designation} {result.name}")
        for key, value in result.traits.items():
            print(f"  {key}: {value}")
        print(f"Imagen: {path}")
    elif args.command == "rarity":
        from galaxy_generator.reports import run_rarity
        run_rarity(cfg, simulations=args.simulations)
    elif args.command == "generate":
        from galaxy_generator.generate import parse_ids, run_generate
        ids = parse_ids(args.ids) if args.ids else None
        run_generate(cfg, ids=ids, workers=args.workers, force=args.force)
    elif args.command == "validate":
        from galaxy_generator.validate import run_validate
        sys.exit(run_validate(cfg, samples=args.samples))
    elif args.command == "sheet":
        from galaxy_generator.preview import run_sheet
        run_sheet(cfg, tile=args.tile, order=args.order)
