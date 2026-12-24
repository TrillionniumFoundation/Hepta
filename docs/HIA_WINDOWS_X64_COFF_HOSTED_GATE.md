# Hosted Windows AMD64 linked leaf qualification gate (candidate)

This follow-up to the standalone direct COFF profile does not broaden HIA
admission, add a generic Windows compiler target, or authorize production
installation. It introduces a separate hosted workflow and independent native
observer for the fixed seven leaf fixtures already qualified at object level.

## Gate

1. A source-pinned Linux x86-64 job emits all seven original direct COFF
   objects through the explicit public API, requiring exact historical object
   SHA-256 identities and two independently bound UNSAT obligations per
   object. It retains the original Core, object, build/proof receipts and one
   exact fixture manifest. No native code generation from MSVC or LLVM enters
   the HIA bodies.
2. A native Windows AMD64 hosted runner consumes the same artifact under the
   exact commit/run-attempt. It regenerates only the canonical input fixtures,
   compares every artifact member and digest, independently checks every
   supplied object again with pinned Z3, and refuses any mismatch or
   inconclusive proof. It uses already installed VS x64 developer tools:
   `cl.exe` on the separate C observer, `ml64.exe` on the separate MASM observer,
   and `link.exe` on those two caller objects plus the seven original COFF
   objects. The caller has its own unwind metadata; no HIA body is regenerated.
3. The Python binder parses actual PE32+ executable export and section tables,
   requires precisely the seven nonforwarded distinct exports and their
   nonoverlapping complete original COFF text bytes within a read-only
   executable section. It records each RVA, file offset, extent and SHA-256.
   The fixture executable is not an independently verified standalone product.
4. The actual Windows caller requires a native AMD64 process
   (`IsWow64Process2`, no emulation), obtains the actual linked exports through
   `GetProcAddress`, checks complete loaded spans against the retained COFF
   bytes and `VirtualQuery` image protection before and after invocation, and
   makes 400 independently expected calls per leaf. The MASM caller sets
   all eight Microsoft x64 nonvolatile integer GPR canaries, reserves 32 bytes
   of home space, sets four home-space canaries and checks RSP returned to its
   pre-call value. Home-space unchanged is an intentionally stronger property
   of these no-body-memory-access leaves, not a general ABI obligation.
5. An independent Python readback reconciles all 2,800 input/result and integer
   ABI rows, 14 loaded-image mapping/RVA observations and exact PE file/object
   bytes. Only the completed actual Windows run may report native execution;
   the workflow retains partial evidence on failure and never declares a
   skipped, queued or synthetic result successful.

See [Microsoft ML/ML64 command line](https://learn.microsoft.com/en-us/cpp/assembler/masm/ml-and-ml64-command-line-reference)
and [Microsoft x64 calling convention](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention).

The job uses only existing pinned GitHub checkout/Python/artifact actions,
`contents: read`, a pinned existing Z3 dependency, standard hosted runners and
their existing VS tools. No private credentials, local user Windows host,
POCKET/RAZR device, or package installation or deployment on user devices is involved.

## Verified locally (Linux, not a Windows execution result)

- Six hosted-gate regression tests cover exact seven-object preparation and
  independent reproof, complete PE parser controls, wrong exports/forwarders/
  writable/alias/mutated bytes, synthetic-only output/RVA/canary mutation
  controls, and refusal to claim Windows execution on Linux.
- The installed GNU PE cross-linker accepted the seven original COFF objects
  and emitted a static diagnostic-only PE. The independent binder found all
  seven actual unchanged complete text extents. Static PE SHA-256
  `74ba927655ccaf9bfd5feb20af2000458552ae40dc40594385012d5b28759ebc`.
- The Linux LLVM MASM syntax checker 21 and LLD 21 cross-tool accepted the
  exact Windows observer assembly and seven unchanged COFF objects.
  The observer object contains a single ordinary external
  `observe_win64_leaf` and its own .xdata/.pdata. Observer object SHA-256
  `165fe094f24f1a62b72fd1a8454e1f7e39986d765f821877339c4d52c1865a14`.
  Static diagnostic-only PE SHA-256
  `095e22b93997accb52c9776eaa9d4bcb3ec1e7a6580e7d6f04ff3b12d3743145`.
  Independent PE binder rechecked all seven complete original extents.
  Neither cross-tool image was executed or was the complete Windows C caller.
  The initial Linux LLVM parser rejection of an unsupported CASEMAP directive
  was addressed by using the documented MSVC /Cp flag; the retained final
  observer assembly is the exact tested syntax.

The actual Windows hosted runner result remains pending until the workflow
finishes and its exact artifact is independently read back. These local
checks do **not** establish MSVC/Windows loader/native execution, Windows
runtime installation, a general Windows ABI or full HIA cross-platform
release. The workflow is concentrated on one narrow finite object profile.
