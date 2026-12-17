# One corrected complete-record call/return qualification

Status: SOURCE_ONLY for this new harness/input-set revision. It has not run CI
or a new Lean invocation. The mathematical source is byte-for-byte identical
to the second 46-declaration attempt, where Lean returned zero and emitted an
.olean; that attempt's complete qualification still failed. No historical run
is reclassified, no prior .olean is reused, and no third run is triggered until
root has reviewed this entire bounded plan and its exact inputs.

## Original second result and the remaining protocol defect

Parent commit: 5200e637257eb13364fa8fd70abf39d409fb2cf3.
Parent tree: 5bded5a963a3f3c6d3ca6dec853d762b51d899a1.
Its sole run 49984464835 / attempt 1, job 154073115096, is FAILED_OR_INCOMPLETE.
Artifact 17084461370 is 942924 bytes, SHA-256
8cbb0e7adc6134c03188cea0767d5f7066461430c9853a703070fdb0edf8cfb5.

All 45 members (3255626 expanded bytes), nine full source files (125639 bytes),
six source maps, both fresh 809-file checker maps and both host-tool maps were
read. The installed checker map reports 1112172193 resolved content bytes.
Those complete original maps agree; absent checker binaries were not reread
locally. Both owners completed cleanup with leader reaped and final ECHILD,
without timeout or budget extension. Installation returned zero.

The original Lean child returned zero after 4447736045 ns, with empty stderr.
Its complete stdout is 4577 bytes, SHA-256
d3f367b3e3ea950bad2cd5fc759df572b06c2c5b121188cd4e9da487bf8321cf.
A separate complete-stream data review accounts for every byte as exactly 46
expected axiom reports, containing only propext, Quot.sound, Classical.choice
or the empty set. There are no unaccounted diagnostic lines or proof-admission
axioms. Four report lists wrap over multiple physical lines. The emitted
HiaPrivateCallReturn.olean is 2347608 bytes, SHA-256
80bd42f65e040c1e4913cb655e30fef6e657c30d17d4f0b1c80cd41d5252572c.

The original single-line parser rejects the first wrapped report. Consequently
the proof owner returns QUALIFICATION_FAILED with rc 1, the driver emits
FAILED_OR_INCOMPLETE, and no successful PROOF_RESULT is produced. Lean rc 0,
an .olean and a subsequent read of the reports do not retroactively make that
qualification pass.

The official Lean 4.19 sources explain the formatting behavior:

- src/Lean/Elab/Print.lean, Git blob
  0705cbfc7135074943c017c492ed5a4d023426ea, implements the builtin axiom command
  by collecting the declaration's axioms and logging the formatted list.
- src/Lean/Message.lean, Git blob
  6a1768e1d67d38968056ca37bebf2213d52acaee, implements MessageData.toString using
  the default Format-to-string rendering.
- src/Lean/Data/Format.lean, Git blob
  3b9e1dddb7e6439351b31b735a0b47979cbe2519, registers format.width and provides
  pretty'. Registration of that option does not imply that the above message
  rendering path calls pretty'.

Accordingly this successor does not rely on format.width to prevent axiom-list
wrapping and does not add another speculative pretty-print setting or custom
axiom-printing metaprogram. These official source reads are review evidence,
not additional CI inputs, packages or downloads.

The first 46-declaration attempt remains a separate genuine elaboration
failure: commit f54460971a2b1df57440e9c1792b8a62070278b3, run 49979078522 /
attempt 1, artifact 17082814087, 165835 bytes, SHA-256
dd8311f3eb4926b0612c7c94515b4acb256976d2e11cad292eb39da1472aac65.
Its Lean rc 1, 11 diagnostic locations and proof-admission reports are retained.
The independent older 20-theorem stack result in run 49973145835 remains
PASS_NEW_STACK_MODEL_ONLY; it is not extended to the new namespaces by fiat.

## Exact mathematical input and unchanged scope

formal/HiaPrivateCallReturn.lean is the exact 40302-byte parent input, SHA-256
7046a82e96e88200b422fa197f39fbc8f01dcc886b7c4a898cac6bf2dac4175d.
Its pre-execution SOURCE-ONLY comment is retained as part of that historical
source snapshot; the actual executed state is stated above. Every definition,
theorem statement, premise, proof, axiom-print command and source byte is
unchanged. No old .olean is used: all 46 declarations are checked anew once.

