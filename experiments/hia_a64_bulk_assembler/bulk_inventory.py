"""Recheck a pinned source inventory. Never execute inventory products."""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    ROOT, STAGE, QEMU = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
    sys.path[:0] = [str(HERE), str(ROOT / "experiments/hia_a64_assembler")]
from bulk_source import oracle, ref
from qualify_arm import asm, checked, need, pin, record
from numbered import rename, table

OLD = "ff585b4d4b35a1a3260da784f70ba6966a6cf7cfa4aacb193325195ec51b552c"
PRODUCT = "a3ed33c8821e293689ff95673429c6b5abc8f5e3ac49f74d9b6382f942792fa3"
INPUTS = "c8da0e58099d7832f56d6c5a059e637e2fd514f9e5a42eb31dc35c0f71fa2637"
MAP = "0bb7a4035a98405dbd3a049b1382ab8610819277898a3240a035cd2f2ec7a237"
PREVIOUS = "d38d4621bf94c7c527c5c2703be26181abd7615f081e8f17e1b6e94917da7f17"
ORIGINAL = "d99f8243742c2c2ab1b89ca10b8a57e50194771b88383105a1ebc941105666e7"


def digest(doc):
    return pin(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode())


def inventory():
    items = {}
    for name in checked(HERE.parent / "hia_a64_copy/inputs.txt", INPUTS).decode().splitlines():
        raw = (ROOT / name).read_bytes()
        items[name] = sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
    need(digest(items) == MAP, "pinned input set")
    checked(STAGE, PRODUCT)
    return sorted(items), pin(QEMU.read_bytes())


def number(raw):
    # Plan exactly as in numbered.py, with the extended private operations.
    original = asm.assemble_program(raw)
    doc = original.as_dict()
    need(set(doc) == {"module", "schema", "functions"} and
         doc["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9"), "schema or exports")
    fs = doc["functions"]
    need([v["type"] for v in fs[0]["params"]] == ["readbuf", "mutbuf", "mutbuf"] and
         fs[0]["returns"] == ["u32"], "entry ABI")
    maps = [table([f["name"] for f in fs], "f")]
    for f in fs:
        blocks = f["blocks"]
        need("return_loans" not in f and blocks[0]["id"] == f["entry"] and blocks[0]["params"] == f["params"],
             "loan or entry order")
        labels = table([b["id"] for b in blocks], "b")
        values = []
        for b in blocks:
            values.extend(v["name"] for v in b["params"])
            for ins in b["ops"]:
                need(ins["op"] in ref.TAGS[6:], "operation " + ins["op"])
                values.extend(v["name"] for v in ins["out"])
        maps.extend((labels, table(values, "v")))
    view = asm.render_assembly(rename(doc, maps)).encode()
    parsed = asm.assemble_program(view)
    restored = asm.verify_program(rename(parsed.as_dict(), [{v: k for k, v in row.items()} for row in maps]))
    need(restored.canonical_bytes == original.canonical_bytes, "inverse changed Core")
    return view, dict(original_core=original.sha256, view_core=parsed.sha256,
                      changed_bindings=sum(k != v for row in maps for k, v in row.items()))


def run(raw, cwd):
    checked(STAGE, PRODUCT)
    p = subprocess.run([QEMU, STAGE], input=raw, capture_output=True, env={"PATH": ""}, timeout=60, cwd=cwd)
    need(not p.stderr and p.returncode in (0, 2, 3) and bool(p.stdout) == (p.returncode == 0), "process")
    return p


def inspect(task):
    path, cwd = task
    raw = (ROOT / path).read_bytes()
    if raw.lstrip().startswith(b"{"):
        return None
    first = run(raw, cwd)
    row = dict(path=path, source=record(raw), explicit_exec=raw.splitlines()[0].endswith(b" selfhost_exec"),
               raw_status=first.returncode, raw_output=record(first.stdout))
    try:
        expected = oracle(raw)
    except ValueError as error:
        row["raw_host_reason"] = str(error)[:96]
    else:
        need(first.returncode == 0 and expected == first.stdout, "direct disagreement " + path)
        return dict(row, status="direct")
    try:
        view, mapping = number(raw)
        expected = oracle(view)
    except ValueError as error:
        if str(error) == "inverse changed Core":
            raise
        return dict(row, status="unsupported", reason=str(error)[:96])
    need(view != raw and mapping["changed_bindings"] > 0, "unchanged view")
    response = run(view, cwd)
    need(response.returncode == 0 and response.stdout == expected, "numbered disagreement " + path)
    return dict(row, status="numbered", **mapping, inverse_core_equal=True,
                view=record(view), numbered_output=record(response.stdout))


def main():
    before = inventory()
    comparison = checked(ROOT / "experiments/hia_a64_assembler/numbered-mixed.json", PREVIOUS)
    prior = {r["path"]: r for r in json.loads(comparison)["rows"]}
    results = []
    with TemporaryDirectory(prefix="hia-copy-inventory-") as cwd:
        with ProcessPoolExecutor(max_workers=2) as pool:
            for row in pool.map(inspect, ((path, cwd) for path in before[0])):
                if row:
                    results.append(row)
                    if len(results) % 40 == 0:
                        print(len(results), dict(Counter(r["status"] for r in results)), file=sys.stderr, flush=True)
    need(inventory() == before, "changing inputs")
    need(len(results) == 456 and len(prior) == 86, "assembly corpus")
    original = []
    restored = []
    for row in results:
        path = row["path"]
        if path in prior:
            prev = prior[path]
            need(row["source"] == prev["source"], "original source")
            if prev["status"] == "numbered_identical":
                need(row["status"] == "numbered" and row["numbered_output"] == prev["elf"], "previous view")
            elif row["status"] != "unsupported":
                restored.append(path)
            original.append((path, row["source"]["sha256"], None))
        else:
            need(row["status"] == "direct", "regression")
            original.append((path, row["source"]["sha256"], row["raw_output"]))
    need(digest(original) == ORIGINAL, "all 370 predecessor products")
    previous = json.loads(checked(HERE.parent / "hia_a64_copy/recheck.json", OLD))
    lookup = {r["path"]:r for r in previous["previous_exclusions"]}
    recovered = []
    for row in results:
        old = lookup.get(row["path"])
        if old is None:
            continue
        if old["status"] == "unsupported":
            if row["status"] != "unsupported":
                recovered.append(row["path"])
        else:
            need(old == row, "changed predecessor result " + row["path"])
    report = dict(schema="hia.experimental.arm64-bulk-corpus.v1", previous_copy_sha256=OLD, status="PASS",
                  execution="QEMU ARM64 on Linux", device_execution=False, products_executed=False,
                  assembler_sha256=PRODUCT, qemu_sha256=before[1], path_to_git_blob_sha256=MAP,
                  driver_sha256=pin(Path(__file__).read_bytes()), inputs_sha256=INPUTS, previous_views_sha256=PREVIOUS,
                  assembly=len(results), json_separate=len(before[0])-len(results), original_rows_sha256=ORIGINAL,
                  direct_and_unnormalized=True, numbering_requires_host=True,
                  counts=dict(Counter(r["status"] for r in results)),
                  raw_status_counts=dict(Counter(r["raw_status"] for r in results)),
                  explicit_selfhost_exec=dict(Counter(r["status"] for r in results if r["explicit_exec"])),
                  new_since_copy=recovered, newly_admitted=restored, rows_sha256=digest(results),
                  previous_exclusions=[r for r in results if r["path"] in prior])
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
