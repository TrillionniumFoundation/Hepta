"""Build a separate uppercase-module HIA candidate and recheck the pinned source inventory."""
from __future__ import annotations

import ast
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT, STAGE, QEMU = [Path(p).resolve(strict=True) for p in sys.argv[1:4]]
OUT = Path(sys.argv[4]).resolve()
HERE = ROOT / "experiments/hia_a64_assembler"
sys.path.insert(0, str(HERE))
import arm_source as src
from qualify_arm import ASM, checked, need, oracle, pin, record

MAP = "0bb7a4035a98405dbd3a049b1382ab8610819277898a3240a035cd2f2ec7a237"
BASE = "6924bb5be8e352b5cede8c52d0a92d78fd51337ef0f09796450619cb25406b29"
SOURCE = "6df64b7d1ee457c8bc4ba019b192310bf756cee0365541d6bf2790beb7c7ac71"
PRODUCT = "95150d2e0c89955adbaae24d353cf7b4ba59f8d48af6ebc669573776aa58d75d"
APP = OUT / "generation3"


def assembly():
    # Add the A-Z range to the existing module label scanner. All literal
    # bytes, case distinctions, digit and first-character rules are retained.
    startup = src.ENTRY + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    reader = src.reader_nodes()
    module = next(n for n in reader if n.name == "module")
    loop = next(n for n in module.body if isinstance(n, ast.While))
    condition = next(n.test for n in loop.body if isinstance(n, ast.If) and isinstance(n.test, ast.BoolOp))
    need(ast.unparse(condition) == "c != 95 and (c < 97 or c > 122) and (i == begin or c < 48 or c > 57)",
         "original identifier grammar")
    condition.values.insert(2, ast.parse("(c < 65 or c > 90)", mode="eval").body)
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *reader, *src.compiler_nodes(),
             *ast.parse(src.cold.ASSEMBLE).body, *src.runtime_nodes()]
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))


def inventory():
    def git(*args):
        return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip()
    need(not git("diff", "--name-only"), "unstaged changes")
    names = {r.split("\t")[-1]: r.split()[1] for r in git("ls-files", "-s", "--", "*.hepta").splitlines()}
    need(pin(json.dumps(names, sort_keys=True, separators=(",", ":")).encode()) == MAP, "source set")
    checked(STAGE, ASM)
    return sorted(names), pin(QEMU.read_bytes())


def run(tool, data, expected, status=0):
    checked(tool, ASM if tool == STAGE else PRODUCT)
    p = subprocess.run([QEMU, tool], input=data, cwd=OUT, env={"PATH": ""},
                       capture_output=True, timeout=60)
    need(p.returncode == status and not p.stderr and p.stdout == expected, "result " + pin(data))
    return p.stdout


def check_one(path):
    data = (ROOT / path).read_bytes()
    if data.lstrip().startswith(b"{"):
        return None
    try:
        ref = oracle(data)
    except ValueError:
        return path, pin(data), None
    return path, pin(data), record(run(APP, data, ref))


def main():
    need(not OUT.is_relative_to(ROOT), "external directory")
    before = inventory()
    baseline = json.loads(checked(Path(sys.argv[5]), BASE))
    old = {r["path"] for r in baseline["rows"] if r["status"] == "arm_refused"}
    outside = {r["path"] for r in baseline["rows"] if r["status"] == "outside_profile"}
    need(len(old) == 2 and len(outside) == 86, "baseline")
    OUT.mkdir(mode=0o700, parents=True)
    data = assembly()
    need(pin(data) == SOURCE, "candidate source")
    (OUT / "mixed.hepta").write_bytes(data)
    ref = oracle(data)
    need(pin(ref) == PRODUCT, "independent encoding")
    tool = STAGE
    for i in range(4):
        image = run(tool, data, ref)
        tool = OUT / ("generation" + str(i))
        with tool.open("xb") as stream:
            stream.write(image)
        tool.chmod(0o500)
    for name in sorted(old):
        run(STAGE, (ROOT / name).read_bytes(), b"", 2)
    sample = (HERE / "toggle.hepta").read_bytes()
    for name in (b"9Module", b"Hybrid-Label", b"Bad/Name", b"A" * 129):
        run(APP, sample.replace(b"selfhost_exec", name), b"", 2)
    good = sample.replace(b"selfhost_exec", b"Upper_CASE99")
    run(APP, good, oracle(good))
    rows = []
    with ProcessPoolExecutor(max_workers=2) as workers:
        for row in workers.map(check_one, before[0]):
            if row:
                rows.append(row)
                if len(rows) % 50 == 0:
                    print("checked", len(rows), file=sys.stderr, flush=True)
    need(inventory() == before, "same original files and tools")
    checked(APP, PRODUCT)
    need(len(rows) == baseline["assembly"] == 456, "all assembled inputs")
    need({p for p, _, result in rows if result is None} == outside, "unchanged profile")
    matches = [item for _, _, item in rows if item is not None]
    output = dict(schema="hia.experimental.mixed-case-variant.v1", status="PASS", original_assembler=ASM,
                  candidate_source=record(data), candidate_assembler=record(image),
                  qemu_sha256=before[1], device_execution=False, corpus_products_executed=False,
                  generations_matched=3, baseline_sha256=BASE, driver_sha256=pin(Path(__file__).read_bytes()),
                  path_to_git_blob_sha256=MAP, total_files=len(before[0]), assembly=len(rows),
                  identical=len(matches), identical_bytes=sum(item["bytes"] for item in matches),
                  outside_profile=len(outside), invalid_names_refused=4,
                  restored_original_inputs=[dict(path=p, source_sha256=h, product=r) for p,h,r in rows if p in old],
                  rows_sha256=pin(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()))
    print(json.dumps(output, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