The complete original 10339-byte HiaPrivateCallStack module remains its exact
prefix, SHA-256
1d847db6999941c30296f2dc940da7e05be88c4a1437cb9ae3b60076fdccd968.
The other 16 call/return and 10 mapping-composition statements retain all
conditional premises. The separate 18-theorem active-frame draft and 8 new
parameter/scratch lemmas are not included in this qualification.

The return component models little-endian memory values, E8 storing RIP+5,
PUSH RBP, MOV RBP,RSP, positive SUB RSP, LEAVE and near RET as a projection onto
RIP/RSP/RBP/memory. Its integrity theorem requires the body-write footprint and
preserved frame-base register. The admitted Step separately requires mode,
fetch, register-width, access and no-wrap premises. Composition connects the
old numeric budget/mapped Cell model to the byte-memory windows and restored
numeric BodyReady; it does not restore an unproved real RDX budget value.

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

- Fresh isolated branch: audit/hia-private-call-return-38b4-v3.
- Parent commit: 5200e637257eb13364fa8fd70abf39d409fb2cf3.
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
reads remain capped at 256 KiB. No limit is increased for this parser correction.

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

## Complete-record parser and exact harness changes

The only executable harness changes are a new pure parse_axiom_reports
function and replacement of the old physical-line loop by a call to that
function. Their exact inverse restores the entire 21547-byte parent harness.
The 46-name inventory, source checks, one Lean invocation, saved child result,
resource limits, inventories, output files and subsequent success predicates
are unchanged. The complete new harness is supplied for review.

The parser accepts one complete report per expected declaration:

- An exact no-axioms sentence; or
- An exact declaration-name prefix followed by a bracketed comma-separated
  list of the three allowed foundational names. A list can occupy one physical
  line or use indented continuation lines inside that already-open list.

It consumes the whole stdout and does not skip unknown text. Only blank
horizontal-whitespace lines between complete reports may be skipped, as in the
old parser. A continuation is accepted only after a recognized report prefix,
must be indented and nonblank, and cannot exceed the record bound. The complete
list must close exactly once, with no trailing text. A comma must separate
complete axiom tokens; broken tokens, empty elements, trailing commas,
semicolon separators and duplicate axioms are rejected. The existing whitelist
is unchanged, including the empty axiom set.

New additional bounds are at most 64 KiB of parsed stdout, four physical lines
and 1024 characters per list record, and at most three distinct axiom tokens.
These bounds narrow the former accepted resource domain; the unchanged raw-log
read limit remains 8 MiB, within the unchanged file-size and process limits.

Unexpected declaration names, duplicate reports, missing reports, orphan
continuations, unterminated lists, diagnostics, unrecognized whitespace/control
lines, malformed punctuation and any nonfoundational axiom fail closed.
The mathematical input still contains the original standard builtin
#print axioms commands. No custom reporter, renamed theorem, synthetic report,
post-hoc output replacement or ignored error is introduced.

Four pure-data positive cases and 27 rejection cases were evaluated by
extracting only the require and parse_axiom_reports function ASTs. No harness
import, Lean invocation, compiler, native target, installer or project module
ran in those data checks. The positives cover the complete real second-run
stdout, canonical single-line records, all four-line layouts and permitted
blank lines between reports. Rejection cases cover the retained first failed
Lean stdout, incomplete old-20 output, missing/duplicate/unknown declarations,
warnings and errors, proof admissions, malformed or duplicate axiom entries,
invalid continuations, truncation, trailing garbage and all new size bounds.
These local parser results do not authorize or substitute for the new complete
CI qualification. Exact test source and result are provided outside the nine
runtime inputs for independent review.

Of the nine inputs, five are byte-for-byte unchanged from the parent:
the mathematical source, installer, process owner, toolchain lock and
dependency list. The workflow changes only its branch selector to the fresh v3
branch. PLAN records the two retained failures and this new protocol.
RETURN_BINDING pins the eight complete files and truthfully records that the
unchanged mathematical source was previously accepted by Lean while the
previous whole qualification failed.

## Acceptance and retained evidence

Every theorem must have exactly one complete expected axiom report. Only
propext, Quot.sound and Classical.choice, including the empty set, are accepted.
Unexpected output, warnings, stderr, nonzero Lean return, missing or duplicate
report, proof admission, nonfoundational axiom, malformed record, missing or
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

A future PASS_NEW_CALL_RETURN_COMPONENT_ONLY would qualify these conditional
mathematical statements and the complete bounded original process. It would
not close real-body, mapping, metadata, ISA, concurrency or loaded-image
obligations listed above. This new input-set revision has no CI result yet;
both failed predecessor qualifications remain failed.
