# Explicit hosted ARM64 guarded read-only byte leaf object

This bounded profile extends neither the existing scalar leaf/internal-call
module nor generic CLI/Agent/Worker/Runtime/native helper routes. It accepts
only the exact ordinary primitive v8 read-only guarded-byte source shape
shown in `tests/fixtures/hia_arm64_readbuf_leaf/read_byte.hepta`.

## Scope and ABI

- One ordinary public function with `(readbuf, usize) -> u32`, exact
  read/trap effects, three blocks. Entry obtains `buffer.len`, compares the
  unsigned index < length, and branches with the original loan/index. Success
  reads exactly one byte, zero-extends it to u32; miss returns the exact
  source constant sentinel in [256,65535] without accessing memory. No
  arbitrary CFG, unguarded load, writes, other resources, loan returns,
  ownership transfer, FFI, calls, or returned pointer/length. A Core
  `buffer.load` without a dominating bound guard can trap, and is **not**
  accepted or rewritten as a successful byte read. In this admitted shape
  its own branch excludes that trap on valid Core inputs.
- Public AAPCS64 ABI: X0 readonly byte pointer, X1 LP64 u64 length, X2 usize
  index; X0 packs ABI status high32 and Core u32 low32. This preserves the
  existing explicit Linux borrowed-byte convention for one readonly range
  and chosen maximum extent 4096. Numeric guard precedence: extent >4096
  gives ABI_EXTENT=1, otherwise nonempty null gives ABI_NULL=2, otherwise
  nonempty pointer+length unsigned overflow gives ABI_ADDRESS=3. Refusal
  returns status<<32 without reading bytes. Empty ranges allow a null
  pointer; the actual Core branch yields the sentinel. There is no alias
  status/check for one immutable readonly range.
- **Numeric validity is not pointer provenance or liveness.** An admitted
  nonempty numeric range must actually name caller-owned live readable
  immutable bytes for the entire synchronous call. Valid LR, unchanged
  executable object text and ordinary calling convention are external
  premises. Concurrent writes, invalid or tagged addresses, process faults,
  speculative memory behavior, ownership authentication, OS mapping and
  complete language/ABI safety are not established.
- Hosted emitter directly writes A64 compare/branch/ADD/LDRB/MOVZ/RET bytes
  for separate ordinary macOS Mach-O or Android ELF objects, one complete
  public symbol, no relocations/imports, no frame or stack access, no stores,
  no calls, no assembler/LLVM/external linker in emission. A separate
  supplied-object parser/decoder with finite path execution and an arbitrary
  SMT byte array proves complete numerical path coverage, packed all-input
  Core/ABI result, zero-read refusal/miss or exactly one in-range byte load
  at pointer+index, no stores, and preserved modeled integer callee/LR state
  with no SP access. Missing/inconclusive/refuted proof never permits
  publication. The proof is an identified trusted Python/Z3 model, not a
  full ARM ISA theorem or pointer-provenance proof.
- Explicit proof-gated API publishes only a new object under an ordinary
  existing parent directory. It neither loads nor executes, changes a
  default profile, nor enables any installed native route.

## API

```python
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import (
    build_arm64_readbuf_leaf_object, validate_arm64_readbuf_leaf_object,
)
raw = assemble_program(Path("tests/fixtures/hia_arm64_readbuf_leaf/read_byte.hepta").read_bytes()).canonical_bytes
receipt = build_arm64_readbuf_leaf_object(raw, "read.o", target="arm64-apple-macos13")
assert receipt["ok"]
proof = validate_arm64_readbuf_leaf_object(raw, Path("read.o").read_bytes(),
                                          target="arm64-apple-macos13")
assert proof["ok"]
```

The separate Android target is `aarch64-linux-android`.

## Finite local tests

Exact Mac object SHA-256 `dc8b18a8e1b7bc2ccaa99650b928cb8a2cff397357fec7e5ce6230d384106e95`;
Android object SHA-256 `1d06dd6b39f39f5759d1a3da35d1442972b2424c8b62906a8e97d5f464a3b5a5`.
Both were proved on all numerical inputs against the symbolic caller byte
array, four UNSAT counterexample obligations each. Seven valid-word semantic
mutations per target were SAT-refuted (extent, carry/guard, byte address,
sentinel, packed status); malformed/reordered flow, caller stores, stack/
nonvolatile access or wrong RET refused. Other shapes, helper selection,
mismatched proof and publication refusal tested.

Existing original Linux x86-64 direct borrowed-byte ABI, using the same
guarded Core and extent manifest, was executed against 93 cases: 88 live
allocated-array cases with unchanged full bytes and surrounding canaries,
plus five explicit null/empty/extent status cases. No fabricated overflow
pointer was physically dereferenced or passed. This is original Linux ABI
reference execution, not execution of the new ARM object.

The included optional finite Mac observer uses the existing exact direct
integer ABI/loaded-span observer with a real private guard-backed read-only
allocation and the same 93 safe cases. It checks unchanged every input
byte and surrounding canaries, direct scalar result and SP/x18/x19–x29 on
all calls, and full linked/loaded code bytes before/after. Native eligibility
and actual results remain separate from the object proof.

Residual: actual target-specific linked/loaded verification, general guarded
CFG and multi-read/multiple-readbuf/mutable exclusive alias rules, typed
loan/owner resources, pointer/provenance enforcement beyond numeric guards,
full native ABI, installed and agent/runtime selection, native selfhost and
production release. No absolute safety claim.
