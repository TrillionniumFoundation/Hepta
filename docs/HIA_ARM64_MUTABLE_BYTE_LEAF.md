# Explicit hosted ARM64 guarded exclusive mutable byte leaf

A separate opt-in bounded extension after the explicit guarded readonly byte
leaf; no existing scalar, call-module, readonly, generic CLI, Worker, MCP,
Runtime or native helper profile is changed.

## Exact guarded source and ABI

Only the ordinary primitive v8 one-function three-block shape in
`tests/fixtures/hia_arm64_mutbuf_leaf/write_byte.hepta` is admitted:
`(mutbuf, usize, u8) -> u32`, write/trap effects. The original Core unsigned
index < buffer.len test passes the unchanged loan, index, byte to a
single `buffer.store` then returns source u32 zero; the miss returns the
exact source-defined u32 sentinel in [256,65535] without accessing memory.
A raw unguarded OOB store can trap in Core and is not admitted or rewritten
into a successful store. No other read/write, CFG, calls, allocations, resource
constructs, ownership transfer, additional loan, aliases, returned loan or
foreign object is admitted.

Public AAPCS64 ABI matches the existing explicit Linux borrowed-byte wrapper
for one exclusive mutable range and chosen max extent 4096: X0 pointer to
mutable bytes, X1 LP64 uint64 length, X2 usize index, X3 low8 value (upper bits
do not determine the byte), X0 returns packed ABI high32 / Core u32 low32.
Extent >4096 returns ABI_EXTENT=1; else nonempty null returns ABI_NULL=2;
else nonempty pointer+length wrap returns ABI_ADDRESS=3. Rejected calls return
status<<32 with **zero reads or stores**. Empty length allows null and yields
the Core miss sentinel. Numerically valid ranges enter the exact Core index
guard. There is no alias check for this singleton range; that is not a general
permission to share a mutable allocation.

Caller must provide a live allocated writable exclusive immutable-address
byte range throughout the synchronous call (no concurrent aliasing/read/write,
ownership transfer or lifetime authentication). Numeric checks do not prove
pointer provenance, liveness, allocation ownership, tags or OS mapping.
A valid aligned LR and unchanged mapped complete text are separate premises.

The hosted emitter directly writes bounded A64 numeric guards, one STRB
low-byte form, constant result and RET; one complete ordinary Mach-O (Mac)
or ELF64 (Android) object, no imports/relocs/stack/frame/allocation/calls,
external assembler/LLVM/linker/fallback in emission. The independent supplied
object parser/decoder explores all actual forward paths with an arbitrary
SMT byte array and proves five UNSAT counterexample obligations:
complete numeric path coverage; exact all-input packed ABI/Core result;
**whole caller memory equals exactly Store(original, pointer+index, low8(value))
on valid in-range branch or equals original memory on every refusal/miss**;
exactly one bounded store or none with no caller reads, and modeled
callee-preserved integer/LR state, no SP access. No general ownership,
whole ABI/ISA, mapped-memory provenance, speculation/fault, exception,
unwind, application or universal safety theorem.

New-path-only object API is gated on independent actual supplied-byte proof;
invalid/inconclusive/unavailable proof never authorizes publication or execution.

```python
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_arm64_mutbuf_leaf_object, validate_arm64_mutbuf_leaf_object
raw = assemble_program(Path("tests/fixtures/hia_arm64_mutbuf_leaf/write_byte.hepta").read_bytes()).canonical_bytes
receipt = build_arm64_mutbuf_leaf_object(raw, "write.o", target="arm64-apple-macos13")
proof = validate_arm64_mutbuf_leaf_object(raw, Path("write.o").read_bytes(), target="arm64-apple-macos13")
assert receipt["ok"] and proof["ok"]
```

Android target is `aarch64-linux-android`. Other targets, helper selections
and arbitrary borrowed Core continue to be refused by this profile.

## Finite verification

Original two complete direct objects: Mac Mach-O SHA-256
`77974a6148dcb982829172b7986f80dddc16adc01bc0c6e34707de7efc8fe2a0`,
Android ELF SHA-256 `b7a6c4168e2914cde27dbf528d411d7f2b640d6bb46737818589eadf641baadc`.
Five UNSAT counterexample obligations per object. Nine valid-word semantic
mutants per target (numeric bounds, carry, address, source byte, result,
miss/status) SAT-refuted. Wrong store address/byte refuted by complete memory
array equality. Extra stores, loads, stack/nonvolatile, backward branches,
wrong RET, other CFG/permission/type shapes and publication paths refused.

Existing original HIA interpreter: 20 real internally owned 3-byte buffers,
mutable loan, call to exact original store Core, end loan, readonly readback,
end loan/drop owner; every expected byte/status matched and no live owner or
local loan remained. This is the original HIA Core interpreter oracle, not a
new Rust execution claim.

Existing original Linux x86-64 direct borrowed ABI using the same guarded
source and extent executed 93 safe cases: 88 real live allocated-pointer
inputs plus five explicit null/empty/extent cases. Twenty-seven in-range
stores changed exactly the selected byte; remaining 66 calls left the full
buffer unchanged. Every comparison included both surrounding canaries.
No fabricated overflow pointers were passed to actual native execution.
These are original Linux ABI reference invocations, not native ARM runs.

Optional actual Mac observer source uses original direct integer ABI and
loaded-span observer, one private guard-backed writable non-executable data
page, independently checks actual readable/writable data and no-access guard
regions, resets contents before each of the same 93 safe calls, compares every
byte and canaries after each, checks the exact loaded code before and after,
and unmaps only its own allocation. The safe raw register word can place
nonzero unused upper bits above the Core u8. Any actual target run has separate
custody and scoped outcome. No actual Windows, installed application,
Android JNI/Bionic/APK, general mutable/FFI, native ARM selfhost or whole
release qualification follows from these object proofs.
