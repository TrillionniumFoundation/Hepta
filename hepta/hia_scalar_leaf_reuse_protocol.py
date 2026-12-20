"""Separate v3 frame for explicit SysV bindings and dying-LHS reuse.

This vocabulary only serializes caller choices. The HIA producer checks the
ABI tags, complete SSA references, last uses, forms and register interference.
Neither HIALFV01 nor HIALFV02 changes or accepts this frame.
"""
from .hia_scalar_leaf_protocol import (
    ABI, BAD, HEADER_BYTES, MAX_FRAME, MAX_NAME, MAX_OPS, OPCODES,
    OUTPUT_BYTES, RECORD_BYTES, TARGET, WORKSPACE_BYTES,
)

MAGIC = int.from_bytes(b"HIALFV03", "little")
FRAME_VERSION = 3
PLAN_SCHEMA = "hepta.hia.scalar-leaf-plan.v3"
PROFILE = "hepta.hia.pure-u8-sysv-leaf.x86_64.v3"
INSTRUCTION_PROFILE = "hia.safe-core.pure-u8-scalar-leaf.abi-reuse.v1"
PRODUCER_PROFILE = "hepta.hia.native-pure-u8-leaf-producer.x86_64.v3"
MANIFEST_SCHEMA = "hepta.hia.native-scalar-leaf-producer.v3"
VALUE_REGISTERS = {"rax": 0, "rdx": 2, "rdi": 7, "r8": 8, "r9": 9}
PARAMETER_REGISTER = 7
RESULT_REGISTER = 0
CONSTANT_FORMS = {"materialize64": 0, "embedded_only": 1}
OPERATION_FORMS = {"register": 0, "rhs_simm8": 1, "rhs_simm32": 2}
OPERAND_REUSE = {"copy_lhs": 0, "reuse_dying_lhs": 1}

# Header words 0..5 retain their v1/v2 representation. Header words 6/7 are
# the explicit parameter/result ABI registers and must be 7/0 respectively.
# Record words 0..5 retain their v2 representation. Record word 6 is the
# explicit operand-reuse tag for each nonconstant; constants require zero.
# Record word 7 remains zero. Every SSA definition, including embedded-only
# constants, keeps an explicit register and conservative inclusive lifetime.
