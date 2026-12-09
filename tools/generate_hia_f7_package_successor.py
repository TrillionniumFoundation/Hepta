"""Prepare F7 source history, or bind it to completed actual native output.

This development author never creates or writes HIA_SELFHOST_CORE_SUPPORT.json.
The original borrowed-u64 native preparer remains its sole producer. Sealing
requires its complete successful report, original preseed, actual stdout,
producer bytes, producer input, and process ownership evidence.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import difflib
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_f7_package_successor as successor


def relation(path, before, after):
    """Full endpoint byte splices, with exact inverse and forward replay."""
    old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
    old_offsets, new_offsets = [0], [0]
    for raw in old:
        old_offsets.append(old_offsets[-1] + len(raw))
    for raw in new:
        new_offsets.append(new_offsets[-1] + len(raw))
    edits = []
    for kind, a, b, c, d in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        left, right = b"".join(old[a:b]), b"".join(new[c:d])
        front = 0
        while front < min(len(left), len(right)) and left[front] == right[front]:
            front += 1
        tail = 0
        while tail < min(len(left), len(right)) - front and left[-tail - 1] == right[-tail - 1]:
            tail += 1
        edits.append({
            "old_offset": old_offsets[a] + front, "new_offset": new_offsets[c] + front,
            "old_hex": left[front:len(left) - tail if tail else len(left)].hex(),
            "new_hex": right[front:len(right) - tail if tail else len(right)].hex(),
        })
    row = {"path": path, "before": successor.pin(before), "after": successor.pin(after), "edits": edits}
    successor.require(successor.roundtrip(after, row) == before, "complete author relation differs")
    return row


def previous_bytes(root, previous_root, name, expected):
    raw = ((previous_root / name).read_bytes() if previous_root is not None else
           subprocess.check_output(["git", "show", successor.BASE_COMMIT + ":" + name], cwd=root, timeout=30))
    successor.require(successor.pin(raw) == expected, "complete previous source differs: " + name)
    return raw


def production(root, preparation, preseed, current):
    from tests.hia_current_caller_input_profile import _read
    read = lambda path: _read(path)[0]
    report_raw, preseed_raw = read(preparation / "report.json"), read(preseed / "report.json")
    report, seed = json.loads(report_raw), json.loads(preseed_raw)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True, timeout=30).strip()
    successor.require(report["source"] == str(root) and report["base_commit"] == head,
                      "actual native preparation is not this exact source head")
    product = report["native_producer"]
    producer = Path(product["path"])
    producer_raw = read(producer)
    successor.require(producer_raw.startswith(b"\x7fELF")
                      and successor.pin(producer_raw) == {key: product[key] for key in ("bytes", "sha256")},
                      "actual native producer executable differs")
    native_output = read(preparation / "native-contract-producer.stdout")
    producer_input = read(preparation / "native-contract-producer.input")
    successor.require(native_output == current
                      and producer_input == read(preparation / "contract-producer-input.hiascg")
                      and producer_input.startswith(b"HIASCG01"),
                      "actual native contract stdout or exact producer input differs")
    for name, expected in seed["sources"].items():
        successor.require(successor.pin(read(root / name)) == expected,
                          "original preseed source changed: " + name)
    value = {
        "schema": "hepta.hia.f7-native-contract-production.v1", "status": "native_produced",
        "whole_native_delivery_qualified": False,
        "preparation": report, "preseed": seed,
        "preparation_record": successor.pin(report_raw), "preseed_record": successor.pin(preseed_raw),
        "producer_input": successor.pin(producer_input),
        "producer_owner_hex": read(preparation / "native-contract-producer.owner.json").hex(),
        "producer_request_hex": read(preparation / "native-contract-producer.owner.json.request.json").hex(),
    }
    successor.validate_production(value, current)
    from tools.hia_release_contract import validate_release_contract
    successor.require(validate_release_contract(root) == json.loads(current),
                      "actual native contract does not match the current complete source authority")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--previous-root", type=Path)
    parser.add_argument("--preparation", type=Path,
                        help="completed original native preparation directory; absent prepares a truthful pending relation")
    parser.add_argument("--preseed", type=Path,
                        help="the original preseed directory used by that preparation")
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    successor.require(root == ROOT and (args.preparation is None) == (args.preseed is None),
                      "run from the selected source; sealing needs both actual preparation and preseed")
    prior_root = args.previous_root.resolve(strict=True) if args.previous_root else None
    from tests.hia_current_caller_input_profile import Capture
    capture = Capture(root)
    old_contract = previous_bytes(root, prior_root, successor.CONTRACT, successor.PREVIOUS_CONTRACT)
    current_contract = capture.read(successor.CONTRACT)
    for name, expected in successor.IMMUTABLE_V1.items():
        successor.require(successor.pin(capture.read(name)) == expected, "original v1 source changed: " + name)
    successor.require(successor.pin(capture.read(successor.AUTHORITY)) == successor.AUTHORITY_PIN,
                      "original native authority changed")
    rows = {}
    for name, expected in successor.PREVIOUS_SOURCES.items():
        rows[name] = relation(name, previous_bytes(root, prior_root, name, expected), capture.read(name))
    successor.require(successor.pin(capture.read(successor.GRAPH)) == successor.CURRENT_GRAPH,
                      "only the completed F7 graph is admitted")
    if args.preparation is None:
        successor.require(successor.pin(current_contract) == successor.PREVIOUS_CONTRACT,
                          "a changed native contract needs actual production evidence; cannot author a draft over it")
        evidence = {"schema": "hepta.hia.f7-native-contract-production.v1",
                    "status": "pending_native_contract", "whole_native_delivery_qualified": False}
        contract_relation = None
        state = "pending_native_contract"
    else:
        successor.validate_contract_successor(old_contract, current_contract)
        evidence = production(root, args.preparation.resolve(strict=True),
                              args.preseed.resolve(strict=True), current_contract)
        contract_relation = relation(successor.CONTRACT, old_contract, current_contract)
        state = "native_contract_bound"
    evidence_raw = successor.canonical(evidence)
    value = {
        "schema": "hepta.hia.f7-package-source-successor.v1", "status": state,
        "base_commit": successor.BASE_COMMIT, "integration_parent": successor.INTEGRATION_PARENT,
        "native_execution_claimed": False, "whole_native_delivery_qualified": False,
        "additional_sdist_support": list(successor.ADDITIONAL_SUPPORT),
        "source_relations": rows, "contract_relation": contract_relation,
        "added_source_pins": {name: successor.pin(capture.read(name)) for name in successor.ADDITIONAL_SUPPORT
                              if name not in (successor.SELF, successor.PROFILE, successor.EVIDENCE)},
        "native_production_record": successor.pin(evidence_raw),
    }
    raw = successor.canonical(value)
    helper = capture.read(successor.SELF)
    replacement, count = re.subn(rb"(?m)^PROFILE_PIN = [^\n]+$",
                                ("PROFILE_PIN = " + repr(successor.pin(raw))).encode(), helper)
    successor.require(count == 1, "one complete F7 profile pin required")
    capture.verify()
    # The native contract is deliberately not among these three writes.
    (root / successor.EVIDENCE).write_bytes(evidence_raw)
    (root / successor.PROFILE).write_bytes(raw)
    (root / successor.SELF).write_bytes(replacement)
    print(json.dumps({"status": state, "source_relations": len(rows),
                      "additional_sdist_support": len(successor.ADDITIONAL_SUPPORT),
                      "native_contract_written": False, "whole_native_delivery_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
