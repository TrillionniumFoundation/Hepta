"""Use the original isolated HIA application packers on verified direct objects."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

ROOT_COMMIT = "eab610672a3c2e3ffeea5ffa07544adba51693a0"
ROOT_TREE = "8f5ab33a54266ee0018fa5f7b68d185c5b41b1bd"
DIRECT = "601afce38298935703ccd106b15d373ad567174cf9310ed5385c779b7117ed3e"


def digest(data):
    return sha256(data).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def checkout(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root, text=True).strip()
    need(git("rev-parse","HEAD") == ROOT_COMMIT and git("rev-parse","HEAD^{tree}") == ROOT_TREE
         and not git("status","--porcelain"), "original clean application checkout required")


def build(root, direct, work):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -IB")
    need(all(p.resolve() == p for p in (root,direct,work)) and root not in work.parents
         and direct not in work.parents, "private absolute paths")
    checkout(root)
    os.umask(0o077)
    work.mkdir(mode=0o700)
    driver = runpy.run_path(str(root/"experiments/hia_current_mcp_package/run_current_mcp_package.py"))
    package = driver["admission_module"]()
    original = package.current()
    selected_root, observer, _, selection, *_ = original.bootstrap(root, work)
    need(selected_root == root, "bootstrap root")
    inputs = selection.capture_file(direct/"direct.json", 1<<20)
    need(digest(inputs.raw) == DIRECT, "verified direct product inventory")
    source_map, pins = package.snapshot(selection, observer)
    captures = [inputs, *pins]
    products = json.loads(inputs.raw)["products"]
    catalog = package.catalog(root)
    names = set(catalog.ROLE_PATHS.values())
    need(len(names) == len(products) == 62 and {Path(x).stem for x in names} == products.keys(),
         "all 62 complete sources")
    images = {}
    for name in sorted(names):
        key = Path(name).stem
        src = selection.capture_file(root/name, 1<<20)
        body = selection.capture_file(direct/(key+".raw"), 1<<20)
        row = products[key]
        need(digest(src.raw) == row["source"] and digest(body.raw) == row["flat_sha256"]
             and len(body.raw) == row["flat_bytes"] and row["admitted"] is True, "changed direct product "+name)
        images[name] = body.raw
        captures.extend((src, body))
    # This is a separate origin. It has no modular predecessor attestations.
    # Reuse the exact owned calls and reconciliation with direct lineage.
    lineage = observer.canonical(dict(schema="hepta.hia.direct-service-inputs.v1",
        checkout=ROOT_COMMIT, tree=ROOT_TREE, products=DIRECT, driver=digest(Path(__file__).read_bytes()),
        roles=catalog.ROLE_PATHS, bodies={k:digest(v) for k,v in images.items()}))
    observer.save(work/"lineage.json", lineage)
    observation = SimpleNamespace(root=root, observer=observer, selection=selection)
    selected = dict(context=observation, lineage=lineage, package_pins=source_map, manifest_sha256=DIRECT)
    specs = package.families(root)
    made, results = {}, {}
    for name in ("bridge","audit","service"):
        spec = specs[name]
        parts = {key:images[keypath] for key,keypath in spec["paths"].items()}
        if name == "service":
            parts.update(made)
        packet, wanted = package.composition(spec, parts)
        image = images[spec["packer_source"]]
        reports = {}
        for i, case in enumerate(package.cases(spec, packet, wanted)):
            data, receipt, tree = driver["run_call"](selected, name, case, image, wanted, work/(name+str(i)))
            need(data == (wanted if i == 0 else b""), "packer result "+name)
            if i == 0:
                made[name] = data
            reports[case[0]] = receipt["native_report_sha256"]
            captures.append(tree)
        need(tuple(reports) == package.case_names(spec), "incomplete packer suite")
        path = work/package.PRODUCT_FILES[name]
        observer.save(path, made[name])
        stored = selection.capture_file(path, spec["maximum"])
        need(stored.raw == made[name], "product readback")
        captures.append(stored)
        results[name] = dict(roles=list(spec["roles"]), packer=digest(image), cases=reports,
                             size=len(wanted), product=digest(made[name]), packet=digest(packet))
        print(name, len(reports), len(wanted), digest(made[name]), flush=True)
    for item in captures:
        item.recheck()
    need(sum(len(x["cases"]) for x in results.values()) == 35, "complete call roster")
    checkout(root)
    record = observer.canonical(dict(schema="hepta.hia.direct-service-build.v1", lineage=digest(lineage),
        direct=DIRECT, source=ROOT_COMMIT, driver=digest(Path(__file__).read_bytes()),
        products=results, service_executed=False, production_activated=False))
    observer.save(work/"package.json", record)
    print("DIRECT_MCP_PACK_PASS", digest(record), flush=True)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
