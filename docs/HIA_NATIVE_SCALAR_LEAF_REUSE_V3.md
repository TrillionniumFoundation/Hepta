# HIA-owned scalar leaf ABI and dying-LHS reuse v3

This is a separately selected native producer for
`hepta.hia.scalar-leaf-plan.v3`. Its committed HIA program admits the complete
explicit machine plan, computes last uses and writes every instruction and ELF
object byte. The host verifies the public Core input and serializes the
caller's choices. It supplies no allocation, liveness certificate or inferred
reuse decision to the HIA program.

An implementation and source checks do not qualify an executable producer.
Qualification requires a successful original cold replay for the exact current
source inventory, followed by the native and installed gates described below.
Every result belongs to its recorded source, compiler, environment and bytes.
An earlier revision's cold or hosted-producer result is not a native v3 result.

## Scope and explicit choices

The finite Core scope remains one effect-free function with a u8 parameter and
u8 result, a single straight-line block and at most 64 operations. Constants,
wrapping add/subtract/multiply, bitwise and/or/xor/not are the operation set.
Every SSA definition explicitly selects one of r8, r9, rdx, rdi or rax. The
plan also explicitly declares the SysV ABI parameter rdi and result rax.

Every constant selects `materialize64` or `embedded_only`; every other operation
selects `register`, `rhs_simm8` or `rhs_simm32`, together with `copy_lhs` or
`reuse_dying_lhs`. The immediate operations and literal bounds retain v2
semantics: add/subtract/and/or/xor with an earlier constant right operand,
0..127 for the signed 8-bit form and 0..255 for the signed 32-bit form.

For `reuse_dying_lhs`, the destination must equal the left operand's register,
and this operation must be that SSA value's actual last use. Returning the
value counts as a later use. Distinct live values cannot share a register;
the sole admitted shared lifetime endpoint is this explicitly marked dying
left operand and its new destination. Reusing a right operand alone, or
clobbering a left operand used later, is refused. `copy_lhs` requires a distinct
destination from the left operand. A value used as both operands may be reused
when it dies at that instruction. HIA performs the complete last-use scan
before checking those conditions.

Inclusive lifetimes still include embedded constants. An embedded constant may
be unused or used only as a selected immediate right operand; it cannot be
returned, used on the left, or consumed in register form. These restrictions
are checked directly by the native HIA producer from the frame.

The entry move is omitted only when the explicit incoming register is rdi.
The result move is omitted only when its explicit register is rax. The final
64-bit `and rax, 255` and `ret` always remain. An identity leaf can therefore be
eleven bytes; this lower bound belongs only to the separate v3 object inspector.
No implicit instruction search or automatic register allocation is introduced.
Fewer instructions or bytes alone do not establish a runtime performance gain.

## Closed v3 protocol

All words are little-endian u64. The header and each operation record contain
eight words. Value ID 0 is the parameter, and operation i defines value ID i.
The exact export-name bytes immediately follow the records, without padding or
trailing fields. The established name, buffer and object-layout restrictions
remain in force.

| Header word | Meaning |
| --- | --- |
| 0 | Magic `HIALFV03` |
| 1 | Version 3 |
| 2 | Operation count, at most 64 |
| 3 | Returned value ID |
| 4 | Export-name byte count |
| 5 | Explicit incoming value register |
| 6 | ABI parameter register; HIA requires exactly 7 (rdi) |
| 7 | ABI result register; HIA requires exactly 0 (rax) |

| Record word | Meaning |
| --- | --- |
| 0..4 | Opcode, destination register, lhs ID, rhs ID, literal |
| 5 for a constant | 0 = materialize64; 1 = embedded_only |
| 5 for another operation | 0 = register; 1 = rhs_simm8; 2 = rhs_simm32 |
| 6 for a constant | Exactly zero |
| 6 for another operation | 0 = copy_lhs; 1 = reuse_dying_lhs |
| 7 | Exactly zero |

The HIA program checks ABI words 6 and 7, reserved fields, opcode/form/reuse
tags, operands, constant uses, last uses and all register intervals before
writing output. Both output and workspace require at least 4096 bytes.
Refusal leaves the output bytes unchanged. Extra caller-buffer capacity is
not output authority and its unused tail remains unchanged.

