"""Author the six native Core value publications.

The release compiles the complete HIA comparison, integer and sequence owners.
ABI data is published under new names; no eight-field CPython companion
manifest, host-source archive, object-layout shim or selection module is read.
The enclosing native release binds every source, image and ABI byte.
"""
from pathlib import Path
import argparse
from tools.generate_hia_release_stage_recipes import Recipe

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = "examples/hia_bootstrap/release_stage_core_companions.hiastd"
FAMILIES = ("compare", "integer", "unpack")
OUTPUTS = tuple(name for family in FAMILIES
                for name in ("core-" + family + "-abi.json",
                             "core-" + family + ".image.bin"))


def recipe():
    r = Recipe()
    names = {"core_" + family + ".hepta":
             "examples/hia_bootstrap/core_" + family + ".hepta"
             for family in FAMILIES}
    sources, images = r.compile(names)
    for family in FAMILIES:
        source = "examples/hia_bootstrap/core_" + family + ".hepta"
        # Reopen the exact source after native compilation. The ordinary
        # capture/compile/result policies own digest and compiler admission.
        r.node(8, (sources["core_" + family + ".hepta"], r.source(source)))
        abi = r.source("hepta/hia_core_" + family + "_abi.json")
        r.publish("core-" + family + "-abi.json", abi)
        r.publish("core-" + family + ".image.bin",
                  images["core_" + family + ".hepta"])
    if tuple(r.published) != OUTPUTS:
        raise ValueError("native Core value publication inventory differs")
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw = recipe().binary()
    path = ROOT / SOURCE_PATH
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit("native Core value release DAG differs")
    else:
        path.write_bytes(raw)
    print(SOURCE_PATH, len(raw))


if __name__ == "__main__":
    main()
