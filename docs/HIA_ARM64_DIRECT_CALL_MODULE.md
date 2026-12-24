# Explicit hosted ARM64 direct internal-call module object

An opt-in bounded extension to existing leaf-only ARM64 module objects, not a
change to leaf v1 or a generic CLI/Agent/Worker/Runtime/native-helper selector.
Supports macOS arm64 Mach-O objects and Android AArch64 ELF objects only.
Neither linking nor target execution is required for direct object production.

## Closed profile

- Immutable primitive v8 Core JSON; 2–4 ordinary public functions, one
  effect-free block per function, 0–3 u64 arguments, one u64 result, at most
  eight operations per function, at most two direct calls per function.
  Const and wrapping add/sub/mul are the only other operations. At least one
  internal call is required. The ordered call graph must be acyclic; unknown,
  recursive, external, hidden, imported, effectful, other-width, indirect or
  CFG control flow is refused. Ordinary Core admission is always reapplied.
- The hosted emitter directly writes A64 instructions and complete one-section
  objects. It spills u64 SSA values into a bounded 16-byte-aligned local frame,
  passes arguments via X0–X2, saves FP/LR, and resolves each internal BL's
  signed 26-bit word displacement from the actual output text offset to
  the complete local function start. No assembler, LLVM, external linker,
  relocation, target library, compiler fallback or hidden split object.
- Independent complete-object parser binds all public symbol extents and zero
  imports/relocations. A separate supplied-byte checker decodes every A64
  instruction, derives actual BL targets from the signed displacement,
  requires exact ordered Core call-target identities at function starts,
  refuses extra/indirect control transfers or malformed frame boundaries,
  recursively models actual nested register and stack state, and separately
  evaluates the Core call graph. This is a closed identified Python/Z3 model
  with existing independent leaf instruction decoder reused for non-BL words.
- Every public entry receives five retained SMT obligations (satisfiable caller
  precondition and four UNSAT counterexample obligations): owned aligned
  nonwrapping nested stack accesses, integer callee-preserved state including
  restored SP at every return, each nested BL return via restored LR, and
  full X0 equivalence to all-input Core call semantics. The caller provides
  a valid disjoint private 448-byte stack, aligned nonzero LR, and aligned
  unchanged mapped complete code. Data writes cannot touch saved FP/LR or
  active caller slots; local uninitialized load and escaping stack address
  are refused. No universal safety, whole ISA/ABI, FP/SIMD, interposition,
  unwind, exceptions, dynamic linker, final-image or loaded-memory theorem.
- Explicit public build requires successful independent proof before verified
  new-path-only artifact publication. Proof timeout bounds the proof, not
  the entire build process. Unsupported, refuted, late, unavailable and
  unknown never pass. Source/solver digests identify files, not live
  Python/native memory correspondence.

## API

```python
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import (
    build_arm64_call_module_object, validate_arm64_call_module_object,
)
raw = assemble_program(
    Path("tests/fixtures/hia_arm64_call_module/calls.hepta").read_bytes()
).canonical_bytes
receipt = build_arm64_call_module_object(raw, "mac-call-module.o", target="arm64-apple-macos13")
proof = validate_arm64_call_module_object(raw, Path("mac-call-module.o").read_bytes(),
                                         target="arm64-apple-macos13")
assert receipt["ok"] and proof["ok"]
```

The Android route is `target="aarch64-linux-android"`. The old module leaf
profile still rejects calls. No native helper selection, installed Worker/MCP
producer, machine plan or target executable is introduced.

## Exact bounded fixture evidence

Four public functions `alpha`, `beta`, `gamma`, `zeta`, four static BL
sites, forward and backward, depth four. The object text is identical on the
two targets: 424 bytes
`576e1a269951bfc35bdf4f21e5d210b6cc5ab6842156d109a398b56a6207d256`.
Original Mach-O object SHA-256
`7474dbd58ac0457a9fa91b5c60ce323fac1fdcf528ef3c55d1a061a178b3e83c`;
original Android ELF SHA-256
`e3e879e0f2fcb9c83cf56b8c7a1b9390a662b6f7a63bc19e87aaea65aa318d83`.
Four contiguous exact text extents: alpha [0,132), beta [132,208),
gamma [208,312), zeta [312,424). BL offsets/targets 44→208, 72→132,
252→132, 364→0; no relocations. Checker observed fixed nested stack peak
224 bytes from zeta, four dynamic calls and 125 executed model instructions.
Both full objects passed twenty obligations each, four SAT and sixteen UNSAT.
Six regression tests include both finite full objects, wrong BL target
(including another valid export, middle of function, self and out-of-range),
wrong saved LR/FP and local stack-record writes, valid arithmetic mutation
refutation, recursive/unsupported/native-selector refusal and proof-gated
atomic publication. No native device execution is claimed by these results.

Remaining qualification: linked/loaded-image branch-target/text preservation
on actual target ABIs, more parameters/types, recursive/control-flow calls,
privately scoped module symbols, external imports/relocations, resources,
machine-plan, native selfhost owners, installed producer/proof registry,
target packaging and full application deployment.
