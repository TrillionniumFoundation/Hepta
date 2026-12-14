# Owned buffers in the syscall-only executable profile

The `selfhost_exec` module can contain internal `buffer` owners as well as its
existing borrowed three-buffer entry. The HIA compiler emits the allocator and
release instructions directly into the static Linux x86-64 `ET_EXEC` image.
This image has an RX load segment and an RW nonexecuting stack, with no
`PT_INTERP`, dynamic loader, libc import, or foreign allocator shim.

The source support contract is a declaration bound to source bytes. It does not
assert that an arbitrary checkout or binary has passed qualification. A usable
compiler must still have a successful complete cold replay for its exact source
manifest; development seeds and partial tests do not satisfy that requirement.

## Allocation and release

For a nonzero size at most `2^63 - 1`, generated code invokes Linux `mmap` with
address zero, the requested size, `PROT_READ | PROT_WRITE`,
`MAP_PRIVATE | MAP_ANONYMOUS`, descriptor `-1`, and offset zero. The returned
descriptor contains the mapping base and the original requested byte length.
The kernel initially zeros the mapping, and HIA bounds use the requested extent,
including when the final page is only partly used.

A zero-size request creates a live empty owner without making a syscall.
`buffer.try_new` returns that owner and `true`. An oversized request or a Linux
error return in `[-4095, -1]` produces a live empty owner and `false` for
`buffer.try_new`; `buffer.new` traps with `UD2`. The code does not interpret a
valid address solely by whether its low bits look like a negative 32-bit value.

Dropping a nonempty owner invokes `munmap` with its mapping base and original
requested extent. Linux rounds the extent to page boundaries. An empty owner is
consumed without a syscall, and a nonzero `munmap` result traps with `UD2`.
The test for an empty owner uses its length, so a valid zero-address mapping
would still be released. Private allocations are separate from the fixed
three-megabyte input/output/compiler-workspace mapping of the executable filter.

The existing verifier still checks owner moves, drops, live descendants, CFG
joins, internal owned arguments and results, and formal-origin returned loans.
The existing frame slots retain values across the syscall's `RCX` and `R11`
clobbers. The source function, block, instruction, workspace, and transport caps
have not increased.

## Retained output profiles

| Output | Buffers | Chains | Allocator boundary |
| --- | --- | --- | --- |
| Flat `selfhost` | Borrowed entry buffers | Rejected | No owned allocation |
| `selfhost_elf` / explicit scalar exports | Owned and borrowed | Existing bounded support | Closed `calloc` / `free` imports |
| `selfhost_exec` | Owned and borrowed | Rejected, including dormant signatures | Emitted `mmap` / `munmap` syscalls |

This change does not add chain allocation to executables, a general foreign-call
interface, arbitrary path opening, persistent storage, an HTTP service, or a
secret-zeroization contract. `owner.drop` releases storage; callers that require
explicit clearing must do it before the drop. Signal/crash cleanup, constant-time
behavior, and an all-input compiler-refinement proof are not established here.

## Reproduction and finite qualification

The command sequence below reproduces the hosted source domain. In a native
source-domain checkout, the hosted contract writer deliberately refuses to
replace the native source contract. That checkout must use the original HIA
inventory/contract producer and native cold path described in
docs/HIA_MAIN_SOURCE_DOMAINS.md. The native contract is published from the
actual producer bytes; the reference support constructor is not a substitute.
Both domains require fresh qualification for their exact complete inputs.

For the hosted source domain, regenerate and verify the checked-in compiler
and source-bound contract, then run the references and complete cold replay:

```sh
python -B tools/generate_hia_selfhost.py
python -B tests/test_hia_selfhost_language_coverage.py --generate-inventory
python -B tools/generate_hia_selfhost_contract.py
python -B tools/generate_hia_selfhost_contract.py --check
python -B -m unittest tests.test_hia_selfhost_owned_exec tests.test_hia_selfhost_cli tests.test_hia_selfhost_contract.SelfhostContractTests
python -B tools/replay_hia_selfhost_cold.py --output /absolute/new/owned-exec-cold.json
```

The last path must be new. The cold driver exports the complete declared source
closure, starts without inherited seed/successor images or Python caches, builds
B0, and requires the existing B1/B2/B3 and modified-compiler controls plus every
registered qualification family. Its 180-second process budget and three-second
cleanup budget are unchanged. Owned executable checks run in the existing CLI
family for both the original and modified HIA compiler generations.

The new family establishes 39 independent Core observations before B0 and then
executes the corresponding native ELF files with an empty `PATH` and a
five-second per-program bound. They cover zero and page-boundary extents,
initial zero bytes, end-of-allocation writes, distinct owners, a live neighbor
after another owner is dropped, moves, CFG transfers, internal calls, tuples,
tail transfers, and loans returned from an owned parent. Eleven source-refusal
controls retain the flat/chain boundaries and ordinary lifetime/effect checks.

Two controls ask the actual kernel for 128 MiB under a child-only 64 MiB address
space limit: the fallible operation must return an empty owner and `false`, and
the required operation must trap. Independent Core runs inject an allocator
failure with a sufficient evaluator heap budget; they do not relabel a Core
budget exception as an allocation result. Another real limited process allocates
and drops one MiB 128 times, with one owner live at a time. It must finish under
the same 64 MiB limit, making a missing or materially shortened release visible.
The child harness only prepares limits and file descriptors, then replaces
itself with the admitted ELF. Ordinary execution needs none of that Python setup.

The complete existing object, chain, ownership, returned-loan, bulk-memory,
scalar, source-refusal, and byte-identity families remain required. These finite
observations provide regression evidence for this bounded profile; they are not
a statement that the entire HIA language or every application has been migrated.
