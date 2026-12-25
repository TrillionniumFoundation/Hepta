"""Re-admit all original physical MCP package evidence in a separate process."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def main():
    os.umask(0o077)
    root = Path.cwd().resolve()
    folder, pin, manifest_sha, output = sys.argv[1:]
    folder = Path(folder).resolve(strict=True)
    manifest = folder / "inputs.json"
    output = Path(output).resolve()
    revision = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
    require(sys.flags.isolated and sys.dont_write_bytecode and root not in output.parents
            and root != output and folder not in output.parents and output != folder, "fresh external output")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() == revision
            and not subprocess.check_output(["git", "status", "--porcelain"]), "source drift")
    output.mkdir(mode=0o700, exist_ok=False)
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
    a = p.current()
    a.bootstrap(root, output)
    raw = manifest.read_bytes()
    require(digest(raw) == manifest_sha, "original input hash")
    data = p.native().document(raw)
    p.validate_manifest(data, root, p.catalog(root).ROLE_PATHS)
    base, gen = data["baseline"], data["generations"]
    context = a.CurrentG3(root, Path(base["folder"]), base["report_sha256"],
                          Path(gen["folder"]), gen["report_sha256"], output)
    images, facts, retained = p.admit_package(context, folder / "package", pin, manifest, manifest_sha)
    original = (folder / "package/package.json").read_bytes()
    report = json.loads(original)
    require(digest(original) == pin and report["status"] == p.STATUS and report["roles"] == 64
            and report["unique_sources"] == 62 and set(images) == set(p.PRODUCT_FILES), "package")
    for name, product in report["products"].items():
        require(digest(images[name]) == product["sha256"] and product["complete_prefix_and_all_bodies_equal"]
                and not product["ELF_executed"], name)
        facts["products"][name].update({field: product[field] for field in
            ("file", "packer_source", "packer_image_sha256", "complete_native_call_count")})
    pairs = {}
    for path, row in sorted(data["consumers"].items()):
        cr = Path(row["consumer_folder"]) / "report.json"
        br = Path(row["bridge_folder"]) / "bridge.json"
        for key, location, count in (("consumer", cr, 10), ("bridge", br, 25)):
            raw = location.read_bytes()
            require(digest(raw) == row[key + "_report_sha256"]
                    and json.loads(raw)["completed_native_calls"] == count, key + " " + path)
        require(digest((root / path).read_bytes()) == row["source_sha256"], path)
        pairs[path] = {k: row[k] for k in ("source_sha256", "consumer_report_sha256", "bridge_report_sha256")}
    facts.update({"hepta": revision, "observer_sha256": digest(Path(__file__).read_bytes()),
                  "original_status": report["status"], "roles": report["roles"],
                  "consumer_calls": len(pairs) * 10, "bridge_calls": len(pairs) * 25,
                  "ordinary_selection_changed": report["ordinary_selection_changed"],
                  "reports": pairs, "predecessors": {k: data[k]["report_sha256"]
                  for k in ("baseline", "generations", "object", "slot_packer")}})
    for item in retained:
        item.recheck()
    require(not subprocess.check_output(["git", "status", "--porcelain"]), "source changed")
    out = output / "admitted.json"
    with out.open("x") as stream:
        json.dump(facts, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print("readmission", len(pairs), facts["products"], digest(out.read_bytes()))


if __name__ == "__main__":
    main()
