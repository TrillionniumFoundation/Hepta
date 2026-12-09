"""Construct the strict-response NDU engine through the current native compiler.

This development constructor preserves the complete prior source, role and
engine identities.  It compiles every current role, reconstructs the prior
engine exactly, and independently packs the strict-response engine twice.
Whole release and cold qualification remain separate obligations.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.hia_ndu_rank_release import ROLE_SOURCES, OWNER, ROLES, checked_contract, frame
from tools.qualify_hia_borrowed_u64 import Image

SOURCE = "examples/hia_bootstrap/ndu_rank_binding.hepta"
CONTRACT = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
COMPILER = {"bytes": 646696, "sha256": "cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
PREVIOUS_CONTRACT = {"bytes": 18096, "sha256": "1ae0f205cec0fb78f74d27a3f04b7505044fba99d741071ed5a0a22a033c3044"}
PREVIOUS_SOURCE = {"bytes": 192226, "sha256": "92fcc73a1c30fc49c77fccd94a21a44ac84c5fe98b7030a77d3f288a27523c46"}
CURRENT_SOURCE = {"bytes": 204677, "sha256": "54b61875b8113c99a420c864732bf999a631fd35dba4d8be3d1320b3d54c806f"}


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def successor_contract(previous_raw, source_raw, binding, engine):
    """Declare exactly one semantic source/role change and its complete engine."""
    require(pin(previous_raw) == PREVIOUS_CONTRACT, "complete predecessor contract differs")
    previous = checked_contract(previous_raw)
    require(pin(source_raw) == CURRENT_SOURCE, "complete strict binding source differs")
    current = deepcopy(previous)
    current["predecessor_contract_sha256"] = PREVIOUS_CONTRACT["sha256"]
    current["source_files"][SOURCE] = CURRENT_SOURCE["sha256"]
    current["rank_roles"] = [dict(row, **pin(binding)) if row["role"] == "r12" else row
                             for row in current["rank_roles"]]
    current["products"]["engine"].update(pin(engine))
    current["qualification_scope"] = (
        "Strict-response binding successor: exact integer generation, literal false claims, "
        "and a present null or string recommendation. The preceding numeric-equality "
        "qualification remains historical. Native component construction and strict "
        "binding controls do not confer complete rank, installed-release or matching-cold qualification."
    )
    require(len(current["source_files"]) == 89 and len(current["rank_roles"]) == 21,
            "complete NDU source or role inventory differs")
    return current


def build(root, compiler_path, predecessor_path, previous_source_path, output):
    root, compiler_path = Path(root).resolve(strict=True), Path(compiler_path).resolve(strict=True)
    predecessor_path, previous_source_path = Path(predecessor_path), Path(previous_source_path)
    output = Path(output)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    captured, rows, packs = {}, [], []
    started = time.monotonic()
    report = {"schema": "hepta.hia.ndu-strict-binding-construction.v1", "passed": False,
              "scope": "NATIVE_COMPONENT_CONSTRUCTION", "whole_cold_qualified": False,
              "whole_release_qualified": False, "historical_acceptance_relabelled": False}

    def read(path):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        if path in captured:
            require(captured[path] == raw, "construction input changed: " + str(path))
        captured[path] = raw
        return raw

    try:
        read(Path(__file__))
        compiler_raw, previous_raw = read(compiler_path), read(predecessor_path)
        previous_source, source_raw = read(previous_source_path), read(root / SOURCE)
        require(pin(compiler_raw) == COMPILER, "complete fixed-point native compiler differs")
        require(pin(previous_raw) == PREVIOUS_CONTRACT, "complete predecessor contract differs")
        require(pin(previous_source) == PREVIOUS_SOURCE, "complete original binding source differs")
        require(pin(source_raw) == CURRENT_SOURCE, "complete strict binding source differs")
        previous = checked_contract(previous_raw)
        for name, expected in previous["source_files"].items():
            raw = read(root / name)
            require(sha256(raw).hexdigest() == (CURRENT_SOURCE["sha256"] if name == SOURCE else expected),
                    "undeclared NDU source change: " + name)

        with Image(compiler_raw) as compiler:
            def compile_source(label, raw, fill=0):
                count, compiled, _ = compiler.call(raw, b"\xa5" * (1 << 20), bytes([fill]) * (1 << 20))
                require(0 < count <= 1 << 20, "native compilation refused: " + label)
                compiled = compiled[:count]
                rows.append({"label": label, "source": pin(raw), "image": pin(compiled), "workspace_fill": fill})
                (output / (label + ".flat")).write_bytes(compiled)
                return compiled

            require(compile_source("selfhost-replay", read(root / "examples/hia_bootstrap/selfhost.hepta"), 0x5a)
                    == compiler_raw, "native compiler does not reproduce the current selfhost")
            before = compile_source("previous-binding", previous_source)
            selected = next(row for row in previous["rank_roles"] if row["role"] == "r12")
            require(pin(before) == {key: selected[key] for key in ("bytes", "sha256")},
                    "complete original binding image differs")
            names = sorted(set(ROLE_SOURCES.values()) | set(OWNER) | {
                "ndu_rank_native_owner_error", "ndu_rank_native_owner_error_packer",
                "ndu_rank_native_owner_packer", "ndu_rank_engine_packer"})
            flats = {name: compile_source(name, read(root / ("examples/hia_bootstrap/" + name + ".hepta")))
                     for name in names}

        def pack(label, name, raw, capacity):
            outcomes = []
            with Image(flats[name]) as packer:
                for fill in (0, 0x5a):
                    count, body, _ = packer.call(raw, b"\xa5" * capacity, bytes([fill]) * 512)
                    require(0 < count <= capacity, "native packer refused: " + label)
                    outcomes.append(body[:count])
            require(outcomes[0] == outcomes[1], "independent native pack calls differ: " + label)
            packs.append({"label": label, "packer": pin(flats[name]), "input": pin(raw),
                          "output": pin(outcomes[0]), "native_invocations": 2,
                          "workspace_fills": [0, 0x5a]})
            (output / (label + ".bin")).write_bytes(outcomes[0])
            return outcomes[0]

        roles = {role: flats[name] for role, name in ROLE_SOURCES.items()}
        roles["r17"] = pack("native-owner", "ndu_rank_native_owner_packer",
                            frame(b"HIANOP02", [flats[name] for name in OWNER], owner=True), 8 << 20)
        roles["r19"] = pack("native-error", "ndu_rank_native_owner_error_packer",
                            frame(b"HIAERR01", [flats["ndu_rank_native_owner_error"]]), 2 << 20)
        for role, old in zip(ROLES, previous["rank_roles"], strict=True):
            if role != "r12":
                require(pin(roles[role]) == {key: old[key] for key in ("bytes", "sha256")},
                        "undeclared complete role change: " + role)
        old_roles = dict(roles, r12=before)
        old_engine = pack("previous-engine", "ndu_rank_engine_packer",
                          frame(b"HIANEP02", [old_roles[name] for name in ROLES], engine=True), 16 << 20)
        require(pin(old_engine) == {key: previous["products"]["engine"][key] for key in ("bytes", "sha256")},
                "complete original engine was not reproduced")
        engine = pack("strict-engine", "ndu_rank_engine_packer",
                      frame(b"HIANEP02", [roles[name] for name in ROLES], engine=True), 16 << 20)
        current = successor_contract(previous_raw, source_raw, roles["r12"], engine)
        current_raw = canonical(current)
        (output / "successor-contract.json").write_bytes(current_raw)
        (output / "predecessor-contract.json").write_bytes(previous_raw)
        (output / "previous-binding.hepta").write_bytes(previous_source)
        for path, raw in captured.items():
            require(path.read_bytes() == raw, "construction input changed at completion: " + str(path))
        report.update(passed=True, compiler=COMPILER, source_unchanged=True,
                      previous_contract=PREVIOUS_CONTRACT, successor_contract=pin(current_raw),
                      previous_binding_source=PREVIOUS_SOURCE, current_binding_source=CURRENT_SOURCE,
                      changed_complete_roles=["r12"], unchanged_complete_roles=20,
                      previous_engine=pin(old_engine), current_engine=pin(engine),
                      roles=[{"role": role, **pin(roles[role])} for role in ROLES])
    except BaseException as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        report.update(seconds=time.monotonic() - started, compilations=rows, packs=packs,
                      captured_inputs={str(path): pin(raw) for path, raw in sorted(captured.items())})
        (output / "report.json").write_bytes(canonical(report))
    return output / "successor-contract.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--predecessor-contract", type=Path, required=True)
    parser.add_argument("--previous-binding-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(build(args.source_root, args.compiler, args.predecessor_contract,
                args.previous_binding_source, args.output))


if __name__ == "__main__":
    main()
