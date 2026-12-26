"""Independent v3 frame for explicit u8 immediate and scaled-address forms.

The old HIALFV01 and HIALFV02 frames and producers stay closed. This serialization vocabulary
does not decide whether a constant can be embedded or select an instruction.
The HIA v3 producer independently checks every semantic choice.
"""
from .hia_scalar_leaf_protocol import (
    ABI, BAD, HEADER_BYTES, MAX_FRAME, MAX_NAME, MAX_OPS, OPCODES,
    OUTPUT_BYTES, RECORD_BYTES, TARGET, VALUE_REGISTERS, WORKSPACE_BYTES,
)

MAGIC = int.from_bytes(b"HIALFV03", "little")
FRAME_VERSION = 3
PLAN_SCHEMA = "hepta.hia.scalar-leaf-plan.v3"
PROFILE = "hepta.hia.pure-u8-sysv-leaf.x86_64.v3"
INSTRUCTION_PROFILE = "hia.safe-core.pure-u8-scalar-leaf.scaled-address.v1"
PRODUCER_PROFILE = "hepta.hia.native-pure-u8-leaf-producer.x86_64.v3"
MANIFEST_SCHEMA = "hepta.hia.native-scalar-leaf-producer.v3"
CONSTANT_FORMS = {"materialize64": 0, "embedded_only": 1}
OPERATION_FORMS = {"register": 0, "rhs_simm8": 1, "rhs_simm32": 2,
                   "sum_lea": 3, "rhs_scale_lea": 4}

# Header words and record words 0..4 retain their v1 meaning. Record word 5
# is the explicit form tag: a constant uses CONSTANT_FORMS, another operation
# uses OPERATION_FORMS. Record words 6 and 7 remain zero. All definitions,
# including embedded constants, retain explicit inclusive register lifetimes.
