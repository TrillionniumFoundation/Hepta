"""Verify the machine and backend replay with no native execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF = HERE.parent
COMPILER = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"


def need(yes, name):
    if not yes:
        raise ValueError(name)


def pin(path):
    need(path.is_file() and not path.is_symlink(), str(path))
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def verify(work):
    candidates = runpy.run_path(str(REF / "hia_native_candidates/check_seed.py"))["verify"]
    role = candidates(work / "candidates")
    expected = read(REF / "hia_native_machine_build/original.json")
    expected.update(read(REF / "hia_native_backend_build/original.json"))
    products = work / "products"
    paths = {}
    identities = {}
    units = 0
    tables = 0
    image_bytes = 0
    for owner, items in expected.items():
        directory = products / owner
        ids = {}
        for relative, ref in items.items():
            if "image_path" not in ref:
                continue
            record = directory / relative
            image = record.parent / ref["image_path"]
            name = owner if len(items) == 1 else record.parent.name
            source = name + ".hepta"
            original = ROOT / "examples/hia_bootstrap" / source
            need(pin(original) == pin(work / "inputs" / source), "source " + name)
            need(pin(image) == ref["image_sha256"] and image.stat().st_size == ref["image_bytes"]
                 and pin(record) == ref["manifest_sha256"] and record.stat().st_size == ref["manifest_bytes"],
                 "unit " + name)
            need(read(record) == {"image_sha256": pin(image), "source_sha256": pin(original),
                                  "image_path": image.name, "compiler_sha256": COMPILER, "schema": ref["schema"]},
                 "binding " + name)
            paths[image] = pin(image)
            paths[record] = pin(record)
            ids[name] = relative
            units += 1
            image_bytes += ref["image_bytes"]
        manifest = directory / "manifest.json"
        if len(items) != 1:
            filename = "HIA_" + owner.upper() + "_ABI.json"
            abi = ROOT / "docs" / filename
            ref = items["manifest.json"]
            need(pin(abi) == pin(work / "inputs" / filename), "ABI " + owner)
            need(pin(manifest) == ref["manifest_sha256"] and manifest.stat().st_size == ref["manifest_bytes"]
                 and read(manifest) == {"abi_sha256": pin(abi), "compiler_sha256": COMPILER,
                                        "schema": ref["schema"], "unit_manifests": ids}, "bundle " + owner)
            paths[manifest] = pin(manifest)
            tables += 1
        identities[owner] = pin(manifest)
    files = set(products.rglob("*"))
    need(not products.is_symlink() and not any(p.is_symlink() for p in files)
         and {p for p in files if not p.is_dir()} == set(paths), "inventory")
    need(len(expected) == 7 and units == 74 and tables == 5 and len(paths) == 153, "coverage")
    lines = "".join(f"{paths[p]}  {p.relative_to(products)}\n" for p in sorted(paths, key=str))
    return dict(product_inventory_sha256=sha256(lines.encode()).hexdigest(),
                base_roles=role["roles"], backend_images=units, backend_manifests=units + tables,
                total_images=units + role["roles"], total_manifests=units + tables + role["roles"],
                image_bytes=image_bytes + role["image_bytes"], group_manifests=identities)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    result = verify(args.build)
    if args.compare:
        need(args.build.resolve() != args.compare.resolve() and result == verify(args.compare), "replay")
        for name in ("products", "candidates/roles"):
            for p in (args.build / name).rglob("*"):
                if p.is_file():
                    target = args.compare / p.relative_to(args.build)
                    need(not target.samefile(p) and p.read_bytes() == target.read_bytes(), "second build " + str(p))
    print(json.dumps(result, sort_keys=True, indent=2))
