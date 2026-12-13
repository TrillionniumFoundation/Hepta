# Native Core and explicit leaf-plan input owner

The source owner is examples/hia_bootstrap/scalar_leaf_input.hepta. Its first
function consumes a JSON array containing exactly two values: primitive Core
and its explicit v1 leaf register plan. It returns the original HIALFV01 frame
only after both subjects and their binding have been admitted in HIA.

This component is the predecessor of scalar_leaf_native.hepta. The existing
frame producer still checks inclusive register lifetimes and owns instruction
and ET_REL bytes. scalar_leaf_shared.hepta subsequently owns the strict
LEAF_LAYOUT ET_DYN image. Independently proving the resulting bytes and
integrating the Agent proof/lease lifecycle remain separate obligations.

## Closed admission

The Core subject retains the original leaf scope:

- Primitive program schemas v1 through v8; one function, one straight-line
  block, one u8 parameter and one u8 result, no effects, at most 64 operations.
- Exact root, function, block, instruction, parameter, attribute and return
  fields. Optional exports may be empty or name the sole function once.
- The optional v8 return_loans field is exactly [null]. Earlier schemas do not
  admit that field.
- ASCII Core identifiers have the existing 128-byte maximum and reject the
  __hia_ prefix. Function names also reject the current Core runtime names and
  the existing loader-reserved leaf names.
- Every SSA definition is unique. Every operand refers to an earlier value.
  The single returned value must be defined. All operation types and arities
  are checked. The only admitted operations are const, int.add.wrap,
  int.sub.wrap, int.mul.wrap, bit.and, bit.or, bit.xor and bit.not.
- Constants are actual JSON integers in 0..255. Negative zero is normalized
  like the original canonical JSON owner. Booleans, fractions and exponent
  spellings cannot stand in for integer constants.

The plan has exactly schema, profile, core_sha256 and value_registers. Its
schema and profile are the original v1 leaf constants. Every SSA value,
including the parameter, has exactly one rdx, r8 or r9 spelling. There are no
extra or implicit assignments. The 64-character lowercase Core digest must
match the SHA-256 of the actual Core's canonical JSON.

The image embeds the current native JSON parser, canonical key sorter and SHA
round algorithm. Python is a development-time source author and reference test
implementation. No host JSON normalization or host hash is accepted as a
runtime binding result.

The input owner admits complete explicit mappings; it does not infer an
allocation. The original frame producer independently rejects a mapping whose
inclusive lifetimes interfere, including a destination that overwrites an
operand at the current operation.

## Borrowed-buffer ABI

| Item | Bound or behavior |
| --- | --- |
| Input | JSON [Core, plan], at most 16,777,219 bytes |
| Each exact Core/plan JSON subject span | At most the original 8,388,608 bytes |
| Pair decoder node allowance | 524,289, comprising two original 262,144-node domains and the array root |
| Pair decoder depth allowance | 65, allowing the pair wrapper around the original depth-64 subject domain |
| Output buffer | At least 16,777,216 bytes |
| Workspace | At least 67,125,248 bytes |
| Successful result | Exact returned HIALFV01 prefix, at most 4,288 bytes for Core identifiers |
| ABI refusal | 0xfffffffd before input or buffer effects |
| Malformed subject or binding | Non-success status; caller discards the whole temporary output buffer |

The output is private scratch during parsing and canonicalization. A
non-success result never authorizes publishing any of it. Successful publication
copies the completed private frame only after the digest matches. The original
frame producer and shared owner retain their separate before-output refusal
contracts.

The ordinary selfhost_exec delivery wrapper has its original 1 MiB buffers.
This larger borrowed-buffer owner is not mislabeled as a compatible replacement
for that wrapper. Its production caller must supply these declared buffers and
preserve failure-before-publication. No generic CLI limit was changed.

## Actual component controls

Run the source and Core VM controls with:

    python -B -m unittest -v \
      tests.test_hia_scalar_leaf_input_native.ScalarLeafInputSourceTests

With an explicit admitted prior compiler available, run the entire component
suite using a new evidence directory:

    HEPTA_HIA_LEAF_COMPONENT_COMPILER=/absolute/path/to/B3.flat \
    HEPTA_HIA_LEAF_COMPONENT_COMPILER_SHA256=<independent-compiler-pin> \
    HEPTA_HIA_LEAF_INPUT_EVIDENCE=/absolute/new/private/evidence \
    python -B -m unittest -v tests.test_hia_scalar_leaf_input_native

The fixture uses the existing compile_stage limits. It records actual compiler,
source and output pins and compile receipts. It compiles the input, original
producer and strict shared owner from their supplied sources.

The controls cover source equality and the unchanged compiler graph bounds,
actual Core VM canonicalization and digest refusal, all v1-v8 variants, optional
exports and v8 null return loans, key order and escaped ASCII, negative-zero
normalization, wrong Core and plan subjects, malformed Core fields/types/SSA,
duplicate keys, ABI and raw framing, all 64 operations and 128 identifier bytes,
the actual pair of two 8 MiB JSON subjects and each one-over refusal, and the
original native lifetime refusal. For all nine operation cases, the real input
owner's frames equal the independent original frame fixtures; actual ET_REL and
ET_DYN outputs pass the unchanged leaf ELF binder and execute every low-u8 input
with four high-u64 patterns, checking the complete returned RAX.

The recorded component run contains 11 passing methods and zero skips. Its
input owner has 52 functions, 842 blocks and 3,883 operations; every function is
within the original 256-block and 2,048-SSA ceilings.

Component observations retain all four false aggregate flags:
current_aggregate_source_qualified, whole_native_delivery_qualified,
native_leaf_byte_proof_qualified and agent_leaf_lifecycle_qualified. Reference
VM and Python byte checks are labeled as such. Joint source registration,
matching-source cold construction, a production caller, independent native
byte-proof and the complete installed lifecycle must qualify separately.
