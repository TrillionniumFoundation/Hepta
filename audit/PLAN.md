# One new private call/return component qualification

Status: SOURCE_ONLY. This complete nine-file candidate has not run Lean or CI.
Publication and the single new attempt require root review of the complete
source, exact changes, input identities and this bounded execution plan.
The existing v2 stack run and its accepted evidence remain unchanged.

## Predecessor and exact mathematical extension

The parent is Hepta commit 4a5882bc72869269f904c8b18fcca46b2a00acff,
tree 1f2b786a86c82ef38bf44f79ca25c056aea849f3. Its sole original run
49973145835 / attempt 1 completed with PASS_NEW_STACK_MODEL_ONLY; artifact
17081246023 is 500310 bytes, SHA-256
846f2a064eff3f82c12f6cb44ec49665de71140b1dde5d2e4553ecd568fc2235.
The earlier failed run 49971471463 is retained and is not reclassified.

The combined formal/HiaPrivateCallReturn.lean contains three ordered parts:

1. The complete 10339-byte v2 HiaPrivateCallStack.lean, SHA-256
   1d847db6999941c30296f2dc940da7e05be88c4a1437cb9ae3b60076fdccd968,
   remains an exact unchanged prefix, including its import, 20 theorem bodies
   and 20 axiom-print commands. No old mathematical statement is edited.
2. The independent 17588-byte, 16-theorem return candidate, SHA-256
   4aa36df5db1a660b79d514525ebb24eac6f97fecf2a5ddc5b25308e473e60e15,
   follows after removal of only its duplicate leading import and blank line.
   Its original bytes were recovered from W and checked against that pin; its
   unattached review blob is ac21e9461ed3c035182f394f400180bd3e57e16f.
   This candidate has had static review but has not been compiled.
3. A new 10-theorem HiaPrivateCallComposition fragment follows. Its full UTF-8
   source is 12129 bytes, SHA-256
   afc3416e7c9cc2aaf45b7aa83c7b6aa4c3c0be7310e913575eba80d0fdf51fab.
   It is new source, not a recovered historical proof.

Exactly one combined module therefore contains 46 named theorem candidates
and 46 matching fully qualified axiom checks. All 46 are checked anew by one
Lean invocation; no predecessor .olean is reused and no prior result is
transferred to either new namespace.

The return candidate models real little-endian byte reads and writes, E8
storing RIP+5, PUSH RBP, MOV RBP,RSP, positive SUB RSP, LEAVE and near RET as a
projection onto RIP/RSP/RBP/memory. It proves return-word preservation under a
finite body-write footprint and preservation of the frame-base register, with
concrete one-byte corruption counterexamples. A separately admitted Step
requires mode, register-width, instruction-fetch, access and no-wrap premises.

The composition fragment explicitly connects:
- old Option Cell mappings to new Environment readable/writable predicates;
- a supplied canonical interval plus mapped bounds to real eight-byte accesses;
- BodyReady to the E8 return-word window and the accepted saved-RBP window;
- accepted allocation to the old BodyReady predicate for the callee body;
- local-frame bounds and the two metadata-word windows to their separation
  from the saved return words;
- old little-endian storeEight to the new byte-valued memory projection;
- preserved return effects to the caller's original numerical BodyReady.

A concrete counterexample also shows that numerical BodyReady does not create
a readable mapping. The caller's restored numerical allowance is not a theorem
that RDX or its packed-budget spill has been restored.

## Explicit premises and open composition obligations

With caller SP P, the saved RBP word is [P-16,P-8), and the return word is
[P-8,P). The body frame base is P-16. AvoidsHeader protects exactly these two
words and requires all modeled body writes to be outside [RBP,RBP+16), while
bodyFrame requires RBP to retain its frame-base value.

The actual private prologue uses [RBP-16] for the RDX budget spill and [RBP-8]
for the RSI output-pointer spill. These are different from the saved RBP and
return words. The metadata-writing lemma permits those two local words to
change and only proves that writing them leaves the return words unchanged.

Protecting budget/output metadata requires a separate body-write footprint
that excludes [RBP-16,RBP), or a more precise authorized-update invariant.
Ordinary local-frame bounds and writable mappings do not provide that
integrity result. External borrowed-buffer roots require separation from the
private stack; internal ABI result/scratch buffers require their own explicit
ownership and aliasing arguments. These obligations remain OPEN in this unit.

The following also remain explicit premises or open work:
- initial OS mappings, mapping stability and the canonical-address predicate;
- actual loaded addresses and immutable instruction bytes;
- decoder-to-ISA refinement for the supplied decodedAt predicate;
- the real guard's accepted-path memory/RSP/RBP projection and budget dataflow;
- complete instruction-level body write traces, nested-call contracts and RBP
  preservation for every real function;
- source-to-machine refinement for all 127 current Core functions and final
  loaded-image identity;
- processor configuration: 64-bit mode, shadow stacks disabled and alignment
  checking disabled. The model does not infer these settings for a real host.

Untracked registers, arithmetic flags, interrupts, signals, concurrent writers,
fault paths, privilege transitions, speculative behavior and CET-enabled
execution are outside the projection. A SUB projection does not claim that
flags are unchanged. Total value functions have ghost values at absent cells;
only separately admitted accesses have mapping/permission conclusions.

## Exact input closure and publication identity

- Fresh isolated branch: audit/hia-private-call-return-38b4-v1.
- Parent commit: 4a5882bc72869269f904c8b18fcca46b2a00acff.
- Exactly the nine paths in audit/check_private_return.py SOURCE_PATHS.
  audit/RETURN_BINDING.json pins the other eight complete files; the immutable
  new commit binds that manifest. No existing product branch is moved.