The Python serializer requires a structurally complete, typed plan and exact
Core identity. Unknown register/form/reuse spellings become invalid native
tags, so the HIA admission path remains the semantic owner. The v1 and v2
wire, APIs, instruction generation and manifest schemas remain separate;
cross-version manifest selection is refused.

## Construction and explicit use

The builder consumes the successful current-source cold report and its actual
B3 compiler. The original cold deadline and cleanup limits are unchanged.
The HIA compiler emits both the flat producer and its syscall executable from
the committed source. The executable delivery header is the only source
change for that second image. Source, compiler, cold evidence and outputs are
read back for stability before publishing the producer manifest.

```sh
python -B tools/generate_hia_scalar_leaf_reuse_native.py --check
python -B tools/replay_hia_selfhost_cold.py --output /new/cold.json
python -B tools/build_hia_scalar_leaf_reuse_native.py \
  --compiler /new/cold.cold/qualification.evidence/B3.image.bin \
  --cold-report /new/cold.json --output /new/leaf-v3-producer
```

```python
from hepta.hia_scalar_leaf_reuse_native import emit_native_scalar_leaf_reuse

image = emit_native_scalar_leaf_reuse(
    core,
    machine_plan=explicit_v3_plan,
    manifest="/new/leaf-v3-producer/producer-manifest.json",
    manifest_sha256=operator_selected_manifest_sha256,
    timeout_seconds=10.0,
)
```

The manifest schema is `hepta.hia.native-scalar-leaf-producer.v3`; its profile
is `hepta.hia.native-pure-u8-leaf-producer.x86_64.v3`. The original total API
deadline includes Core admission, serialization, executable/source capture,
native execution, object inspection and final custody readback. There is no
hosted fallback. Exact source custody also applies to historical producers:
after source changes they must be rebuilt and pinned against matching cold
evidence. Historical byte compatibility does not authorize an old source pin.

The output instruction profile is
`hia.safe-core.pure-u8-scalar-leaf.abi-reuse.v1`. Before execution, independent
consumers must check the supplied object and linked artifact against Core using
that explicit profile and `LEAF_LAYOUT`, then bind the proof to the actual
loaded mapping. An emission receipt is not an execution authorization.

## Native and installed qualification

```sh
HEPTA_HIA_SOURCE_BUILD_COLD_REPORT=/new/cold.json \
HEPTA_HIA_LEAF_V3_EVIDENCE=/new/leaf-v3-evidence \
  python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_scalar_leaf_reuse_native
```

The evidence directory must be new. The gate builds the actual native HIA v3
producer and v1/v2 regression producers from the same matching cold compiler.
Raw native frames exercise invalid ABI fields, constant reuse fields, tags,
lifetimes and lengths. Positive cases include all operations and five register
bindings, same-value operands, materialized left constants, both immediate
widths, and the maximum 64-operation chain.

The actual native output is compared to the separately checked hosted byte
reference. Its supplied object and linked artifact then receive fresh
independent proof queries with producer re-emission forbidden. Full live
executable bytes are bound before and after calls to the same loaded mapping.
Each positive case checks the complete 64-bit RAX for 256 u8 values and four
upper-bit argument patterns, for 1024 calls. A mismatched Core is independently
refuted before loading that candidate. The installed gate builds an sdist and
wheel, installs them outside the checkout, and emits, proves and calls an
actual v3 payload with authoring-tool imports forbidden.

The test supervisor rejects skips and incomplete suites. CI adds source and
post-cold native gates without changing historical limits or default compiler
selection. No new MCP profile is activated by this library API.

The public Core verifier, host transport and custody, builder, GNU linker,
SMT model/implementation, loader, operating system and hardware retain their
declared roles. This finite producer does not prove general compiler
correctness, arbitrary memory safety, whole-language safety, cross-platform
support or superiority over Rust/C++. Its ownership boundary closes this
specific machine-plan producer; remaining backend and runtime work must be
qualified separately.
