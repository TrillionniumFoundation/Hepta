"""Replay every explicit executable path in the named snapshot through the checked API."""
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checked_bulk as gate
from bulk_inventory import INPUTS, MAP, PRODUCT, digest
from qualify_arm import checked, need, pin, record
from hashlib import sha1


def replay(root, tool, qemu):
    names = checked(HERE.parent / "hia_a64_copy/inputs.txt", INPUTS).decode().splitlines()
    previous = json.loads(checked(HERE / "recheck.json",
                                    "a50cde8ccc275c3ea7f01f39021ca30a5157aa9ad257eaae284a8df19445c8dc"))
    labels = {row["path"]: row for row in previous["previous_exclusions"]}
    checked(tool, PRODUCT)
    emulator = pin(qemu.read_bytes())
    items = {}
    rows = []
    for path in names:
        data = (root / path).read_bytes()
        items[path] = sha1(b"blob %d\0" % len(data) + data).hexdigest()
    need(digest(items) == MAP, "pinned corpus")
    for path in names:
        data = (root / path).read_bytes()
        need(sha1(b"blob %d\0" % len(data) + data).hexdigest() == items[path], "input changed")
        if not data.splitlines()[0].endswith(b" selfhost_exec"):
            continue
        witness = labels.get(path)
        renamed = bool(witness and witness["status"] == "numbered")
        if renamed:
            try:
                gate.prepare(data)
            except ValueError:
                pass
            else:
                raise ValueError("unexpected direct admission " + path)
        product = gate.emit(data, tool, qemu, numbered=renamed)
        if witness:
            field = "numbered_output" if renamed else "raw_output"
            need(record(product) == witness[field], "different product " + path)
        rows.append(dict(path=path, source=record(data), status="numbered" if renamed else "direct",
                         product=record(product)))
        if len(rows) % 10 == 0:
            print(len(rows), file=sys.stderr, flush=True)
    checked(tool, PRODUCT)
    need(pin(qemu.read_bytes()) == emulator, "emulator changed")
    counts = dict(Counter(row["status"] for row in rows))
    need(counts == {"direct":74, "numbered":11}, "complete explicit subset")
    return dict(schema="hia.experimental.arm64-bulk-checked.v1", status="PASS",
                assembler_sha256=PRODUCT, qemu_sha256=emulator, input_map_sha256=MAP,
                execution="QEMU ARM64 on Linux", products_executed=False, device_execution=False,
                gate_sha256=pin((HERE/"checked_bulk.py").read_bytes()), driver_sha256=pin(Path(__file__).read_bytes()),
                counts=counts, rows=rows)


if __name__ == "__main__":
    print(json.dumps(replay(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), sort_keys=True, indent=2))
