"""The only shared dependency is the adjacent immutable comparison package."""

import hashlib
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "v5-native-compare"
if (
    hashlib.sha256((OLD / "compare.py").read_bytes()).hexdigest()
    != "cad8ba48449614f694a15d5d1b0fbf9cbef58ad301fe254fa16ede87cdc30d3e"
):
    raise ValueError("v5-native-compare/compare.py")
spec = importlib.util.spec_from_file_location("previous", OLD / "compare.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
sha, guard, dump = old.sha, old.guard, old.dump
old_files = old.frozen()
old_maps = old.mappings(old_files)
sources = {}
for case, checksum in (
    ("FLOW", "49a119e1be8502c6f346d5c61dbaa6cab3adba2280a18d8fdbc24c25267eacb7"),
    ("LOOP", "7cbf6428bc78e22e2fc2ff649772d8017298ede479ff9f6c6eec2b4e8cbbb8ef"),
    ("FOLD4", "e9c1f49517fed8510f81880cd986225030e892f4e9fd6c9bf8b905bc828da6da"),
):
    sources[case] = (ROOT / f"cases/{case}.hepta").read_bytes()
    guard(sha(sources[case]) == checksum, "fixed rewrite")


MANIFEST = "5cd58f8970a807ebf77749b716a6b9f6e8b768af32f01a860cc3cb153ef4ce2d"


def inputs():
    manifest = (ROOT / "INPUTS.sha256").read_bytes()
    guard(sha(manifest) == MANIFEST, "inputs inventory")
    files = old_files.copy()
    for line in manifest.decode().splitlines():
        value, name = line.split("  ")
        p = ROOT / name
        guard(p.resolve() == p and p.is_file(), "source file")
        blob = p.read_bytes()
        guard(sha(blob) == value, "source digest")
        files[name] = blob
    return files
