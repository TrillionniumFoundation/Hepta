"""Versioned selfhost limits and separately retained module-object limits.

These values are substituted into the checked-in HIA source at authoring time.
Native successor compilers do not import this module or consult Python state.
"""

MAX_INSTRUCTIONS = 10240
MAX_CORE_NODES = 262144

# Independently versioned module-object owners retain their original record
# layout and limits; Selfhost-Core growth must not enlarge those tables.
MODULE_MAX_FUNCTIONS = 128
MODULE_MAX_BLOCKS = 1536
MODULE_MAX_INSTRUCTIONS = 8192
MODULE_MAX_RELOCATIONS = 12000
MODULE_RELOCATION_STRIDE = 24

# An instruction creates at most one relative call; each block creates at most
# two relative edge records. Each public scalar wrapper adds one call; the single
# optional shared chain destructor adds exactly two allocator calls. A nonfirst
# entry adds at most one prologue jump per function. This bound is
# independent of whether a particular maximum-sized module fits its output.
MAX_FUNCTIONS = 160
MAX_BLOCKS = 1600
RELOCATION_UPPER_BOUND = MAX_FUNCTIONS + MAX_INSTRUCTIONS + 2 * MAX_BLOCKS + MAX_FUNCTIONS + 2
MAX_RELOCATIONS = RELOCATION_UPPER_BOUND
RELOCATION_STRIDE = 16

# Conservative canonical JSON byte bounds for the fixed grammar. Reserve the
# entire 1MiB assembly input for identifier/literal payload bytes, rather than
# assuming historical short numeric names. ASCII names need no JSON escaping;
# each named occurrence and literal is already present in the assembly input.
# Remaining JSON syntax/field names/types fit 1024 bytes per function,1024 per
# block (at most16params/two16argument edges) and512 per operation (at most
#16arguments/three outputs/one attribute). Integer magnitudes are at most64bits.
# Each operation has at most 16 arguments, up to three scalar outputs and one attribute;
# buffer.try_new has two results and one argument; chain.try_push/chain.pop
# have three results, at most two arguments and no attributes. These also fit
# the same conservative 512-byte per-operation allowance.
# each block has at most 16 parameters and two 16-argument terminal edges.
CORE_BYTES_UPPER_BOUND = (1 << 20) + 1024 + MAX_FUNCTIONS * 1024 + MAX_BLOCKS * 1024 + MAX_INSTRUCTIONS * 512

# Authoring substitutions are explicit for both identities. The legacy module
# writers/readers themselves keep MODULE_RELOCATION_STRIDE=24; their retained
# base helpers must still receive their original geometry and admissions.
SELFHOST_LAYOUT = {
    "FBASE": 4096, "FSTRIDE": 320, "BBASE": 55296, "BSTRIDE": 320,
    "VBASE": 567296, "ARGS": 600064, "FIXBASE": 601088,
    "CBASE": 848896, "CSTATE": 874496, "CALL_GRAPH_BYTES": 26880,
    "CAPBASE": 875776, "KBASE": 821280, "CAPTMP": 926464,
    "QBASE": 926480, "ORIGINBASE": 928528, "BLOCKORIGIN": 822880,
}
LEGACY_MODULE_LAYOUT = {
    "FBASE": 4096, "FSTRIDE": 320, "BBASE": 45056, "BSTRIDE": 320,
    "VBASE": 536576, "ARGS": 569344, "FIXBASE": 570368,
    "CBASE": 858368, "CSTATE": 874752, "CALL_GRAPH_BYTES": 17408,
    "CAPBASE": 875776, "KBASE": 924928, "CAPTMP": 926464,
    "QBASE": 926480, "ORIGINBASE": 928528, "BLOCKORIGIN": 930576,
    "MAX_FUNCTIONS": MODULE_MAX_FUNCTIONS, "MAX_BLOCKS": MODULE_MAX_BLOCKS,
    "MAX_INSTRUCTIONS": MODULE_MAX_INSTRUCTIONS,
    "MAX_RELOCATIONS": MODULE_MAX_RELOCATIONS,
}

# Private header fields 64/72 use bytes. A count of 256 would wrap, so a later
# larger profile must explicitly migrate that representation before admission.
assert 0 < MAX_FUNCTIONS <= 255
assert SELFHOST_LAYOUT["FBASE"] + MAX_FUNCTIONS * 320 == SELFHOST_LAYOUT["BBASE"]
assert SELFHOST_LAYOUT["BBASE"] + MAX_BLOCKS * 320 == SELFHOST_LAYOUT["VBASE"]
assert SELFHOST_LAYOUT["VBASE"] + 2048 * 16 == SELFHOST_LAYOUT["ARGS"]
assert SELFHOST_LAYOUT["ARGS"] + 1024 == SELFHOST_LAYOUT["FIXBASE"]
assert SELFHOST_LAYOUT["FIXBASE"] + MAX_RELOCATIONS * RELOCATION_STRIDE == SELFHOST_LAYOUT["KBASE"]
assert SELFHOST_LAYOUT["KBASE"] + MAX_BLOCKS == SELFHOST_LAYOUT["BLOCKORIGIN"]
assert SELFHOST_LAYOUT["BLOCKORIGIN"] + MAX_BLOCKS * 16 <= SELFHOST_LAYOUT["CBASE"]
assert SELFHOST_LAYOUT["CBASE"] + MAX_FUNCTIONS * MAX_FUNCTIONS == SELFHOST_LAYOUT["CSTATE"]
assert SELFHOST_LAYOUT["CSTATE"] + MAX_FUNCTIONS * 8 == SELFHOST_LAYOUT["CAPBASE"]
assert SELFHOST_LAYOUT["CALL_GRAPH_BYTES"] == MAX_FUNCTIONS * MAX_FUNCTIONS + MAX_FUNCTIONS * 8
assert CORE_BYTES_UPPER_BOUND <= 8 << 20
