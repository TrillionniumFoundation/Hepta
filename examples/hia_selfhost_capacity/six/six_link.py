# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce both receipt digests from ordered Core source and scalar expectations."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


def link(root, vm, profile):
    if any(k.startswith("HEPTA_") for k in os.environ):
        raise ValueError("use a clean reference environment")
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(root.resolve())]
    from hepta.hia_agent_assembly import assemble_program
    from six_cases import cases, expected, generate, need
    hosted, admitted = sha256(), sha256()
    programs = all_inputs = shared_inputs = 0
    cores = set()
    for _, types, order, vectors in cases():
        core = assemble_program(generate(types, order)).canonical_bytes
        tag = sha256(core).digest()
        programs += 1
        cores.add(tag)
        hosted.update(tag)
        admitted.update(tag)
        for x in vectors:
            record = x.to_bytes(8, "little") + expected(types, order, x)
            hosted.update(record)
            all_inputs += 1
            # Arity seven has a Core identity on both sides, but no backend result.
            if len(types) <= 6:
                admitted.update(record)
                shared_inputs += 1
    left, right = (json.loads(path.read_text()) for path in (vm, profile))
    need(left["schema"] == "hepta.six.cases.v1" and
         right["schema"] == "hepta.hia.six.native.v1", "receipt version")
    need(left["ordered_core_inputs_outputs_sha256"] == hosted.hexdigest(), "Core VM digest")
    need(right["ordered_scalar_cores_and_outputs"] == admitted.hexdigest(), "admitted digest")
    need(left["counts"]["vectors"] == all_inputs and
         right["counts"]["native_calls"] == shared_inputs, "vector count")
    need(programs == right["counts"]["programs"] and
         len(cores) == left["distinct_core"] == right["scalar_cores"], "program count")
    need(left["distinct_order_outputs_at_zero"] == right["orders_at_zero"] == 720, "orders")
    return {"schema": "hepta.six.link.v1", "programs": programs, "distinct_core": len(cores),
            "shared_inputs": shared_inputs, "hosted_only_inputs": all_inputs-shared_inputs,
            "hosted_sha256": hosted.hexdigest(), "profile_sha256": admitted.hexdigest(),
            "scope": "ordered Core identities and scalar input/output records from two receipts"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, default=Path.cwd())
    parser.add_argument("vm", type=Path)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    print(json.dumps(link(args.hepta, args.vm, args.profile), sort_keys=True, indent=2))
