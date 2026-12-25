"""Recheck all 62 module conversions in parallel and compare three ELF files.

This is a read-only experiment, independent of the serial admission authority.
The parent verifies the original manifest, lineage and package identities.
Each task has its own process and fresh G3. No cached verdicts are trusted.
"""
from concurrent.futures import ThreadPoolExecutor
import subprocess
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def load_package(root, output, manifest, pin):
    sys.path.insert(0, str(root))
    import runpy
    # This script has its own package-source-map. Use the original script
    # entry, which loads the separately checked admission module itself.
    entry = root / "experiments/hia_current_mcp_package/run_current_mcp_package.py"
    entry_hash = "4c50cbfd36659a9f878fd22fb13b599fb878946b1b971a566f69e56ae7f94f92"
    require(sha256(entry.read_bytes()).hexdigest() == entry_hash, "package entry before")
    admission_module = runpy.run_path(str(entry))["admission_module"]
    require(sha256(entry.read_bytes()).hexdigest() == entry_hash, "package entry after")
    p = admission_module()
    a, b = p.current(), p.bridge()
    a.bootstrap(root, output)
    raw = Path(manifest).read_bytes()
    require(sha256(raw).hexdigest() == pin, "input identity")
    data = p.native().document(raw)
    p.validate_manifest(data, root, p.catalog(root).ROLE_PATHS)
    return p, a, b, data


def worker():
    manifest, pin, output, index = sys.argv[1:]
    root = Path.cwd().resolve()
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    p, a, b, data = load_package(root, output, manifest, pin)
    base, gen, packer = (data[k] for k in ("baseline", "generations", "slot_packer"))
    context = a.CurrentG3(root, Path(base["folder"]), base["report_sha256"],
                          Path(gen["folder"]), gen["report_sha256"], output)
    name = sorted(data["consumers"])[int(index)]
    row = data["consumers"][name]
    image, metadata, captures = b.admit_bridge(context, Path(row["bridge_folder"]),
        row["bridge_report_sha256"], Path(row["consumer_folder"]), row["consumer_report_sha256"],
        Path(packer["folder"]), packer["report_sha256"])
    for item in captures:
        item.recheck()
    require(digest(image) == metadata["image_sha256"]
            and digest((root / name).read_bytes()) == metadata["source_sha256"] == row["source_sha256"]
            and metadata["object_report_sha256"] == data["object"]["report_sha256"]
            and metadata["classic_entry_offset"] == 0 and 0 < len(image) <= a.LIMIT, name)
    (output / "role.bin").write_bytes(image)
    (output / "origin.json").write_text(json.dumps(metadata, sort_keys=True, allow_nan=False))


def compare():
    manifest, pin, package, identity, output, parallelism = sys.argv[1:]
    package, output, root = Path(package).resolve(strict=True), Path(output).resolve(), Path.cwd().resolve()
    revision = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
    jobs = int(parallelism)
    require(1 <= jobs <= 8 and all(x != output and x not in output.parents
            for x in (root, package.parent)), "parallel test needs external paths")
    output.mkdir(mode=0o700, exist_ok=False)
    script = Path(__file__).resolve()
    driver = digest(script.read_bytes())

    def check():
        require(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == revision
                and not subprocess.check_output(["git", "status", "--porcelain"])
                and digest(script.read_bytes()) == driver, "source drift")
        raw = (package / "package.json").read_bytes()
        require(digest(raw) == identity and digest(Path(manifest).read_bytes()) == pin, "input drift")
        report = json.loads(raw)
        lineage = (package / "lineage.json").read_bytes()
        require(report["manifest_sha256"] == pin and digest(lineage) == report["lineage_sha256"],
                "original lineage")
        return report, json.loads(lineage)

    worker_env = {key: os.environ[key] for key in ("PATH", "HOME", "TMPDIR", "LANG")}
    report, lineage = check()
    p, a, b, data = load_package(root, output, manifest, pin)
    paths = sorted(data["consumers"])
    require(len(paths) == 62 and sorted(lineage["sources"]) == paths, "role inventory")

    def one(i):
        folder = output / f"role-{i}"
        with (output / f"role-{i}.log").open("xb") as log:
            subprocess.run([sys.executable, "-I", "-B", str(script), manifest, pin, str(folder), str(i)],
                           env=worker_env, check=True, timeout=300, stdout=log, stderr=subprocess.STDOUT)
        name = paths[i]
        image = (folder / "role.bin").read_bytes()
        source = (root / name).read_bytes()
        record = {"source_bytes": len(source), "image_bytes": len(image),
                  "source_sha256": digest(source), "image_sha256": digest(image),
                  "origin": json.loads((folder / "origin.json").read_bytes())}
        require(record == lineage["sources"][name], "lineage mismatch " + name)
        print(i, digest(image), flush=True)
        return name, image

    start = time.monotonic_ns()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        images = dict(pool.map(one, range(len(paths))))
    wall = time.monotonic_ns() - start
    require(sorted(images) == paths, "missing worker")
    families = p.families(root)
    rebuilt = {}
    for name in ("bridge", "audit", "service"):
        spec = families[name]
        parts = {role: images[path] for role, path in spec["paths"].items()}
        if name == "service":
            parts.update(rebuilt)
        _, result = p.composition(spec, parts)
        product = report["products"][name]
        require(result == (package / p.PRODUCT_FILES[name]).read_bytes()
                and digest(result) == product["sha256"]
                and digest(images[spec["packer_source"]]) == product["packer_image_sha256"], name)
        rebuilt[name] = result
    require(check() == (report, lineage), "final drift")
    facts = {"driver_sha256": driver, "hepta": revision, "manifest_sha256": pin,
             "package_report_sha256": identity, "lineage_sha256": report["lineage_sha256"],
             "concurrency": jobs, "worker_wall_ns": wall, "complete_admission": False,
             "packer_executed": False, "production_activated": False,
             "modules": {k: digest(v) for k, v in images.items()},
             "products": {k: digest(v) for k, v in rebuilt.items()}}
    result = output / "modules.json"
    result.write_text(json.dumps(facts, indent=2, sort_keys=True) + "\n")
    print("all", len(paths), wall, digest(result.read_bytes()), flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode, "use -I -B")
    if len(sys.argv) == 5:
        worker()
    else:
        compare()
