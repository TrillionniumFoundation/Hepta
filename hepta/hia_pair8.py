"""Explicit Linux x86-64 producer for a pure two-u32 comparison and select.

Run the pinned encoder in the bounded HIA Core VM, frame its eight output
bytes as ET_REL and link a zero-import shared image. The returned bytes are
untrusted input to the separate Safe Core checker. This module never loads,
executes, publishes or grants authority to the generated function.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile
import time

from .hia_agent_assembly import assemble_program
from .hia_machine_elf import write_elf_object
from .hia_native_admission_io import regular_bytes, source_resource_path
from .hia_program import verify_program
from .hia_program_native import _host, _inspect_object, _read_artifact, _run_logged
from .hia_program_runtime import _Machine, _Owner, _View
from .hia_scalar_leaf import _RESERVED_EXPORTS, _hosted_producer
from .native_tool_identity import digest_executable

ENCODER_SOURCE = "examples/hia_bootstrap/pair_select8.hepta"
ENCODER_SHA256 = "17ac0ee70d478d609fd97901cd5a5d133b543978d5881dc201a112c652dcfc11"
_ENCODER_CORE_SHA256 = "384fa71aeeb5d67f6b95aefdb2fd29c49627bf27c87ecef1b32c04b5dd97579b"
_COMPARISONS = ("compare.eq", "compare.ne", "compare.lt", "compare.le", "compare.gt", "compare.ge")


class Pair8Rejected(ValueError):
    pass


def _require(ok, message):
    if not ok:
        raise Pair8Rejected("E_HIA_PAIR8: " + message)


@dataclass(frozen=True, slots=True)
class Pair8Build:
    object_bytes: bytes
    final_bytes: bytes
    text_bytes: bytes
    core_sha256: str
    input_sha256: str
    export: str
    request: bytes
    encoder_source_sha256: str
    linker_sha256: str


def request_for(program):
    """Recheck the original Core and derive both selectors from its SSA graph."""
    checked = verify_program(program)
    doc = checked.as_dict()
    _require(checked.structured_bytes is None and doc["schema"] == "hepta.hia.program.v9"
             and len(doc["functions"]) == 1, "one primitive v9 function required")
    fn = doc["functions"][0]
    name = fn["name"]
    _require(name not in _RESERVED_EXPORTS and doc.get("exports", [name]) == [name],
             "one public non-reserved entry required")
    _require([p["type"] for p in fn["params"]] == ["u32", "u32"] and fn["returns"] == ["u32"]
             and fn["effects"] == [] and len(fn["blocks"]) == 1, "one pure u32 pair required")
    block = fn["blocks"][0]
    _require(block["id"] == fn["entry"] and block["params"] == fn["params"]
             and len(block["ops"]) == 2, "two operations on the original parameters required")
    compare, select = block["ops"]
    params = [p["name"] for p in fn["params"]]
    _require(compare["op"] in _COMPARISONS and compare["args"] == params
             and select["op"] == "select" and select["args"][0] == compare["out"][0]["name"]
             and select["args"][1:] in (params, params[::-1])
             and block["term"] == {"op": "ret", "values": [select["out"][0]["name"]]},
             "expected compare, select the two original operands, then return the selection")
    return checked, name, bytes((_COMPARISONS.index(compare["op"]), int(select["args"][1:] != params)))


def _standalone():
    from .hia_compiler_producer import selected_compiler_producer
    from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
    from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
    from .hia_typed_workspace_producer import selected_typed_workspace_producer

    _hosted_producer()
    _require(all(get() is None for get in (selected_compiler_producer, selected_complete_pipeline_producer,
             selected_hosted_scalar_producer, selected_typed_workspace_producer)),
             "cannot replace an active worker producer")


def _source():
    try:
        raw = regular_bytes(source_resource_path(__file__, ENCODER_SOURCE), 3061)
    except (OSError, ValueError) as error:
        raise Pair8Rejected("E_HIA_PAIR8: pinned HIA source resource unavailable") from error
    _require(sha256(raw).hexdigest() == ENCODER_SHA256, "HIA encoder source differs")
    return raw


def _encode(request):
    _require(type(request) is bytes and len(request) == 2 and request[0] < 6 and request[1] < 2,
             "invalid pair descriptor")
    encoder = assemble_program(_source())
    _require(sha256(encoder.canonical_bytes).hexdigest() == _ENCODER_CORE_SHA256,
             "HIA encoder Core differs")
    # The private buffer entry accepts only local disjoint views. Caller data
    # supplies no capability, source text, code bytes or buffer length.
    vm = _Machine(encoder, max_steps=128, max_heap_bytes=0, allocation_fail_at=None, max_call_depth=1)
    src, dst, scratch = _Owner(-1, bytearray(request)), _Owner(-2, bytearray(8)), _Owner(-3, bytearray())
    result = vm.invoke(vm.functions["f0"], [_View(src, False), _View(dst, True), _View(scratch, True)])
    _require(result == [8] and len(dst.data) == 8 and src.data == request and not scratch.data
             and not vm.owners and not vm.chains and vm.loans_started == vm.loans_ended,
             "HIA encoder did not complete its bounded write")
    return bytes(dst.data)


def build_pair8(program, *, timeout_seconds=15, expected_linker_sha256=None) -> Pair8Build:
    """Produce immutable object and shared bytes for subsequent independent proof."""
    _require(type(timeout_seconds) in (int, float) and 0 < timeout_seconds <= 60,
             "expected a finite build budget in (0,60] seconds")
    deadline = time.monotonic() + timeout_seconds
    _standalone()
    checked, name, request = request_for(program)
    host = _host()
    _require(host["system"] == "Linux" and host["machine"].lower() in {"x86_64", "amd64"}
             and host["byteorder"] == "little"
             and all(host[k] == 64 for k in ("pointer_bits", "long_bits", "size_t_bits")),
             "Linux x86-64 LP64 required")
    text = _encode(request)
    obj = write_elf_object(text, [{"name": name, "offset": 0, "size": len(text), "global": True}], [])
    _require(not _inspect_object(obj, (name,))["undefined"], "any import is outside the pair profile")
    found = shutil.which("ld")
    _require(found is not None, "GNU ld is required")
    tool = Path(found).resolve(strict=True)
    digest = digest_executable(tool)
    _require(expected_linker_sha256 is None or (type(expected_linker_sha256) is str
             and expected_linker_sha256 == digest), "selected GNU ld differs before invocation")

    def run(*args):
        # Keep bounded capture's cleanup allowance inside our original deadline.
        budget = deadline - time.monotonic() - 3
        _require(budget > 0, "insufficient linker budget")
        return _run_logged([str(tool), *args], timeout=budget, _deadline=deadline,
                           stdout_limit=65536, stderr_limit=65536, env={"LC_ALL": "C"})

    version = run("--version")
    _require(version.returncode == 0 and version.stdout.startswith("GNU ld "), "GNU ld is required")
    with tempfile.TemporaryDirectory(prefix="hia-pair8-") as work:
        source, output = Path(work) / "pair.o", Path(work) / "pair.so"
        with source.open("xb") as stream:
            stream.write(obj)
        result = run("-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
                     "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both",
                     str(source), "-o", str(output))
        _require(result.returncode == 0 and _read_artifact(source) == obj, "object changed or link failed")
        final = _read_artifact(output)
    _standalone()
    _source()
    _require(digest_executable(tool) == digest, "linker changed during build")
    _require(time.monotonic() < deadline, "build deadline exhausted")
    return Pair8Build(obj, final, text, checked.sha256, checked.input_sha256, name, request,
                      ENCODER_SHA256, digest)
