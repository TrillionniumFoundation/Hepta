"""Read-only consistency check for private evidence from qualify.py."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

EXPECTED = {"input": 42, "response": 39, "verify": 3}
BAD_WIRE = {"wrong-role": 0xfffffffd, "wrong-catalog": 0xfffffffd, "malformed": 0xffffffff}
TRANSPORT = {"short", "oversized", "unsealed", "extra-argument"}
DENIED = {"short-output": 0xfffffffe, "empty": 0xffffffff, "bad-mode": 0xffffffff, "bad-magic": 0xffffffff}


def checked(ok, where):
    if not ok:
        raise ValueError(f"Evidence mismatch in {where}")


def digest(data):
    return sha256(data).hexdigest()


def check_product(root, key, data):
    item = data["products"][key]
    classic = (root / (key + ".classic.bin")).read_bytes()
    elf = (root / ("hia-agent-" + item["role"])).read_bytes()
    checked(digest(classic) == data["classic_admission"][key]["image_sha256"] and
            digest(elf) == item["elf_sha256"] and len(elf) == item["elf_bytes"] == len(classic) + 513
            and elf.endswith(classic) and item["packer_refusals"] == DENIED, item["role"])
    for variant, code in {"pack": len(elf), **DENIED}.items():
        label = key + "-" + variant
        receipt = json.loads((root / (label + ".receipt.json")).read_bytes())
        raw = (root / (label + ".input.bin")).read_bytes()
        actual = (root / (label + ".output.bin")).read_bytes()
        capacity = {"pack": 1 << 20, "short-output": len(elf) - 1}.get(variant, 128)
        expected = elf if variant == "pack" else b""
        checked(receipt["case"] == label and receipt["core_u32"] == code
                and receipt["artifact_sha256"] == data["compiler"]["packer"]
                and receipt["input_sha256"] == digest(raw) and receipt["output_sha256"] == digest(actual)
                and receipt["output_unchanged"] is (variant != "pack")
                and actual == expected.ljust(capacity, b"\xa5"), label)


def check_ledger(root, key, summary):
    folder = root / ("cases-" + key)
    ledger = (folder / "records.json").read_bytes()
    checked(digest(ledger) == summary["case_ledger_sha256"], key)
    amount = EXPECTED[key]
    expected = Counter(valid=amount, missing=amount, extra=amount)
    expected.update(BAD_WIRE.keys())
    expected.update(TRANSPORT)
    if key == "verify":
        expected.update({"receipt": 3, "missing-checks": 3, "duplicate-claim": 3})
    counts = Counter()
    for i, row in enumerate(json.loads(ledger)):
        label = row["case"].split("-", 1)[1]
        tag = f"{i:03d}-{label}"
        checked(label in expected and tag == row["case"], tag)
        raw = (folder / (tag + ".input.bin")).read_bytes()
        output = (folder / (tag + ".output.bin")).read_bytes()
        checked(digest(raw) == row["input_sha256"] and digest(output) == row["output_sha256"], tag)
        if label in TRANSPORT:
            checked(row["exit"] == 2 and not output and row["core_u32"] is None, tag)
        else:
            code = BAD_WIRE.get(label, 0 if label in ("valid", "receipt") else 1)
            checked(row["exit"] == 0 and row["core_u32"] == code and output == struct.pack("<Q", code), tag)
        counts[label] += 1
    checked(counts == expected == summary["cases"] and counts.total() == summary["controller_calls"]
            and counts.total() - len(TRANSPORT) == summary["native_adapter_calls"], key)
    return counts


def audit(root):
    report = (root / "report.json").read_bytes()
    data = json.loads(report)
    checked(data["status"] == "PASS" and data["predecessor_calls_readmitted"] == 160
            and data["tests"] == 25 and set(data["products"]) == set(data["cases"]) == set(EXPECTED)
            and data["controller_calls"] == 282 and data["native_adapter_calls"] == 270, "report")
    for name in ("qualify.py", "run_cases.py"):
        checked(digest(Path(__file__).with_name(name).read_bytes()) == data["script_sha256"][name], name)
    counts = Counter()
    for key in EXPECTED:
        check_product(root, key, data)
        counts.update(check_ledger(root, key, data["cases"][key]))
    print(json.dumps({"report_sha256": digest(report), "cases": counts, "packer_refusals": len(DENIED) * len(EXPECTED)},
                     sort_keys=True))


if __name__ == "__main__":
    audit(Path(sys.argv[1]).resolve(strict=True))
