"""Huella de generación: resume todo lo que afecta a las imágenes (configuración visual, código y versiones de las
librerías). Si cambia, las imágenes ya generadas no sirven y hay que regenerarlas.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from galaxy_generator.config import Config

# Módulos que no influyen en los píxeles: cambiarlos no obliga a regenerar las imágenes.
NON_PIXEL_MODULES = {
    "__main__.py", "cli.py", "generate.py", "metadata.py", "naming.py",
    "preview.py", "fingerprint.py", "rarity.py", "reports.py", "science.py", "validate.py",
}


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint(cfg: Config) -> str:
    """Huella de todo lo que decide los píxeles. Los textos de los metadatos no cuentan."""
    import numpy
    import PIL
    import scipy

    c = cfg.collection
    relevant = {
        "total": c["collection"]["total"],
        "first_id": c["collection"]["first_id"],
        "seeds": c["seeds"],
        "shuffle": c.get("shuffle", {}),
        "quotas": c["rarity"].get("quotas", {}),
        "render": c["render"],
        "postfx": c["postfx"],
        "traits": cfg.traits,
        "palettes": cfg.palettes,
        "visuals": cfg.visuals,
        "libraries": {"numpy": numpy.__version__, "pillow": PIL.__version__, "scipy": scipy.__version__},
    }
    digest = hashlib.sha256(json.dumps(relevant, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    package = Path(__file__).resolve().parent
    for source in sorted(package.rglob("*.py")):
        if source.parent == package and source.name in NON_PIXEL_MODULES:
            continue
        digest.update(source.relative_to(package).as_posix().encode("utf-8"))
        digest.update(source.read_bytes())
    return digest.hexdigest()
