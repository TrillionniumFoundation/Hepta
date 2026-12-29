"""Pass each original source byte stream directly to the ARM64 export extension."""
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
sys.path.insert(0, str(HERE))
import checked_export as gate
from binding_source import oracle
from bulk_inventory import INPUTS, MAP, ORIGINAL, digest
from qualify_arm import checked, need, pin, record

BINDING = "869ddc6704795994e60217631d15d7d8458b3943846382fb9b7355ad8b55dbbb"
PREVIOUS = "a50cde8ccc275c3ea7f01f39021ca30a5157aa9ad257eaae284a8df19445c8dc"
EXECUTABLES = "1812a8a8ab7b3a7a7dd43fc45f8b276cf226886677646b14b70ac9c6891c1f5f"


def blob(raw):
    return sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def inspect(params):
    root, tool, qemu, cwd, path, expected_blob = params
    raw = (root / path).read_bytes()
    need(blob(raw) == expected_blob, "input " + path)
    if raw.lstrip().startswith(b"{"):
        return None
    explicit = raw.splitlines()[0].endswith(b" selfhost_exec")
    row = dict(path=path, source=record(raw), explicit_exec=explicit)
    if raw.splitlines()[1].startswith(b"exports(") and b"program.v8" in raw.splitlines()[0]:
        product = gate.emit(raw, tool, qemu)
        need(product[:4] == b"\x7fELF" and product[16:20] == b"\x01\x00\xb7\x00", "ELF64 ET_REL")
        return dict(row, status="object", output=record(product), raw_status=0)
    if explicit:
        product = gate.emit(raw, tool, qemu, executable=True)
        return dict(row, status="direct", output=record(product), raw_status=0)
    checked(tool, gate.PRODUCT)
    proc = subprocess.run([qemu, tool], cwd=cwd, input=raw, capture_output=True, timeout=60, env={"PATH": ""})
    need(not proc.stderr and proc.returncode in (0,2) and bool(proc.stdout) == (proc.returncode == 0), "native exit")
    row.update(raw_status=proc.returncode, output=record(proc.stdout))
    try:
        reference = oracle(raw)
    except ValueError as error:
        need(proc.returncode == 2 and not proc.stdout, "unsupported refusal " + path)
        return dict(row, status="unsupported", reason=str(error)[:96])
    need(proc.returncode == 0 and proc.stdout == reference, "ELF " + path)
    return dict(row, status="direct")


def run(root, tool, qemu):
    prev = HERE.parent / "hia_a64_bulk_assembler"
    earlier = json.loads(checked(prev / "recheck.json", PREVIOUS))
    explicit = json.loads(checked(prev / "checked.json", EXECUTABLES))
    previous_binding = json.loads(checked(HERE.parent / "hia_a64_binding/inventory.json", BINDING))
    comparison = {r["path"]:r for r in previous_binding["previous_exclusions"]}
    prior = {r["path"]: r for r in earlier["previous_exclusions"]}
    previous_exec = {r["path"]: r for r in explicit["rows"]}
    names = checked(HERE.parent / "hia_a64_copy/inputs.txt", INPUTS).decode().splitlines()
    items = {name: blob((root/name).read_bytes()) for name in names}
    need(digest(items) == MAP, "pinned inventory")
    checked(tool, gate.PRODUCT)
    emulator = pin(qemu.read_bytes())
    rows, original = [], []
    with TemporaryDirectory(prefix="hia-export-inventory-") as cwd:
        with ProcessPoolExecutor(max_workers=2) as pool:
            tasks = ((root,tool,qemu,cwd,path,items[path]) for path in sorted(items))
            for row in pool.map(inspect, tasks):
                if row is None:
                    continue
                path = row["path"]
                previous = prior.get(path)
                if previous:
                    last = comparison[path]
                    row["previous"] = last["status"]
                    if last["status"] == "direct":
                        need(row["status"] == "direct" and row["output"] == last["output"], "binding regression")
                    if previous["status"] != "unsupported":
                        field = "numbered_output" if previous["status"] == "numbered" else "raw_output"
                        need(row["status"] == "direct" and row["output"] == previous[field], "prior match " + path)
                original.append((path, row["source"]["sha256"], None if previous else row["output"]))
                if row["explicit_exec"]:
                    need(previous_exec[path]["product"] == row["output"], "checked executable " + path)
                rows.append(row)
                if len(rows) % 40 == 0:
                    print(len(rows), dict(Counter(r["status"] for r in rows)), file=sys.stderr, flush=True)
    need(len(rows) == 456 and digest(original) == ORIGINAL, "first 370 results")
    need({r["path"] for r in rows if r["explicit_exec"]} == set(previous_exec), "all 85 explicit inputs")
    need(Counter(r["status"] for r in rows) == {"direct":432, "object":5, "unsupported":19},
         "retained 432, 5 object exports and 19 refusals")
    need(pin(qemu.read_bytes()) == emulator, "stable emulator")
    checked(tool, gate.PRODUCT)
    return dict(schema="hia.experimental.arm64-export.v1", status="PASS", assembler_sha256=gate.PRODUCT,
                qemu_sha256=emulator, input_map_sha256=MAP, inputs_sha256=INPUTS, original_rows_sha256=ORIGINAL,
                binding_sha256=BINDING, previous_sha256=PREVIOUS, previous_executables_sha256=EXECUTABLES,
                execution="Linux QEMU ARM64", device_execution=False, corpus_products_executed=False,
                host_rewritten_inputs=0, host_reference_uses_numbering=True, json_separate=len(names)-len(rows),
                assembly=len(rows), explicit_selfhost_exec=sum(r["explicit_exec"] for r in rows),
                counts=dict(Counter(r["status"] for r in rows)),
                raw_statuses=dict(Counter(r["raw_status"] for r in rows)),
                new_objects=[r["path"] for r in rows if r.get("previous") == "unsupported" and r["status"] == "object"],
                rows_sha256=digest(rows), previous_exclusions=[r for r in rows if r["path"] in prior],
                driver_sha256=pin(Path(__file__).read_bytes()), checked_api_sha256=pin((HERE/"checked_export.py").read_bytes()))


if __name__ == "__main__":
    report = run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
    print(json.dumps(report, indent=2, sort_keys=True))
