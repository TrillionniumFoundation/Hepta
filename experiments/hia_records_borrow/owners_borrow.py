"""Exercise the candidate on the original flat, ELF and linked owner inventory."""
import argparse
import json
from pathlib import Path
import os
import runpy
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE / "qualification.py"))
require, digest, R = (Q[k] for k in ("require", "digest", "R"))


def run(root, compiler, scripts, build, output):
    require(sys.flags.isolated and sys.dont_write_bytecode and all(p.resolve() == p for p in
            (root, compiler, scripts, build, output)) and all(not output.is_relative_to(p) for p in
            (root, scripts, build, HERE)), "isolated private paths")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    for k, sha in (("owners.py", "36631fdf6913facba366adf52d42bdee62e89b52603e0f0c51e6fe3847e748a2"),
                   ("families.py", "2eba1f5fccf3de5280fd2ab801ab0b41dd500e73efaea9e872a002facc95494f")):
        require(digest((scripts / k).read_bytes()) == sha, "comparison scripts")
    prev = runpy.run_path(str(scripts / "owners.py"))
    family = prev["FAMILY"]
    pinned = prev["pinned"]
    family["source_tree"](root)
    pinned(compiler, family["SEED"])
    candidate = build / "new-2"
    image = build / "flat.bin"
    pinned(candidate, R["CLI"])
    pinned(image, R["FLAT"])
    stock = output / "stock"
    stock.write_bytes(family["cli"](compiler, (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes(), output))
    pinned(stock, prev["STOCK"])
    sys.path.insert(0, str(root))
    from tools import qualify_hia_selfhost as q
    _, snap = q.validated_snapshot()
    require(q._phase_manifest_digest(snap) == family["MANIFEST"], "snapshot")
    roles = json.loads(pinned(root / "docs/evidence/hia-native-f94386a/roles.json", prev["ROLES"]))["cases"]
    require(len(roles) == 62 and sum(len(row["roles"]) for row in roles) == 64, "owner count")
    entries = []
    cases = []
    for row in roles:
        raw = pinned(root / row["path"], row["source_sha256"])
        name = Path(row["path"]).stem
        item = dict(name=name, source=row["source_sha256"], roles=len(row["roles"]))
        with TemporaryDirectory(dir=output) as folder:
            products = []
            for label, pair in (("stock", (compiler, stock)), ("candidate", (candidate, image))):
                result, binaries = prev["product"](q, Path(folder), raw, row["match"], label, pair)
                item[label] = result
                products.extend(binaries)
            if row["match"]:
                require(item["stock"]["flat_sha256"] == row["compiler"]["sha256"] == row["flat"]["sha256"],
                        "reference product")
            if name == "mcp_catalog_wire":
                cases = prev["compare_catalog"](q, output, products)
            entries.append(item)
        if len(entries) % 10 == 0:
            print(len(entries), name, flush=True)
    require(snap == q.source_manifest() and len(cases) == 8 and sum(x["candidate"]["admitted"]
            for x in entries) == 58, "owner drift")
    pinned(candidate, R["CLI"])
    pinned(image, R["FLAT"])
    pinned(compiler, family["SEED"])
    family["source_tree"](root)
    report = dict(schema="hia.records.borrow-owners.v1", commit=family["COMMIT"], tree=family["TREE"],
                  roles=prev["ROLES"], seed=family["SEED"], stock=prev["STOCK"], flat=R["FLAT"],
                  cli=R["CLI"], catalog=cases, products=entries, runner=digest(Path(__file__).read_bytes()))
    (output / "owners.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "scripts", "build", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    run(**vars(p.parse_args()))
