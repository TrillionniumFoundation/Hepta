"""Install the selected verification sources beside an isolated package copy."""
from __future__ import annotations

import importlib
import os
from pathlib import Path
import shutil

from hepta.hia_native_helpers import HELPERS

ROOT = Path(__file__).resolve().parents[1]


def copy_verification_package(destination):
    """Preserve actual package-owned source custody in fresh-process controls."""
    package = Path(destination) / "hepta"
    shutil.copytree(ROOT / "hepta", package, ignore=shutil.ignore_patterns("__pycache__"))
    for selector, (module_name, _factory) in HELPERS.items():
        if not os.environ.get(selector):
            continue
        module = importlib.import_module("hepta." + module_name)
        source = Path(module.SOURCE)
        relative = source.relative_to(ROOT)
        if relative.parts[:2] == ("hepta", "_data"):
            relative = Path(*relative.parts[2:])
        target = package / "_data" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    return package
