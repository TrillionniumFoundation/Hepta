# Current compiler finite CFG module profile

This independently named source profile connects the actual current compiler's
`f25` byte-emission function to its `f38` four-byte writer and `f39` four-byte
reader. It extends the earlier single-block budgeted word slice. It does not
change that earlier profile, the retained scalar/borrowed owners, their accepted
input domains, or their qualification evidence.

The fixed original input is `examples/hia_bootstrap/selfhost.hepta`, 477,114
bytes, SHA256 `07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f`,
Git blob `939ff2b759465793faab3d48725ef51a84fb9028`. The source projection first
uses the existing assembly parser and complete Core verifier on all 127
functions. It then retains the exact three-function dependency closure and the
full original function bodies, parameter names/types, results, effects and
import interfaces. No stub body replaces a call.

## Exact slice and independent interfaces

| Module | Original function | Blocks | Operations | Parameters |
| --- | --- | ---: | ---: | --- |
| `compiler_emit_byte` | `f25` | 5 | 17 | `mutbuf, mutbuf, u64` |
| `compiler_u32_write` | `f38` | 1 | 25 | `mutbuf, u64, u64` |
| `compiler_u32_read` | `f39` | 1 | 27 | `mutbuf, u64` |

All return one `u64` and declare `read, write, trap`. In the root's real source,
both imported calls borrow its second resource origin. The original root writes
through its first resource only on the corresponding conditional path. The
complete source is admitted again when checking the projection and requests;
an editable JSON record or Python dataclass is not an admission capability.

The source API is `hepta.hia_current_budgeted_cfg_contract`:

- `project_current_compiler_cfg_slice(source_bytes)` returns the full canonical
  Core and exact dependency projection.
- `check_current_cfg_projection(source_bytes, projection_bytes)` regenerates
  and compares that complete relation.
- `prepare_current_cfg_object_requests(source_bytes, projection_bytes)` emits
  three independently framed module requests and the explicit call contract.
- `check_current_cfg_object_requests(...)` compares the complete regenerated
  requests, including budget, exact imports and unexecuted status.

The command `tools/prepare_hia_current_budgeted_cfg_requests.py --source PATH
--projection PATH --output PATH` uses that same API and creates a new result
exclusively. Its `--check` mode compares an existing result. It does not run any
compiler image, VM, object, linker, produced ELF or installed tool.

The machine component interface is separately named
`hia.current-budgeted-cfg-slots.v1-linux-x86_64`. It uses the input schema
`hepta.hia.bc-json.v1`, packet magic `HIACBC01`, link magic `HIACCL01`, descriptor
magic `HIACCA01`, ELF flag bytes `HCC1`, and internal namespace
`.hia_budget_cfg_slots_v1.`. The public root prefix explicitly includes `m77`:
`.hia_budget_cfg_v1_m77_r1_e0e_p`. Old word and borrowed objects/manifests do not
become compatible by sharing a calling convention or a source hash.

## Finite control flow and resource relation

The new object owner accepts one to five blocks per function in explicit
topological declaration order. The entry is first; all blocks must be reachable;
every edge is strictly forward. The complete original limits of 128 function
records, 1,536 total blocks, 256 blocks per function, 16 parameters, 2,048 SSA
names, 8,192 instructions, 262,144 Core nodes and 12,000 relocations remain
unchanged. This new profile's five-block subset is narrower than those global
bounds. It does not implement general cyclic CFGs or recursive module graphs.

Each function has one or two leading `mutbuf` parameters followed only by
`u64` parameters. Every block retains that same number and order of mutable
origins as its leading parameters; later block parameters may be `u64`, `usize`,
`u8` or `bool`. A value must be defined in the current block. No instruction in
this profile creates a resource value, transfers ownership or returns a loan.
Every edge checks the complete target signature and forwards each resource
origin in its exact original ordinal position. Duplicate mutable arguments are
rejected. Imported calls check actual full parameter/result/effect signatures;
they may receive the root's second descriptor without inventing a new origin.

Edge transfer follows the retained current compiler's parallel-copy mechanism:
all source argument words enter separate 16-byte staging slots before the first
target SSA slot changes. Both words of each descriptor move together. The
selected branch executes only its own transfer. Local block relocations retain
the previous finite-CFG owner's complete function/block extent checks; imported
function relocations retain the existing typed-symbol and ELF link checks.

These facts establish a **symbolic source origin relation**. They do not prove
that two caller-provided pointer/length intervals are physically disjoint,
allocated, live or exclusively owned. Those preconditions remain the
responsibility of an explicit trusted calling boundary. This profile creates
no such final-target execution boundary and provides no target execution API.

## Memory and call-budget semantics

The writer retains the original sequential byte stores. Each store checks its
own descriptor's unsigned index bound before pointer addition and writing.
Earlier stores remain visible if a later source operation traps; no combined
four-byte check changes that behavior. Byte loads retain their original guards.
The optional little-endian word load retains the original index and remaining
length guards. Checked left/right shifts retain the `count < 64` test and UD2
trap, and the right shift remains unsigned. Comparisons used by the actual
root are unsigned `u64` equality and greater-than, producing a boolean.

The exact current `function_start`, `frame` and `copy_argument` source
definitions are reused. Internal calls use RDI for argument slots, RSI for the
result pointer and RDX for the current budget. Before stack probes or user
memory effects, the callee verifies and subtracts
`((frame_bytes + 16) << 9) | 1`, then saves the remainder at `rbp-16`. The
original depth bound is 256 and private stack bound is 6 MiB. This bounds the
active call path; it is not accumulated execution fuel across sibling calls.

Only the explicit 18-byte public wrapper initializes the fixed budget. Internal
cross-object calls reload the caller's already-debited remainder and cannot
refill it. The public descriptor specifies two leading `mutbuf` parameters;
the OS entry remains a trap. Object input/output is bounded by the existing
1 MiB limit; link input/output by 8 MiB and link workspace by 16 MiB.

## Validation boundary

The three normal Python authors are explicit new source files:
`generate_hia_current_budgeted_cfg_frontend.py`,
`generate_hia_current_budgeted_cfg_object.py`, and
`generate_hia_current_budgeted_cfg_linker.py` under `tools/`. Their ordinary
no-argument mode writes the corresponding HIA source; `--check` verifies exact
normal output. The shared author preserves the original capacity checks.

Source/data tests in `tests/test_hia_current_budgeted_cfg_profile.py` cover the
actual complete compiler relation, exact imports and calls, resource-edge
ordering/rejections, current budget definitions, parallel staging, checked
shift/byte-store guards and independent descriptor identity. They never import
or call the new native image adapter and never run a VM or target machine code.

Normal authoring and complete Core admission establish that the HIA owner
sources are accepted source programs. They do not establish that the owners
have been compiled, that the three-module objects have been emitted or linked,
or that the final module entry has been executed with correct results. Separate
actual producer/image bindings and original component receipts are required
for those later stages. No old single-block success, source manifest or hash
is transferred as that qualification. Main/release packaging, whole-compiler
closure, physical ownership and whole-machine formal safety remain separate.
