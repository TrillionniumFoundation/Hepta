"""Separate explicitly supplied constant-divide plan, proof-before-publication."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_arm64_object_validation import Budget, capture_regular, _solver_identity
from .hia_machine_elf import write_elf_object
from .hia_program import verify_program, _decode
from .hia_scalar_leaf import _hosted_producer
from .hia_x64_constant_division_validation import (
    PROFILE, MASK, core_contract, selection, require, identity,
    validate_constant_division_object,
)
from .hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object

PLAN_SCHEMA = "hepta.hia.agent.x86_64-constant-divide-leaf-plan.v1"


def producer_identity(budget):
    selection()
    _hosted_producer()
    files = {}
    root = Path(__file__).absolute().parent
    for name in (Path(__file__).name, "hia_machine_elf.py", "artifact_publication.py",
                 "hia_x64_constant_division_validation.py", "hia_x64_scalar_leaf_module_validation.py"):
        p = root / name
        require(not p.is_symlink(), "producer source must be a regular installed file")
        files[name] = capture_regular(p, 8 * 1024 * 1024, budget)
    return files


def emit_unverified_constant_division_object(program, *, machine_plan, timeout_ms=15000):
    """Encode the explicitly selected supplied immediate/shift, no default search."""
    budget = Budget(timeout_ms)
    before = producer_identity(budget)
    checked = verify_program(program)
    canonical, name, divisor = core_contract(checked.canonical_bytes, budget)
    require(canonical.sha256 == checked.sha256, "canonical source changed")
    require(type(machine_plan) is bytes and 0 < len(machine_plan) <= 4096,
            "bounded immutable explicit plan JSON required")
    plan, _ = _decode(machine_plan)
    require(type(plan) is dict and set(plan) == {"schema", "core_sha256", "function", "divisor",
            "magic", "shift"} and plan["schema"] == PLAN_SCHEMA
            and plan["core_sha256"] == checked.sha256 and plan["function"] == name
            and type(plan["divisor"]) is int and plan["divisor"] == divisor,
            "exact source-bound explicit plan required")
    magic, shift = plan["magic"], plan["shift"]
    require(type(magic) is int and 1 <= magic <= MASK and type(shift) is int and 0 <= shift <= 63,
            "bounded explicit unsigned magic and shift")
    body = (b"\x48\xb8" + struct.pack("<Q", magic) + b"\x48\xf7\xe7\x48\x89\xd0"
            + b"\x48\xc1\xe8" + bytes((shift,)) + b"\xc3")
    symbols = [{"name": name, "offset": 0, "size": len(body), "global": True}]
    object_bytes = write_elf_object(body, symbols, [], text_alignment=16)
    text, binding = bind_x64_leaf_module_object(object_bytes, (name,))
    require(text == body and binding["exports"][name]["offset"] == 0,
            "independent object binding differs")
    require(producer_identity(budget) == before, "producer identity changed")
    return {"core_sha256": checked.sha256,
            "plan_sha256": sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
            "object_bytes": object_bytes, "text_bytes": body, "producer": before}


def build_verified_constant_division_object(program, output, *, machine_plan, timeout_ms=15000):
    """Create-only publication after actual supplied-byte full-input proof."""
    budget = Budget(timeout_ms)
    destination = Path(output).absolute()
    require(not destination.exists() and not destination.is_symlink() and destination.parent.is_dir()
            and destination.parent.resolve() == destination.parent,
            "new ordinary output in confined existing parent required")
    import z3 as z
    before = producer_identity(budget)
    checked = verify_program(program)
    image = emit_unverified_constant_division_object(
        checked, machine_plan=machine_plan, timeout_ms=budget.remaining_ms())
    proof = validate_constant_division_object(
        checked.canonical_bytes, image["object_bytes"], timeout_ms=budget.remaining_ms())
    require(proof["ok"] and proof["core_sha256"] == image["core_sha256"]
            and proof["artifact_sha256"] == sha256(image["object_bytes"]).hexdigest()
            and proof["scope"]["producer_used"] is False,
            "independent supplied-byte proof refused or is unknown")
    require(producer_identity(budget) == before and identity(budget) == proof["checker"]
            and _solver_identity(z, budget) == proof["solver"],
            "source or solver identity changed before publication")
    with tempfile.TemporaryDirectory(prefix=".hia-constant-divide-", dir=destination.parent) as directory:
        staged = Path(directory) / "module.o"
        with staged.open("xb") as stream:
            stream.write(image["object_bytes"])
            stream.flush()
            os.fsync(stream.fileno())
        published = False
        try:
            custody = publish_verified(staged, destination, image["object_bytes"])
            published = True
            require(producer_identity(budget) == before and identity(budget) == proof["checker"]
                    and _solver_identity(z, budget) == proof["solver"],
                    "source or solver changed during publication")
            verify_published(staged, destination, image["object_bytes"])
            budget.check()
        except BaseException:
            if published:
                withdraw_own_link(staged, destination)
            raise
    return {"schema": "hepta.hia.x86_64-constant-divide-verified-object.v1", "profile": PROFILE,
            "ok": True, "status": "verified_object_published_not_executed",
            "core_sha256": image["core_sha256"], "machine_plan_sha256": image["plan_sha256"],
            "artifact_sha256": proof["artifact_sha256"], "artifact_bytes": len(image["object_bytes"]),
            "text_bytes": len(image["text_bytes"]), "proof": proof, "custody": custody,
            "production_activated": False}
