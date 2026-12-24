# Explicit finite owned-local-loan verifier experiment (Direct only)

This is a private experimental HIA verifier candidate, not a new ordinary Core,
compiler, Worker, MCP profile, allocator or target execution path. The exact
original compiler repository is commit `804e19ddb20f96d9b4bcc5eac35ea0e561ba8701`
(tree `616a1b9363df3b7d2a8a5d613d056f506a82f495`, #1399).

The existing G3 Word64 v5 workspace admits borrowed formal resources only,
without `buffer` output types or `alloc` effects. The native v5 `resource_origin`
checks also resolve only declared formal positions. Adding a Python type/effect
name or renaming the public entry is therefore not ownership support. The
original monolithic selfhost author already contains native capability-table,
owner transition, loan, and CFG remap routines. `author.py` retains 22 of those
original authored helper bodies (each exact SHA-256 is recorded) and adds a
separate bounded checker over a closed wire derived from exact canonical Core.
The checker itself uses only the existing borrowed-byte HIA v9 profile.

## Scope and closed custody

One function, exact external `(readbuf, mutbuf, mutbuf)->u32` prefix, all four
explicit `alloc/read/write/trap` declarations in the *checked candidate*; at most
8 acyclic forward-ordered reachable blocks, 128 SSA values, 8 parameters and 16
operations per block. At most one live locally created `buffer` owner and one
live direct derived read-only/mutable loan. The three external borrowed formals
must retain their exact relative origin/order. Allowed candidate operations:
constant, buffer.new/try_new, owner.move/drop, borrow.read/mut, loan.end,
byte load/store; scalar return or forward jump/branch. Both branch arms are
checked without simulating the branch value. The original native helper
transitions compare remapped root/parent/permission state at joins; the caller
additionally enforces exact SSA/type/origin/arity, local loan roots, no resource
duplication, and terminal no-live-local ownership. Nested reborrow, more than
one live owner, external derived access, resource returns, calls, arbitrary
CFG and other operations are outside this narrow profile. The checker does
not check runtime byte bounds or allocator behavior, or emit an owned target.

`packet.py` captures immutable canonical Core via the original structural
verifier, maps **every** declaration/operation/edge/constant and rejects any
source/packet substitution, including distinct source identities that produce
the same ownership facts. Its fixed little-endian packet has a 64-byte header
(magic `HIAOWN01`, version1, exact block and value counts, effect mask15,
three zero reserved words). Each 2048-byte block contains eight header words,
8 parameter id/type pairs, two 8-argument edge vectors, 16 eight-word operation
records and zero padding. Unused operation fields are exactly all-ones u64;
unused record, edge and parameter padding is zero. No host-provided ownership
status confers authority: the complete original Core verifier is still required
independently. The real checker is invoked only by this private test observer,
which pins the original source and native artifact and actual owned process.

The borrowed checker requires exactly 1 MiB of private scratch (the old native
capacity is unchanged), initializes it independently of ambient bytes, never
writes external output, returns full u32 0 on accepted narrow candidate and 1
on refusal. Source/output/guard bytes and all 1 MiB scratch bytes are compared
against the original VM for the VM corpus. This is scoped finite actual
verification, not whole-Core/ISA/ownership proof or G3 owned target lowering.

## Reproduction

Run the experiment from this directory against a **separate clean exact** #1399
checkout, using isolated Python without cache writes. No ambient HIA selectors,
no installation or default change. The author explicitly verifies Git HEAD/tree
and original helper author/import identities before using original tools.

```sh
python3 -I -B author.py --compiler-root /absolute/frozen-Hepta-804e19 --output /absolute/new-source-evidence
python3 -I -B qualify_local.py --compiler-root /absolute/frozen-Hepta-804e19 --output /absolute/new-native-evidence
```

The latter rederives exact source, independently partitions it into four original
G3 v9 borrower-compatible modules (source admission only), checks the original
complete Core on each candidate, builds actual Direct native checker bytes
with the original explicit borrowed-buffer ABI and original linked ELF
validation, then invokes the closed owned child (20 s wall/10 s CPU/3 s cleanup,
256 MiB AS, 8 MiB stack, no process dumps). It verifies file/identity custody
before and after every observed packet, actual full RAX statuses, source/output
and guards, and exact VM scratch equality for the VM cases. No unqualified
G3 loader or generic execution route is present.

Actual final Direct run: 545 calls, 36 accepted and 509 refused; 18 authored
Core cases, 33 VM and native full scratch matches, and the complete 8^3=512
length-three action script domain. Independent original Core outcomes on the
512: 30 accepted, 352 E_HIA_LOAN, 128 E_HIA_RESOURCE, 2 E_HIA_TYPE. Every VM,
explicit narrower profile, malformed wire, source substitution and original
Core negative behaves as expected. Exact checker `checker.hepta` (41 functions,
468 blocks, 1,901 operations) and metadata are checked in, as is the complete
sanitized report. The actual old G3 source partition has ops 504/486/699/212;
no G3 compiler calls or owned target emission/execution occurred in this run.
