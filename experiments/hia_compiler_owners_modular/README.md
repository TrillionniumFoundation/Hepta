# Complete compiler owners as explicit modules

This experiment partitions the entire current graph (14 functions), frontend
(49), object producer (88), and linker (21) into four modules each. It retains
every selected function body and call SCC. A private shared composition helper
uses the original workspace graph, whole-Core admission, frontend, object and
linker checks.

## Complete-source operation repair

Actual first-generation runs identified two operation gaps in the original V5
producer. The complete frontend contains two u32-to-u64 casts. The complete
linker contains five checked divisions and two checked remainders. The original
producer refuses both arithmetic opcodes before emitting object bytes.

The independent generator first reproduces the exact original V5 HIA source.
Its separate object_complete_ops.hepta changes only functions f12 and f22:
operation admission gains the required wrapping cast and checked arithmetic,
and unsigned u64 quotient/remainder gain guarded machine emission. A zero
divisor executes UD2 before DIV; every nonzero u64 divisor has an in-range
quotient. Signed arithmetic is not added. The repaired producer retains 88
functions, has 1,118 blocks and 6,080 operations, and keeps the original
function/block/operation/SSA capacities. All other 86 function bodies and the
existing emission branches remain unchanged. Original V5 sources, fixed owner
selection and ordinary profiles are unchanged.

## Observed development results

At source commit 58641b4fc5d1fc3498a0c40f349a6ead82976a79, the complete
three-generation run passed all 124 native entries: four source-built monolithic
seed owners and twelve four-module compilations with ten calls each. The sixteen
modules contain all 172 functions, 2,424 blocks and 12,058 operations. For each of
the four owners, both linked payload bytes and ELF bytes were identical across
G1, G2 and G3. G1 and G2 were actually used to compile their successors.

The chain report SHA-256 is
644735acba403a4ab640bdb4b210a8e401bf1cc69df097f4100d0e6116341de3.
Its source-map SHA-256 is
938e337405a5c74ef71da825a3df4159e5f46b13f185325244a0590389ebce6f.

At source commit 97ebb1ad8c03756a9e7ce06364faafb80d338000, the G3 behavior
run completed 92 actual entries: 86 normal returns and six expected zero-divisor
SIGILL outcomes. All four G3 owners executed. The original four-module and
140-function/10,296-operation outputs matched the original fixed V5 payloads.
Missing SSA, private imports and exclusive aliases retained their exact refusal
phases/codes. Independent full-width arithmetic observations covered u32 widening
at and above the sign bit, twenty nonzero unsigned division/remainder pairs,
out-of-range and mistyped source refusal, missing trap effect refusal, and six
zero-divisor inputs. The original fixed V5 owners still refuse each new operation.

The normal target probes check all eight quotient/remainder bytes, the separate
C wrapper status, the zero-extended Core u32 result, source/RX/slot preservation,
and guarded mutable bytes. Expected traps are separate owned processes with one
recorded entry each, original output/workspace identity and unchanged guards,
timely SIGILL, cleanup and ECHILD. A trapped process has no post-return
observations; its report does not assert source/RX/slot checks after a return.

Together these two runs observed 216 entries: 210 returns and six expected
traps. They used the exact development B3 retained from a failed cold run; they
do not grant cold status. An independent source-built original-owner workspace
qualification passed 4 + 23 calls at source 2d2666a84e88711cc37865fe68c177b90252149d.
Earlier failure evidence remains: the u32-only chain made 37 calls before G1
linker refused int.rem.checked, and an earlier output-directory ordering failure
made zero native calls.

## Reproduce from the current source tree

Use Linux x86-64 Python with working memfd/sealing APIs. Every native owned stage
keeps wall 20 seconds, CPU 10 seconds, cleanup 3 seconds, address space 256 MiB
and stack 8 MiB. Outputs must be fresh directories outside the repository.

First run the existing strict cold replay and current-source owner qualification:

    python -B tools/replay_hia_selfhost_cold.py --output /absolute/new/cold.json
    python -I -B experiments/hia_compiler_modules_v5_workspace/run_qualification.py \
      --cold-report /absolute/new/cold.json \
      --output /absolute/new/source-workspace

The strict entry retains the original 180-second cold limit and 3-second cleanup,
checks the full nested qualification and matching source closure, rebuilds the
four original fixed owners, and runs all five workspace cases. It has no
development fallback. Reproduce the complete modular owners from that same
matching current-source cold report:

    python -I -B experiments/hia_compiler_owners_modular/run_cold_chain.py \
      --cold-report /absolute/new/cold.json \
      --output /absolute/new/modular-chain

This separate entry binds the complete original cold report and nested checks,
all three actual B1/B2/B3 images, the current source inventory, and the four
guarded seed outputs. Its compiler comes from those matching bytes; no additional
compiler hash is allowed by a whitelist. The original run_chain.py development
entry remains available only for the exact historical 627,843-byte compiler with
SHA-256 515c38463d19e40c88f136b70386902d5dfc9b6cc7ca8ddd2f18bee7a702aa3a.
It cannot select a different current compiler or grant a failed run cold status.
Read the SHA-256 of the newly produced chain.json and owners-build/build-report.json
and pass those exact digests to the behavior command:

    python -I -B experiments/hia_compiler_owners_modular/run_cold_behavior.py \
      --chain /absolute/new/modular-chain \
      --chain-report-sha256 <new-chain-report-sha256> \
      --original-owners-build /absolute/new/source-workspace/owners-build \
      --original-owners-build-sha256 <new-owner-build-report-sha256> \
      --output /absolute/new/modular-behavior

The CI workflow runs these commands in this order and preserves complete stage
evidence even on failure. A new source tree requires a fresh chain; historical
success is not substituted. Original guarded products, actual process cleanup,
source identities and linked entry ABI are reconciled before reuse.

