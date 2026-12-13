# Typed HIA scalar module objects v1

This guide specifies a finite source-tree component. Qualification is bound to
an exact source tree and recorded separately; this declaration does not establish
a qualification result. The separate keyword-module bundle has two fixed
relocations and is not this typed object interface.

## Supported slice

Profile: hia.scalar-module-slots.v1-linux-x86_64. Actual primitive Core v8,
pure effects(), one block, one unsigned/bool scalar result, up to 16 parameters.
Types: u64=1, usize=2, u32=3, u8=4, bool=5, u16=10. Operations: const,
int.add.wrap, int.sub.wrap, int.mul.wrap, bit.and/or/xor and direct call.
Bool supports constants, parameters, call and return. Resources/capabilities/
borrows/return_loans/effects/branches/multiple results/signed types/other ops
and all recursion are refused. HIA graph also refuses import cycles.

Unchanged per-object caps: 128 function records INCLUDING imports, 2048 SSA,
8192 instructions, 1536 blocks, 12000 fixups and 1 MiB input/output/workspace.
Graph's 1024-function and linker's 64-object capacities do not widen these.
The required aggregate control uses two real modules with 2 and 127 definitions
(129 total), plus one import in the caller. It links and executes the actual
cross-module call. This does not qualify arbitrary larger workspaces or a
self-host compiler containing general control flow.

## Native packet and safety preconditions

Original three-buffer byte ABI, full-width observed return. Valid stable
pairwise-disjoint buffers and no external mutation during the call are required.
The bridge allocates fresh buffers; this is trusted code custody, not a raw
pointer sandbox. HIA does discovery/semantics/size before the output-writing
pass. Refusal may change private workspace but leaves all output unchanged.

Eight little-endian u64 header words:
magic=ASCII HIAMODC1, version1, module_name_length, import_count0..127,
export_count0..128, nonzero assembly_length, zero, zero.
Then module bytes, all imports, all exports, exact HIA assembly.
Names are 1..128 complete ASCII identifiers. Full u64 values and bounds are
checked before narrowing; total frame<=1MiB.

Each import:21 u64 words(alias length,target module length,target function
length,parameter count,return type,16 parameter type slots), then the three
name byte strings. Unused parameter slots MUST be zero. Imports have no body.
Each export:two u64 lengths then local alias and logical external function name.
Native code resolves actual local definitions; re-exported imports and
duplicates refuse. Public scalar exports must be in this export set.

Private state is [1021888,1027264): fixed metadata,128 import offsets,
128x32-byte export records. Existing region layouts and1MiB bound do not change.

## HIA-owned final type match

Internal ABI: RDI→16-byte argument slots; RSI→result area. Real HIA calls emit
E8 plus an undefined symbol/PLT32 relocation with addend-4. Actual callees are
separately emitted HIA functions, never C/host calls or dummy bodies.

Internal names:
.hia_slots_v1_effect0.mLLLL<module>fLLLL<function>pNN<TT...>rTT
LLLL=four lowercase hex length digits, NN=two hex parameter-count digits,
TT=two hex type-code digits, parameters in order and final return code.
Lengths make the namespace unambiguous. Dot prefix cannot be a public Core
identifier. ABI/effect0 are fixed prefix; native HIA derives export suffixes
from actual parsed signatures and checks caller operands against declarations.
The SAME native naming code emits imports. Existing HIA ELF linker performs
complete-byte matching; different signatures/ABI remain unresolved.
Public SysV scalar wrappers keep their original names and a separate ABI.

Composing API consumes only its just-produced, pinned module objects, not
arbitrary ELF bytes presented as verified bodies. Existing generic linker
ability to consume other ELF inputs does not grant typed-module authority.

## Retained host boundary and admission

Existing native graph owns name/privacy/dependency policy. Existing whole-Core
admission checks real supplied definitions before mechanical per-module source
framing. Partial module text is NOT independently relabeled VerifiedProgram.
No fabricated import body enters verification. Python retains JSON/Core
admission, framing and file publication, not final type-interface matching,
instruction bytes, relocations or linking.

Three fixed selections(graph/object/linker) retain complete manifest/source/image
custody. Same compiler SHA is checked before any semantic/byte entry. Official
builder still requires matching-source cold. Ambient native helper selection
refuses; no ordinary MCP/default route is added. Build returns an UNEXECUTED
ELF with retained packets/objects/source identities.

## Required fresh qualification

Strict source/VM/generated identity/capacity controls; real HIA→HIA caller and
callee with undefined-symbol/RELA evidence and actual linked execution; changed
callee while caller object remains identical; native signature/ABI mismatch
refusal; private/unknown/cyclic/unsupported imports; full-width packet/output
atomicity; three-owner/compiler-before-entry and drift controls. Retain original
graph/linker ranges and matching-source cold within existing budgets. Full-u64
function results are observed separately from Linux's low-eight-bit process
exit: an owned two-second child uses the existing trusted RX loader on the
exact just-linked ELF, checks the fixed linker stub and unchanged public SysV
wrapper bytes, and calls that wrapper with a uint64 return type. The actual
cross-module 16-slot control passes 16 distinct u64 arguments, combines them
with ordered weights in the HIA callee, and checks the whole returned value;
the existing 17-parameter refusal is retained. This is a
finite owned-artifact test, not an arbitrary ELF loader or sandbox. Current
keyword/packet/six-owner results do not qualify this new component.

## Reproduce the separate controls

Run the strict Source class before cold. Native controls require a newly
completed cold report for the same complete source contract; no parent result
or development compiler is accepted by this entry.

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_scalar_modules_native.ScalarModuleSourceTests
python -B tools/replay_hia_selfhost_cold.py --output /absolute/new/hia-cold.json
HEPTA_HIA_SCALAR_MODULES_COLD_REPORT=/absolute/new/hia-cold.json \
HEPTA_HIA_SCALAR_MODULES_FIXTURE_EVIDENCE=/absolute/new/scalar-module-fixture \
python -B tools/run_hia_unittest_gate.py tests.test_hia_scalar_modules_native.ScalarModuleNativeTests
```

The actual source-tree command is `python -m tools.compile_hia_scalar_modules`,
with source/output/entry and each of graph/object/linker manifest plus SHA256.
These are operator inputs, not added ordinary MCP caller fields. The package
resource inventory includes the HIA source and Python adapters; an installed
whole-workspace build is not established by this source-tree qualification.
