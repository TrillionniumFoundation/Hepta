# One corrected private call/return component qualification

Status: SOURCE_ONLY. This successor revision has not run Lean or CI.
Publication and its single new attempt require root review of the complete
source, exact changes, input identities and this bounded execution plan.
The accepted 20-theorem stack result remains unchanged. The failed original
46-declaration attempt remains failed and is retained without a rerun.

## Failed predecessor and exact correction

The parent is Hepta commit f54460971a2b1df57440e9c1792b8a62070278b3,
tree 6f50d9cffcf6a9bcc589ac6d885f044d7e6d8ec9. Its sole original run
49979078522 / attempt 1, job 154055531289, completed with failure. Artifact
17082814087 is 165835 bytes, SHA-256
dd8311f3eb4926b0612c7c94515b4acb256976d2e11cad292eb39da1472aac65.
All 44 members (908176 expanded bytes), the complete nine source files,
all six source maps, both 809-file checker maps and both host-tool maps were
read. The unchanged installer completed with rc 0. The Lean child returned
rc 1 after 2953428797 ns. The proof owner returned QUALIFICATION_FAILED,
without timeout, with leader reaped and final ECHILD. No .olean or successful
PROOF_RESULT was emitted. Neither the failed qualification nor its proof
admissions is accepted as a machine-checked theorem.

The original Lean stdout is 7812 bytes, SHA-256
f155d9a19377b15916efeb0de4903b9efecea7ef0ac1213a10dbff38f9b7e942.
It reports 11 diagnostic locations: a decode definitional-equality failure,
a Fin projection not reduced before omega, four malformed multiline structure
updates, four consequent header/return/counterexample errors, and a missing
Decidable instance for an unexpanded BodyReady definition. Several dependent
axiom reports consequently contain sorryAx. Four longer axiom reports also
wrap over multiple lines. The original strict parser correctly rejects this
output. The saved stderr is empty; that fact does not imply Lean success.

The corrected formal/HiaPrivateCallReturn.lean has exactly these source
changes, expressed as ten unique literal replacements with an exact inverse:

1. The candidate header truthfully names this unexecuted successor and the
   failed predecessor.
2. Set format.width to 512 only after the complete old stack module. This
   preserves the strict one-line axiom parser. The option is confirmed in the
   official Lean 4.19 source src/Lean/Data/Format.lean, Git blob
   3b9e1dddb7e6439351b31b735a0b47979cbe2519: format.width is registered there.
   The unsupported pp.width option is not used. This review source is not an
   additional CI dependency or download.
3. Keep the decode expression's first quotient explicitly word / 1, and then
   rewrite Nat.div_one before omega. These are two literal proof replacements.
4. After Fin.ext, expose the index-value subtraction as an explicit Nat goal
   before omega.
5. Put each field of callEffect, pushRbpEffect, leaveEffect and retEffect on
   a consistently indented separate line. These are four replacements that
   repair the syntax of the intended original state updates.
6. Unfold BodyReady and its wordLimit before the numerical decide proof.

No theorem statement, assumption, declared instruction effect, axiom policy,
resource bound, checker identity, or admitted machine scope is weakened.
This source still requires an actual successful Lean invocation. Static
analysis of an apparent repair is not compilation evidence.

The complete 10339-byte v2 HiaPrivateCallStack.lean, SHA-256
1d847db6999941c30296f2dc940da7e05be88c4a1437cb9ae3b60076fdccd968,
remains an exact unchanged prefix, including its import, 20 theorem bodies
and 20 axiom-print commands. That source previously passed in commit
4a5882bc72869269f904c8b18fcca46b2a00acff, sole run 49973145835 / attempt 1;
artifact 17081246023 was 500310 bytes, SHA-256
846f2a064eff3f82c12f6cb44ec49665de71140b1dde5d2e4553ecd568fc2235.
The earlier stack attempt 49971471463 remains failed and unchanged.

The 16 return statements and 10 composition statements retain their exact
mathematical propositions and premises from the failed 46-declaration input.
Exactly one combined module contains 46 named theorem candidates and 46
matching fully qualified axiom checks. All 46 are checked anew by one Lean
invocation; no predecessor .olean is reused and no accepted old result is
transferred to either new namespace. The separate 18-theorem active-frame
draft and proposed parameter-slot lemmas are not part of this qualification.

The return candidate models little-endian byte reads and writes, E8 storing
RIP+5, PUSH RBP, MOV RBP,RSP, positive SUB RSP, LEAVE and near RET as a
projection onto RIP/RSP/RBP/memory. Its intended return-word preservation
theorem requires a finite body-write footprint and preservation of the
frame-base register. The concrete one-byte corruption examples demonstrate
why restored RSP alone is insufficient. A separately admitted Step requires
mode, register-width, instruction-fetch, access and no-wrap premises.

The composition fragment connects old Option Cell mappings to the byte-valued
memory environment, a supplied canonical interval and mapped bounds to the
call/header/metadata windows, accepted allocation to the old numeric BodyReady,
and preserved return effects back to the caller's original numeric predicate.
It includes a counterexample to inferring actual readable mappings from
BodyReady. The numerical restoration statement is not a theorem that RDX or
its packed-budget spill has been restored.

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

- Fresh isolated branch: audit/hia-private-call-return-38b4-v2.
- Parent commit: f54460971a2b1df57440e9c1792b8a62070278b3.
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

## Unchanged harness and inherited stack-v2 changes

The harness is byte-for-byte identical to the failed 46-declaration parent.
Its strict parser and success conditions are not edited. The workflow differs
only in the fresh v2 branch selector; PLAN and RETURN_BINDING describe the new
source identity and retained failure. The five unchanged files are the harness,
installer, owner, toolchain lock and dependency list.

The inherited harness retains the installer, owner, physical checks, archive/dependency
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

The stack-v2 fixed PATH resolution and immediate LEAN_CHILD_RESULT recording
remain unchanged. The inherited call/return workflow already carries its unit
names and entry point. This successor changes only its fresh branch selector;
checkout/upload pins and job/phase timing remain unchanged.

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
metadata, ISA, concurrency or loaded-image obligations listed above. This successor
revision has no run or machine-checked result. Its failed predecessor is retained.
