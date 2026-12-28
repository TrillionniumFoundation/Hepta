"""Prepare command identities from the original clean source and the fixed record builds."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


BASE = "4b8f0c1766f1582c79b9a5f7a97fd12334277eeb4b23400bca6ea5970eb74061"
MEASURE = "501e3faea254926b35c39fb58c99cb20a49081336d0576c87f7b1a84832ad771"
LANES = "4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d"
WRITER = "58b65a2ff34eeb7bfc7986fc0d731c3c004a9d4e09dc70e91577f36bbb64289c"
FUSED = "f0af5e6eeb6b7c4aa3ab3cc2b2bb004346884e695c2b9d4db3efc5ea5ed6e38e"


def need(ok, name):
    if not ok:
        raise ValueError(name)


def digest(data):
    return sha256(data).hexdigest()


def build(root, compare, tight, seed, work):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolation")
    need(all(p.resolve() == p for p in (root, compare, tight, seed, work))
         and not any(work.is_relative_to(base) for base in (root, compare, tight)), "paths")
    os.umask(0o077)
    work.mkdir(mode=0o700)
    need(digest((tight/"report.json").read_bytes()) == BASE and digest((compare/"measure_records.py").read_bytes())
         == MEASURE, "fixed trial")
    study = json.loads((tight/"report.json").read_bytes())
    comp = runpy.run_path(str(compare/"measure_records.py"))
    comp["validate"](root)
    exp = root / "experiments"
    m = runpy.run_path(str(exp/"hia_partition_compare/measure.py"))
    f = runpy.run_path(str(exp/"hia_workspace_frontend/producer.py"))
    need(m["SEED"] == study["seed"] and comp["local"]() == study["files"], "record inputs")
    pinned = m["pinned"]
    driver = tight/"build-0/lanes-2"
    pinned(driver, LANES)
    versions = comp["compile_all"](root, seed, work, m, f)
    need(versions == study["versions"] and all(m["binary_info"](work/k) == study["binaries"][k]
         for k in ("planner","reader","rust","cpp")), "native baselines")
    short = pinned(tight/"build-0/lanes_short.hepta", study["programs"]["lanes_short"]["sha256"])
    line, _, rest = (root/"examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes().partition(b"\n")
    reader = line.removesuffix(b"assembly_core_frontend")+b"selfhost_exec\n"+rest
    writer = pinned(exp/"hia_workspace_writer/writer.hepta", WRITER)
    plan = pinned(exp/"hia_native_partition/partition.hepta", m["SOURCE"])
    fused = pinned(exp/"hia_partition_next/fused.hepta", FUSED)
    sources = {}
    for label, cli, raw in (("writer",seed,writer), ("lanes_short",driver,short), ("reader_opt",driver,reader),
                            ("writer_opt",driver,writer), ("plan_opt",driver,plan), ("plan_fused",driver,fused)):
        p = subprocess.run([cli], input=raw, capture_output=True, timeout=30, cwd=work, env=m["ENV"])
        need(p.returncode == 0 and p.stdout and not p.stderr, "build "+label)
        (work/label).write_bytes(p.stdout)
        (work/label).chmod(0o500)
        sources[label] = digest(raw)
        print(label, digest(p.stdout), len(p.stdout), flush=True)
    pinned(work/"lanes_short", study["binaries"]["lanes_short"]["sha256"])
    pinned(work/"writer", f["WRITER"])
    for tool, cc, ext in (("rust","rustc","rs"),("cpp","g++","cpp")):
        dst = work/("plan_"+tool)
        subprocess.run([cc, *m["FLAGS"][tool], exp/("hia_partition_compare/partition."+ext), "-o", dst],
                       cwd=work, timeout=120, check=True)
        dst.chmod(0o500)
    images = {k.name:m["binary_info"](k) for k in sorted(work.iterdir())}
    comp["validate"](root)
    pinned(driver, LANES)
    pinned(seed, m["SEED"])
    out = dict(schema="hia.workspace.flow-build.v1", head=study["source"], tree=study["tree"], tight=BASE, driver=LANES,
               sources=sources, images=images, seed=m["SEED"], versions=versions, flags=m["FLAGS"],
               planner_sources=m["source_files"](), record_sources=comp["local"](), code=digest(Path(__file__).read_bytes()))
    (work/"build.json").write_text(json.dumps(out, indent=2, sort_keys=True)+"\n")
    print("BUILT", digest((work/"build.json").read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("root","compare","tight","seed","work"):
        p.add_argument("--"+k, type=Path, required=True)
    build(**vars(p.parse_args()))
