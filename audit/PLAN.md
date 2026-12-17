# One new private-call stack model qualification

Status: prepared source; execution requires root review of this complete nine-file tree.
This is an independently authored successor with a new source identity; the
older local draft was unavailable during preparation and was later readable again.
No result or physical input identity from that draft or an earlier 809-file
checker observation is transferred to this qualification.

## Input and execution domain

- Product reference for the unchanged installer, owner, archive lock and dependency
  list: Hepta commit 288d69cc9b49379eaf22ac15d6f748ce190556d2.
- Isolated runner branch: audit/hia-private-call-stack-38b4-v2.
- One push workflow, one Ubuntu 24.04 x86-64 job, attempt 1 only; no dispatch,
  schedule, retry, matrix, unrelated workflow, HIA compilation or HIA execution.
- Exactly the nine paths in audit/check_private_stack.py SOURCE_PATHS. The binding
  pins the other eight full files; the immutable runner commit binds the binding
  itself. The original full sources are copied to the evidence directory.
- Existing /usr/bin/python3 version 3.12, tar and zstd are required. Their full
  executable contents and physical metadata are recorded before and after.
  Missing tools fail closed; no package manager or extra dependency download.
- One official Lean 4.19.0 archive: 343842845 bytes, SHA-256
  6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe.
  The release's publisher digest field was absent. This is the repository's
  previously fixed whole-archive digest, not a claimed publisher signature.
- Download the whole archive once into a fresh private runner-temp directory.
  Record a complete independent readback before invoking the original installer
  with --archive. The installer makes and authenticates its own private copy.
- Original installer source, owner source, lock and 777-line dependency list are
  unchanged. The installer selects bin/lean, those .olean paths, and shared
  libraries from the already authenticated archive. No user Lean packages.
- Lean executable SHA-256:
  92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023.
- Omega.olean SHA-256:
  4b2613345cb64b57ac4f8a0183f43e1afe4138ef8eaed2158e9d053107262491.

## Fixed process ownership and resources

The unchanged tools/hia_selfhost_process_owner.py owns the installation phase
for 180 seconds plus at most 3 seconds cleanup, including the single download,
private archive readback, original installer and its tar descendants. It then
owns one proof phase for 60 seconds plus at most 3 seconds cleanup. The proof
phase includes both full checker inventories and exactly one Lean invocation.
The original outer owner's confirmation margin is unchanged.

Both phases use a fresh explicit environment and private HOME/TMPDIR. Success
requires the leader reaped, an observed final ECHILD, no remaining direct
children, no cleanup errors, and an exit observed before the phase deadline.
The owner explicitly does not claim a complete historical descendant inventory.

The proof worker has a 4 GiB address-space limit, a 16 MiB per-file output
limit, 128 file descriptors, and disabled core dumps. Complete checker reading
allows at most 2048 files, at most 1 GiB per resolved file and 2 GiB aggregate.
Directory symlinks and special files are refused. File symlinks must resolve
inside the selected archive profile; both link and target identities are
recorded. Every complete file read checks EOF, size, SHA-256 and nine physical
metadata fields before and after. File and path identities must remain stable.

The 10-minute GitHub job limit covers checkout and artifact transfer. It does
not extend either the 180-second installation or 60-second proof deadline.

## Proof content and acceptance

The new module contains 20 named theorem/proof candidates. This qualification
asks Lean to elaborate and kernel-check their proof terms.
The key invariant is low + remaining + 8 <= sp <= high. E8's modeled 8-byte
return write produces EntryReady, and the accepted frame + 16 debit restores
BodyReady after the saved-RBP word and local frame are allocated. Fewer than
8 reserve bytes admit a concrete underflow counterexample.

Other statements cover frame-slot and header mapping, packed budget guard and
debit arithmetic, bounded immediate encodings, conditional frame-base return arithmetic,
and a byte-memory model whose writes retain existing read/write permissions and
leave caller addresses untouched. The guard's immediate is described as
nonnegative; strict positivity is separately proved for actual frame charges.

All 20 declarations have #print axioms checks. The checker accepts only the
standard foundational axioms propext, Quot.sound and Classical.choice, including
the empty set; any other axiom, missing declaration, admission, native_decide,
nonzero exit, warning, stderr, missing .olean, changed input, or incomplete owner
fails. Original stdout, stderr, owner receipts, requests and the .olean are kept.

The E8 and guard recognizers prove only finite mathematical byte-pattern
equalities. The sample bytes and file offsets are not independently bound to a
current generated object by this qualification. They do not implement x86 ISA
semantics. A common affine loaded origin and no-wrap condition are explicit
premises, not a proved loader implementation.

## Exact scope of a passing result

PASS_NEW_STACK_MODEL_ONLY closes checking of this mathematical component under
the stated premises. It does not establish that every one of the 127 current
Core functions meets those premises, preserves saved RBP and return words, or
implements the mathematical model. It does not establish initial OS page
mapping, the semantics of actual E8/push/sub/ret machine instructions, full
recursive call/loop correctness, final loaded image identity, or whole-program
safety. These obligations remain in the complete final-byte verification plan.

The 8-byte reserve cannot be replaced by a callee guard because the return
address is written before that guard executes. The logical stack/depth budget
is not a termination proof. Return restoration requires protected saved words.

The pinned archive binds the new extracted content domain. Both complete
inventories are retained, but they are new physical observations, not recovered
historical records. The Linux kernel, hardware, loader and Lean implementation
remain explicit trusted assumptions.

## Evidence retained

The artifact contains all nine original source bodies, the fixed archive input
identity, source/tool/checker before-and-after maps, installation command and
result, both original ownership records and requests, exactly one Lean command,
full Lean stdout/stderr, compiled .olean, 20 axiom lists and the final scoped
result. It excludes the 343 MB archive and the extracted runtime binaries.
Neither is uploaded into public Git.

If anything fails, retain the original failed run and its outputs. A correction
requires a new reviewed source identity; this workflow does not rerun attempt 2
or silently reuse a partial installation.

## Retained predecessor and exact correction

The predecessor commit 1a52e21b48cb3f8e791d4de3ae3abb9aecd72bfa ran once as
49971471463/attempt 1, job 154030517834, and failed. Its original artifact
17079405497 is 155594 bytes with SHA-256
d6030636de0ec0b306d009af5a420a475dc7ee69def8f0a3427a9c9cc8e00a4b.
All 43 members (863021 expanded bytes) were read, including original sources,
complete Lean output, process-owner receipts and checker/tool identity maps.

Lean reported unknown option 'pp.width' at source line 3, followed by the 20
axiom observations. The strict stdout check correctly refused that module;
no passing module result or compiled .olean was retained. The proof owner
recorded exit 1, no timeout and complete ECHILD cleanup. The installer owner
recorded exit 0 and complete cleanup.

The separate host-tool postcheck compared /usr/bin/zstd in the explicit
worker PATH with /usr/local/bin/zstd in the ambient GitHub runner PATH.
Python and tar retained their identities. This successor removes only the
unsupported display option and resolves tools under /usr/bin:/bin in both
parent and worker inventories. It keeps the full physical-identity comparison,
all theorem statements, all 20 strict axiom checks, the original installer and
owner, and both original time budgets.

This successor uses a new branch and commit, with one new attempt-1 run.
The predecessor is not rerun, erased or reclassified as passing.

The successor also saves LEAN_CHILD_RESULT.json immediately when the single
Lean child returns, before parsing its output. The predecessor did not retain
that standalone child return code, so its exact Lean return code is not claimed.
The original proof-worker return code 1 remains separately recorded.
