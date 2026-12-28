"""Independently recheck a seed-only replay without launching a compiled file."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXEC = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
FLAT = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
LOG = "5009d7d730b1b7f292c73a5e1213950b769c4cfd0bfb4d8970e5ab8320c50c64"


def need(ok, what):
    if not ok:
        raise ValueError(what)


def pin(path):
    need(path.is_file() and not path.is_symlink(), str(path))
    return sha256(path.read_bytes()).hexdigest()


def verify(work, other=None):
    data = json.loads((HERE / "original.json").read_bytes())
    data["machine-encoding"] = json.loads((HERE / "bswap_reference.json").read_bytes())
    need(len(data) == 54, "role count")
    need(pin(work / "seed") == pin(work / "compiler") == EXEC and pin(work / "flat") == FLAT,
         "compiler drift")
    roles = work / "roles"
    need(not roles.is_symlink() and {p.name for p in roles.iterdir()} == set(data), "role directory")
    rows, paths = [], []
    image_bytes = manifest_bytes = source_bytes = 0
    for i, key in enumerate(sorted(data), 1):
        ref = data[key]
        directory = roles / key
        protocol = ref["protocol"]
        source = ref["source"] + ".hepta"
        origin = ROOT / "examples/hia_bootstrap" / source
        image = directory / (protocol + ".image.bin")
        manifest = directory / "manifest.json"
        need(not directory.is_symlink() and set(directory.iterdir()) == {image, manifest}, "role " + key)
        need(pin(origin) == pin(work / "src" / source), "source " + key)
        need(pin(manifest) == ref["manifest_sha256"] and image.stat().st_size == ref["image_bytes"]
             and pin(image) == ref["image_sha256"], "reference " + key)
        expected = {"schema": "hepta.hia." + protocol + "-native.v" + ref["version"],
                    "image_path": image.name, "image_sha256": pin(image),
                    "source_sha256": pin(origin), "compiler_sha256": FLAT}
        need(json.loads(manifest.read_bytes()) == expected, "manifest " + key)
        if other:
            for path in (image, manifest):
                second = other / key / path.name
                need(pin(second) == pin(path) and path.read_bytes() == second.read_bytes(), "replay " + key)
        rows.append(f"{i} {key}\n")
        paths.extend([image, manifest])
        image_bytes += image.stat().st_size
        source_bytes += origin.stat().st_size
        manifest_bytes += manifest.stat().st_size
    rows.extend(f"{pin(p)}  {p.relative_to(work)}\n" for p in sorted(paths, key=str))
    need(sha256("".join(rows).encode()).hexdigest() == LOG, "changed inventory")
    return dict(roles=len(data), source_bytes=source_bytes, image_bytes=image_bytes,
                manifest_bytes=manifest_bytes, inventory_sha256=LOG, artifact_pairs_compared=54 if other else 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("--compare-roles", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.build, args.compare_roles), indent=2, sort_keys=True))
