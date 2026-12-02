# HIA-owned proof for a bounded pure call closure

The separately selected native verifier proves every supplied internal function
and its public wrapper for all admitted inputs. It removes the hosted ELF parser, machine executor, Core formula builder,
bit blasting and solver from this proof path. The separately selected canonical
native ELF binder and its stricter admitted layout are documented in
[HIA_NATIVE_CALL_ELF_BINDER.md](HIA_NATIVE_CALL_ELF_BINDER.md).
It does not yet qualify the installed native MCP service or authorize adoption.

This is a component successor to
[the independent supplied-byte call checker](HIA_PURE_ACYCLIC_CALL_MACHINE_PROOF.md).
The original single-function profile and its refusal policy are unchanged.

## Native ownership and remaining host roles

| Responsibility | Owner in this component path |
| --- | --- |
| Decode actual object-bound final x86-64 text | Original HIA safe-core decoder |
| Check function partition, CFG/call DAG and actual call targets | New HIA call projector |
| Execute symbolic machine paths, vector ABI, call and return frames | New HIA call projector |
| Build the original Core functions' formulas and pure call summaries | Original HIA CNF component |
| Construct cross-model obligations, bit blast, solve SAT/UNSAT, check SAT word witness | Original HIA CNF component |
| Format retained exact SMT queries | Original HIA decoder formatter |
| Parse/admit Core and marshal its closure | Python, still hosted |
| Bind complete ELF sections, relocations, dynamic exports and actual symbol extents | New HIA canonical multi-function ELF binder |
| Select and bind native images, orchestrate each obligation and retain files | Python, still hosted |
| Load the sealed image and observe actual mappings/GOT/RX bytes | OS dynamic loader and Python observer, still hosted |
| Package recipe, service proof wire, native worker replay and adoption | Existing native service; this new profile is not connected yet |

The wrapper reports every remaining hosted role. It requires all four
source-bound native component types and refuses absent or unsupported images.
It accepts only native circuit SAT/UNSAT discharge; finite word-table
enumeration is rejected. A serialized report never becomes proof authority.

## Call/frame model

The existing profile admits 2–8 unsigned pure Core functions and one public
wrapper, up to six arguments and one result. The native component adds explicit
bounds of nine frames, four levels of machine branching, 256 word-circuit nodes,
16 KiB abstract stack and 65,536 instruction steps across paths. Larger or
unsupported programs are refused without a host fallback.

The native decoder reads actual final text independently bound to the retained
object's relocation records. The request transports decoded instructions,
function extents, argument/result widths and Core call multiplicities. HIA
checks the complete text partition, actual call inventory and target starts.
A Kahn pass checks each function's machine CFG; a separate closure check rejects
recursive or disconnected call graphs. This permits acyclic backward physical
branch layouts without permitting a loop.

Every activation owns its own visited bitmap, so repeated calls to one callee
do not share execution state. A call must have correctly aligned stack, an
admitted caller-owned input/output vector, disjoint vector ranges and no alias
with any active return-address slot. The frame records the exact return PC,
stack pointer and register state. Return checks preserve the callee-saved
registers, restore the matching caller, and require canonical typed results.
Malformed target, frame, alias or control flow is a refusal.

Canonical range inference is conservative. Literal, boolean, AND, OR/XOR and
conditional nodes have explicit possible-bit bounds. A logical shift uses a
bound only for a literal shift count below 64. Left-shift inference first masks
bits that would be shifted out, avoiding overflow in the checked HIA authoring
arithmetic. Unknown nodes retain the full 64-bit bound. This handles the actual
emitter's SHL/SHR narrow-type normalization without assuming that a producer
followed it.

## Five obligations for each real function

Every internal function gets a fresh root proof using its typed vector ABI.
The public wrapper gets a separate SysV AMD64 root proof over the actual wrapper
bytes. Each root runs the original five obligations: nonvacuous caller contract,
memory bounds, stack/ABI restoration, every input reaching a terminal model
outcome, and Core-to-machine return/abort/caller-byte equivalence. Native frame admission discharges the closed stack/vector
safety reductions; the independent HIA Core and machine formulas discharge the
semantic obligations.

A compensating caller cannot hide an incorrect private callee because the
callee is also proved independently. Original Core callees are projected in HIA;
no producer-created summary is accepted. Native SAT results retain the exact
query and a checked word witness. SAT at a required UNSAT obligation remains a
refutation.

## Actual Linux component evidence

The retained ROG receipt is
[hia-native-pure-call-proof-rog-20261202.json](receipts/hia-native-pure-call-proof-rog-20261202.json).

The HIA source was compiled by the previously cold-qualified original-83 B3,
SHA-256
acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9.
That compiler source is explicitly separate from the new checker development
source; this receipt is not a new qualification of the common release.

The original nine component controls passed with system Python -I -S -B, no Z3
module loaded and guarded hosted semantic entries disabled. The original
15 hosted controls also passed after the explicit native loaded-observer
selection was added.

Controls include repeated/nested calls, u8/u16/u32/u64 inputs, callee branching
and aborts, wrong private returns and compensating callers, a consistently
relocated wrong target, return-address writes, callee-saved clobber, stack
misalignment, input-vector aliasing, recursion/cycles and malformed native
frames. Three semantic mutations produced native SAT refutations. The suite
retained 195 exact queries totaling 898,610 bytes.

Fresh native proof runs before and after actual loading/execution. The observer
checks the complete sealed file, all three function extents, all 336 RX bytes,
actual mapping inode/offset/permissions and the resolved abort GOT. The 256
u8 ABI executions are supplementary execution evidence. A private callee COW
mutation is refused despite an unchanged sealed file and a fresh valid file
proof; the mutated product code is never invoked.

## Reproduction and CI boundary

The qualifier tools/qualify_hia_safe_core_calls_native.py requires a clean exact
checker commit and a separate clean exact compiler-source checkout with a
complete original native cold report and location index. It admits the compiler
through read_cold_build_inputs, captures its native/host source custody,
compiles all four HIA components with the original 20-second component deadline
and one-MiB compiler workspace, then runs the 19 guarded ELF, operand and semantic controls. Both source
checkouts and the complete compiler/cold custody are read back at termination.

The independent workflow selects compiler source
458e7b1d74dc3b8d31c19e853b1b0956298516ba, runs its complete original 180+3
cold gate and retains failures. If that original gate exceeds its unchanged
budget on a cloud runner, native component execution remains blocked; neither
a prior physical pass nor the development controls substitutes for it.

## Remaining path to the installed multi-module milestone

The installed native path still has single-function assumptions in
safe_core_binder.hepta, safe_core_machine_observe.hepta, core_proof_wire.hepta
and worker_machine_replay.hepta, and their authoring generators. The new
projector is not an installed release member, and the native worker cannot
consume this development JSON as a lowering certificate.

The complete function/relocation binding now runs in HIA for the canonical
profile. The next integration must move Core admission/closure transport and
per-function proof request/response inventory into the HIA-owned wire, bind the
new source and installed image into the same newly derived release, preserve
all refusal controls, then run the same-package workspace consumer through real
MCP verification, conditional adoption, restart, old request replay and rollback.
Until then, the existing required-proof refusal and retained old generation
remain authoritative.