- One push-triggered Ubuntu 24.04 x86-64 job, attempt 1 only. No dispatch,
  schedule, matrix, retry, HIA compilation or HIA target invocation.
- Only the sole new workflow is present in the isolated tree.
- The installer, process owner, toolchain lock and dependency list are byte-for-
  byte equal to v2 and originate from product reference
  288d69cc9b49379eaf22ac15d6f748ce190556d2.
- Existing /usr/bin/python3 version 3.12, tar and zstd are required. Their
  resolved executable bytes and nine physical fields are recorded before and
  after using the same /usr/bin:/bin lookup domain.
- A missing host tool fails closed. No package manager, extra Python package,
  Lean package or additional download is permitted.

The only network dependency is the complete fixed official Lean 4.19 archive:
https://github.com/leanprover/lean4/releases/download/v4.19.0/lean-4.19.0-linux.tar.zst

- Archive bytes: 343842845.
- Archive SHA-256:
  6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe.
- Main Lean executable SHA-256:
  92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023.
- Omega.olean SHA-256:
  4b2613345cb64b57ac4f8a0183f43e1afe4138ef8eaed2158e9d053107262491.
- Owner source SHA-256:
  36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2.
- Installer source SHA-256:
  b93de97d78535e0af9b9a8c724fd4e46dacc12f7a2af1c437dae37bde24968d0.
- Dependency-list SHA-256:
  77616e1c541092ffc3f6c32b02cf37746bef0466732c381e99e28de1b23310fa.
- Toolchain-lock SHA-256:
  af6824b79535fcf144ff823444649ef218b8af84a211cb2e9fa3082629003036.

The publisher digest field was absent when the archive was originally fixed;
the SHA above is a pinned whole-archive identity, not a publisher signature.
Download the archive once into fresh private runner storage, read it fully back,
then invoke the unchanged installer with --archive. That installer makes and
authenticates its own private copy. It selects bin/lean, the same 777 selected
.olean dependencies, and the archive's shared libraries. The sole import is
unchanged: Lean.Elab.Tactic.Omega.

## Unchanged process ownership and resource bounds

The original owner owns the entire installation phase for 180 seconds plus
3 seconds cleanup, including the single archive download, complete readback,
installer and tar descendants. It then owns one proof phase for 60 seconds plus
3 seconds cleanup. Both full checker inventories and the single Lean invocation
are inside that 60-second budget. There is no per-theorem or retry allowance.

The proof worker retains 4 GiB address space, 16 MiB maximum file output,
128 descriptors and disabled core dumps. The emitted .olean must be nonempty
and no larger than the unchanged 8 MiB acceptance limit. Checker enumeration
allows at most 2048 files, 1 GiB per resolved file and 2 GiB total. Source-file
reads remain capped at 256 KiB. No limit is increased for the larger proof.

Directory symlinks and special files are refused. File symlinks must resolve
within the extracted archive profile; complete content and link/target physical
identities are retained. Every complete source/checker/tool read checks EOF,
size, SHA-256 and nine physical fields before and after. Both complete fresh
checker maps must agree. The old physical inventory is not reused.

Both owned phases require rc 0 before their original deadlines, leader reaped,
final ECHILD, no remaining direct children, no timeout, overflow or cleanup
error. Historical-descendant-inventory completeness remains explicitly false.
The ten-minute GitHub job cap covers checkout and artifact transfer; it does
not enlarge the 180-second or 60-second phase limits.

## Exact harness changes from v2

The harness retains the installer, owner, physical checks, archive/dependency
closure, subprocess count, resource limits, strict stdout parser and success
conditions. Its changes are limited to:
- new source/binding/workflow/output/resource names for the separate unit;
- the complete 46-name qualified theorem inventory and corresponding local-name
  inventory assertion;
- status PASS_NEW_CALL_RETURN_COMPONENT_ONLY and the expected count 46;
- explicit provenance that prior stack source is included, the prior .olean is
  not reused, and the unrecovered older draft is not used;
- explicit false fields for full body-footprint, guard-refinement, physical-
  mapping-establishment and caller-budget-value-restoration claims.

The v2 fixed PATH resolution and immediate LEAN_CHILD_RESULT recording remain
unchanged. The workflow changes only its names, fresh branch and matching entry
point; checkout/upload pins and job/phase timing remain unchanged.

## Acceptance and retained evidence

Every theorem must have exactly one expected axiom line. Only propext,
Quot.sound and Classical.choice, including the empty set, are accepted.
Unexpected output, warnings, stderr, nonzero Lean return, missing theorem,
duplicate theorem report, proof admission, nonfoundational axiom, missing or
oversized .olean, changed input or incomplete owner makes this attempt fail.

The single Lean child return code and elapsed time are saved before parsing.
Original stdout/stderr, both owner requests and receipts, returned-receipt
binding, complete nine-file source, archive identity, source/tool/checker maps,
the .olean, all 46 axiom lists and final scoped result are retained. The archive
and installed runtime binaries are excluded from the uploaded artifact and
from public Git. A received artifact can verify the recorded complete maps; it
does not permit a claim that absent checker binaries were reread locally.

If this candidate fails, retain that exact original attempt and all original
outputs. Do not rerun, silently alter source, extend time or reuse a partial
installation. Any correction requires a new source identity and review.

A future PASS_NEW_CALL_RETURN_COMPONENT_ONLY would check these conditional
mathematical statements. It would not close the open real-body, mapping,
metadata, ISA, concurrency or loaded-image obligations listed above. Currently
there is no run or machine-checked result for this new component.
