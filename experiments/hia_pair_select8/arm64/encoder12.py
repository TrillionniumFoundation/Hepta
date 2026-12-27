"""Bounded HIA Core VM emission for one three-instruction AArch64 leaf."""
from hashlib import sha256
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View

SOURCE = Path(__file__).resolve().with_name("pair_select12.hepta")
SOURCE_SHA256 = "1ece6fbf019d845a5df05b7c66996daba396a4e025def177dff57d3673ea51eb"
CORE_SHA256 = "92f393ff644ae403fdffc3e508be724c94de790b14550a287eb5d19916cf1c18"
RELATIONS = ("eq", "ne", "lt", "le", "gt", "ge")


def _program():
    with SOURCE.open("rb") as stream:
        raw = stream.read(3272)
    if sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("unexpected AArch64 pair encoder source")
    program = assemble_program(raw)
    if sha256(program.canonical_bytes).hexdigest() != CORE_SHA256:
        raise ValueError("unexpected AArch64 pair encoder Core")
    return program


def encode(relation: int, direction: int) -> bytes:
    """Emit CMP W0,W1, CSEL W0,yes,no,cc and RET without executing the result."""
    if (type(relation) is not int or not 0 <= relation < 6
            or type(direction) is not int or direction not in (0, 1)):
        raise ValueError("invalid AArch64 pair request")
    request = bytes((relation, direction))
    vm = _Machine(_program(), max_steps=128, max_heap_bytes=0,
                  allocation_fail_at=None, max_call_depth=1)
    src = _Owner(-1, bytearray(request))
    dst = _Owner(-2, bytearray(12))
    scratch = _Owner(-3, bytearray())
    result = vm.invoke(vm.functions["f0"], [
        _View(src, False), _View(dst, True), _View(scratch, True)])
    if (result != [12] or len(dst.data) != 12 or src.data != request or scratch.data
            or vm.owners or vm.chains or vm.loans_started != vm.loans_ended):
        raise ValueError("AArch64 pair encoder did not complete its bounded write")
    return bytes(dst.data)
