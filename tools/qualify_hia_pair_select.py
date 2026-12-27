"""Build the HIA pair encoder, then independently prove its linked scalar output.

This is a separate Linux x86-64 research route. Its only caller input is HIA
assembly. The encoder executable is built internally from repository source.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.artifact_publication import publish_verified, verify_published, withdraw_own_link
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program import verify_program
from hepta.hia_program_native import _read_artifact, _run_logged
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, PAIR_ARTIFACT_PROFILE,
                                 _checker_source_identity, validate_safe_core_artifact)
from hepta.hia_safe_core_leaf_elf import PAIR_LAYOUT
from hepta.hia_scalar_leaf import _RESERVED_EXPORTS, _hosted_producer
from hepta.native_tool_identity import digest_executable

RELATIONS = ("eq", "ne", "lt", "le", "gt", "ge")


def request_for(program):
    """Project only an admitted comparison and the select operand order."""
    checked = verify_program(program)
    doc = checked.as_dict()
    if (checked.structured_bytes is not None or doc["schema"] != "hepta.hia.program.v9"
            or len(doc["functions"]) != 1):
        raise ValueError("one primitive v9 function required")
    fn = doc["functions"][0]
    name = fn["name"]
    if (name in _RESERVED_EXPORTS or doc.get("exports", [name]) != [name]
            or [p["type"] for p in fn["params"]] != ["u32", "u32"]
            or fn["returns"] != ["u32"] or fn["effects"] or len(fn["blocks"]) != 1):
        raise ValueError("one exported pure u32 pair required")
    block = fn["blocks"][0]
    if block["params"] != fn["params"] or len(block["ops"]) != 2:
        raise ValueError("expected two operations on entry arguments")
    comparison, selection = block["ops"]
    params = [p["name"] for p in fn["params"]]
    relations = ["compare." + item for item in RELATIONS]
    if (comparison["op"] not in relations or comparison["args"] != params
            or selection["op"] != "select" or selection["args"][0] != comparison["out"][0]["name"]
            or selection["args"][1:] not in (params, params[::-1])
            or block["term"] != {"op": "ret", "values": [selection["out"][0]["name"]]}):
        raise ValueError("expected comparison followed by selection of the original arguments")
    return checked, name, bytes([relations.index(comparison["op"]), int(selection["args"][1:] != params)])


def _link(directory, name, text):
    if type(text) is not bytes or not 1 <= len(text) <= 256:
        raise ValueError("invalid encoder result extent")
    obj = write_elf_object(text, [{"name": name, "offset": 0, "size": len(text), "global": True}], [])
    source, output = directory / "pair.o", directory / "pair.so"
    with source.open("xb") as stream:
        stream.write(obj)
    linker = Path(shutil.which("ld") or "").resolve(strict=True)
    identity = digest_executable(linker)
    cmd = [str(linker), "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
           "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both", str(source), "-o", str(output)]
    result = _run_logged(cmd, timeout=15, stdout_limit=65536, stderr_limit=65536)
    if result.returncode != 0 or digest_executable(linker) != identity:
        raise ValueError("link failed or linker changed")
    return obj, output, _read_artifact(output), identity


def _prove_and_publish(checked, name, request, text, encoder_hash, destination):
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".hia-pair-") as work:
        obj, stage, final, linker = _link(Path(work), name, text)
        validation = validate_safe_core_artifact(checked, obj, final, profile_version=3,
                                                 artifact_layout=PAIR_LAYOUT)
        expected = {"core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                    "object_sha256": sha256(obj).hexdigest(), "final_image_sha256": sha256(final).hexdigest(),
                    "entry_symbol": name, "foreign_buffer_exports": [], "artifact_layout": PAIR_LAYOUT}
        if (validation.get("complete") is not True or validation.get("ok") is not True
                or validation.get("status") != "smt_validated" or validation.get("profile") != PAIR_ARTIFACT_PROFILE
                or validation.get("subject") != expected
                or [(r["name"], r["result"]) for r in validation["obligations"]] != list(ARTIFACT_OBLIGATIONS)
                or validation["checker"]["producer_reemission_used"] is not False
                or validation["source_identity"] != _checker_source_identity()):
            raise ValueError("incomplete or mismatched pair validation")
        publish_verified(stage, destination, final)
        try:
            verify_published(stage, destination, final)
            if validation["source_identity"] != _checker_source_identity():
                raise ValueError("checker changed during publication")
        except BaseException:
            withdraw_own_link(stage, destination)
            raise
    return obj, {"schema": "hepta.hia.u32-pair-select-observation.v1",
                 "encoder_sha256": encoder_hash, "request": list(request),
                 "text_bytes": len(text), "linker_sha256": linker, "validation": validation,
                 "object_writer": "hosted", "encoder": "HIA", "target_executed": False,
                 "ordinary_agent_selection": False, "deployment_authority": False}


def build_pair(program, destination):
    from tools.hia_pair_select import build_encoder, encode
    _hosted_producer()
    checked, name, request = request_for(program)
    path = Path(destination).absolute()
    if path.exists() or path.is_symlink() or not path.parent.is_dir():
        raise ValueError("fresh shared object path required")
    with tempfile.TemporaryDirectory(prefix="hia-pair-encoder-") as work:
        executable = build_encoder(Path(work))
        encoder_hash = sha256(executable.read_bytes()).hexdigest()
        text = encode(executable, request)
        if sha256(executable.read_bytes()).hexdigest() != encoder_hash:
            raise ValueError("encoder changed during observation")
    return _prove_and_publish(checked, name, request, text, encoder_hash, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    _, receipt = build_pair(assemble_program(args.source.read_bytes()), args.output)
    print(json.dumps(receipt, sort_keys=True))
