"""Generate a separately named complete HIA journal driver; claim no native gate."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools import generate_hia_cold_qualification_driver as parent
from tools import hia_cold_argument_record_coalescing as author

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "examples/hia_bootstrap/cold_qualification_driver_argument_records.hepta"
MODULE = "cold_qualification_driver"


def rendered():
    before = parent.policy_source()
    source = author.transform(before)
    author.require(author.restore(source) == before, "whole author inverse differs")
    value = parent.document(source, MODULE)
    raw = render_assembly(value).encode()
    checked = json.loads(assemble_program(raw).canonical_bytes)
    author.require(checked == value, "complete HIA Core round trip differs")
    original = parent.document(before, MODULE)
    changed = [index for index, (old, new) in enumerate(zip(original["functions"], value["functions"], strict=True)) if old != new]
    index = list(author.functions(before)).index("journal")
    author.require(changed == [index] and len(value["functions"]) == author.FUNCTION_COUNT,
                   "complete HIA changed beyond the original journal")
    restored = json.loads(json.dumps(value))
    restored["functions"][index] = original["functions"][index]
    author.require(restored == original, "complete unrelated Core metadata changed")
    return raw, {"schema": "hia.cold-full-argument-journal-source.v1",
                 "profile": author.PROFILE, "module": MODULE,
                 "source": {"bytes": len(raw), "sha256": sha256(raw).hexdigest()},
                 "retained_functions": len(value["functions"]), "changed_function_index": index,
                 "blocks": sum(len(fn["blocks"]) for fn in value["functions"]),
                 "operations": sum(len(block["ops"]) for fn in value["functions"] for block in fn["blocks"]),
                 "full_source_inverse": True, "full_core_inverse": True,
                 "native_entries": 0, "performance_claimed": False,
                 "whole_cold_qualified": False, "whole_native_delivery_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw, report = rendered()
    path = ROOT / OUTPUT
    if args.check:
        author.require(path.read_bytes() == raw, "complete separately named HIA source differs")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
