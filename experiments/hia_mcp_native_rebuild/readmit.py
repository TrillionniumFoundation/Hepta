"""Reconcile all retained compiler, bridge and native packaging receipts for f94386a."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys


SOURCE = "f94386a753e5812a18f73afab68d749010ac271d"
TREE = "a7768d39cef0dbec630f9234afd56763db4b0ad9"
BUILDER = "93f6f52a462e635e7deb0fbc21cb5c2ad0c89fa7170a9451b33b0d2c38d2bcae"


def require(ok, error):
    if not ok:
        raise ValueError(error)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def check_source(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", "--no-replace-objects", *args],
                                       text=True, cwd=root).strip()
    require(git("rev-parse", "HEAD") == SOURCE and git("rev-parse", "HEAD^{tree}") == TREE
            and not git("status", "--porcelain"), "source revision or tree mismatch")


def reconcile(root, work, expected, output):
    check_source(root)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "use -I -B without optimization")
    require(all(p.resolve() == p and p.is_absolute() for p in (root, work, output))
            and all(output != d and d not in output.parents for d in (root, work)), "external paths required")
    receipt = work / "build.json"
    require(pin(receipt) == expected, "build receipt")
    build = json.loads(receipt.read_bytes())
    require((build["head"], build["tree"], build["driver_sha256"]) == (SOURCE, TREE, BUILDER)
            and not build["failures"] and build["services_executed"] == 0
            and len(build["receipts"]) == 62, "build domain")
    driver = root / "experiments/hia_current_mcp_package/run_current_mcp_package.py"
    p = runpy.run_path(str(driver))["admission_module"]()
    require(build["status"] == p.STATUS, "incomplete packaging")
    current = p.current()
    output.mkdir(mode=0o700)
    current.bootstrap(root, output)
    manifest = work / "manifest.json"
    require(pin(manifest) == build["manifest_sha256"], "manifest changed")
    value = json.loads(manifest.read_bytes())
    require(value["consumers"] == build["receipts"], "role inventory drift")
    context = current.CurrentG3(root, Path(value["baseline"]["folder"]), value["baseline"]["report_sha256"],
                                Path(value["generations"]["folder"]), value["generations"]["report_sha256"], output)
    print("Verifying 62 source owners and 35 native packer calls", flush=True)
    folder = work / "products"
    images, metadata, captures = p.admit_package(context, folder, build["package_sha256"],
                                                  manifest, build["manifest_sha256"])
    report = json.loads((folder / "package.json").read_bytes())
    roles = p.catalog(root).ROLE_PATHS
    rows = {}
    for path, record in sorted(value["consumers"].items()):
        def child(key, filename, calls):
            file = Path(record[key + "_folder"]) / filename
            require(pin(file) == record[key + "_report_sha256"], "child mismatch")
            doc = json.loads(file.read_bytes())
            require(doc["completed_native_calls"] == calls, "incomplete owner")
            return doc
        consumer = child("consumer", "report.json", 10)
        bridge = child("bridge", "bridge.json", 25)
        require(pin(root / path) == record["source_sha256"] == consumer["source_sha256"],
                "consumer source changed")
        rows[path] = dict(roles=sorted(k for k, v in roles.items() if v == path),
                          source_sha256=record["source_sha256"], consumer_sha256=record["consumer_report_sha256"],
                          compiler_image_sha256=consumer["linked_image_sha256"],
                          bridge_sha256=record["bridge_report_sha256"], classic_sha256=bridge["image_sha256"],
                          classic_bytes=bridge["image_bytes"])
    families = {}
    for name, product in report["products"].items():
        require(product["sha256"] == sha256(images[name]).hexdigest() and product["ELF_executed"] is False,
                "unverified image")
        families[name] = {k: product[k] for k in ("file", "sha256", "bytes", "packer_source", "packer_image_sha256",
                                                   "complete_native_call_count", "roles", "parts")}
    for item in captures:
        item.recheck()
    check_source(root)
    require(pin(receipt) == expected, "receipt changed")
    result = {"source_commit": SOURCE, "source_tree": TREE, "builder_sha256": BUILDER,
              "build_sha256": expected, "admission": metadata, "sources": rows, "families": families,
              "consumer_native_calls": 620, "bridge_native_calls": 1550, "packaging_native_calls": 35}
    (output / "reconciled.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("Readmission complete", json.dumps(metadata, sort_keys=True), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "build", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--build-sha256", required=True)
    args = parser.parse_args()
    reconcile(args.root, args.build, args.build_sha256, args.output)