The host still partitions sources, admits whole Core, owns processes, marshals
buffers and inspects ELF/ABI/provenance. The modular chain and behavior probes
remain bounded development qualifications after the separate strict cold.
They are not included inside its 180-second budget, do not prove all-input
machine refinement or whole-product native replacement, and do not permit
removing the retained implementation.

## Fixed authoring input

The independent complete-owner generator retains the original V5 HIA bytes and
all four original owner pins. fixed_v5_authoring.json records only the historic
read_value_name authoring fragment from revision 8d2c2a8; the ordinary compiler
keeps its later 32-bit state-reader correction. The generator binds the complete
fragment asset by SHA256, rebuilds every V5 function, and requires byte identity
with the original fixed HIA source before applying its two operation extensions.
Other authoring drift is still refused. The fragment and its source controls are
included in the complete-owner source snapshot. No original V5 source, owner pin,
capacity, execution budget, or default profile is changed.

## Separate recursive and bool-result successor profile

The additional recursive object preserves every original function, frame probe,
resource-origin check and caller-owned result slot. Only its explicit profile
admits ordinary non-tail self calls and mutual call SCCs. A second explicit
extension admits bool results through the existing canonical bool normalizer;
its matching frontend carries that result type across module imports. The
original V5 sources, refusal behavior and fixed owner selection remain unchanged.

The current merged authoring reproduces the complete recursive object, recursive
bool object and bool frontend byte for byte, including their checked-in metadata.
The ordinary compiler's corrected state reader is retained; these separate
generators use the same narrowly frozen V5 authoring input described above.

The successor driver starts from the independently admitted current-cold G3
chain and first produces all four G0 owners from the complete current sources,
with four modules per owner. G0 produces G1, G1 produces G2, and G2 produces G3.
The three same-profile successors must have identical images, callable entries
and linked payloads:

    python -I -B experiments/hia_compiler_owners_modular/run_recursive_bool_chain.py \
      --baseline-chain /absolute/new/modular-chain \
      --baseline-report-sha256 <new-chain-report-sha256> \
      --output /absolute/new/recursive-bool-chain

The v2 qualification requests sixteen fresh four-module compilations: 40 actual
calls for G0 and 120 for G1/G2/G3, all under the unchanged per-owner 20/10/3 bounds.
The original baseline selection has generation marker -1; every produced owner
from G0 onward is bound to its current source, workspace and original process
receipt. G0 is recorded separately and is not a fixed-point successor. Source
generation and complete baseline admission have separate end-to-end timing in
the report. The new merged tree still requires its own actual 160-call run and
final G3 behavior qualification. No ordinary selector changes.

The earlier exact `33450334cb5ba4626d6327db50b0597efa3b9561` run remains a
failed 120-call qualification: all native calls succeeded, but its first object
image differed from the next two. Every module packet and wire document matched;
only `module-001.o` changed. Its sole self-call, `emit_bytes` / `f72`, was emitted
by the original V5 seed as six staged-slot copies and a tail JMP (89 bytes), and
by the recursive backend as a normal CALL with a probed frame and a return
(49 bytes). All other 18,510 machine instructions and all 170 relocation records
matched after the exact 40-byte shift. The source operations, short-capacity
prefix writes and eventual trap were retained. This explains the cross-profile
bootstrap difference; it does not prove identical stack consumption or per-call
memory safety. The retained diagnostic report is SHA-256
`dd4ee64ec37dbd00aff2dadb8059cbb1b23c1d47461128b0cae6832c39c22b7b`.
The v2 driver requires a fresh complete G0 and three genuinely equal successors;
it does not relabel that earlier failure.

Two separate behavior commands consume the actual final four images. Both first
re-admit the original current-cold chain and reconcile all sixteen recursive/bool
bootstrap and generation receipts, selected predecessor bytes, guarded mutable files and
complete linked outputs. The first repeats the original finite workspace,
arithmetic and refusal matrix with the new G3 owners:

    python -I -B experiments/hia_compiler_owners_modular/run_recursive_bool_baseline.py \
      --baseline-chain /absolute/new/modular-chain \
      --baseline-report-sha256 <new-original-chain-report-sha256> \
      --generations /absolute/new/recursive-bool-chain \
      --generations-report-sha256 <new-recursive-bool-chain-report-sha256> \
      --original-owners-build /absolute/new/source-workspace/owners-build \
      --original-owners-build-sha256 <new-owner-build-report-sha256> \
      --output /absolute/new/recursive-bool-baseline

The second retains the four complete self/mutual u64/u32 probe families and adds
self/mutual bool results across imported calls. All six retain caller locals,
swapped mutable borrows and a source read after each recursive call. Each uses
25 normal inputs with independent full-buffer byte oracles and a separately
owned deep-recursion failure. The physical probe invocation class and original
stack probes are unchanged. Original V5 errors 29, 59 and 56, and current object
errors 16, 25, 23 and 36, remain explicit refusal controls:

    python -I -B experiments/hia_compiler_owners_modular/run_recursive_bool_behavior.py \
      --baseline-chain /absolute/new/modular-chain \
      --baseline-report-sha256 <new-original-chain-report-sha256> \
      --generations /absolute/new/recursive-bool-chain \
      --generations-report-sha256 <new-recursive-bool-chain-report-sha256> \
      --original-owners-build /absolute/new/source-workspace/owners-build \
      --original-owners-build-sha256 <new-owner-build-report-sha256> \
      --output /absolute/new/recursive-bool-behavior

The source probes pass complete Core and four-module SCC partition checks; the
four older source documents are unchanged. These new G3 behavior commands still
require actual native runs. A bounded deep-recursion process failure provides
no all-input termination or per-call memory-safety proof.
