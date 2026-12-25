# Platform packaging and qualification audit — 2026-12-25

## Pinned subjects and reading rule

This is a repository documentation snapshot, **not** a capability declaration,
install receipt, CI gate or execution authorization. It reconciles two different
source trees and the explicitly identified historical artifacts. Results do not
transfer between source trees, ABI/OS targets, or separately selected producers.

- Main observed at [62649f3b05e84ef1309837de52958ca6df8fb923](https://github.com/TrillionniumFoundation/Hepta/commit/62649f3b05e84ef1309837de52958ca6df8fb923), tree `189b18b3532ac745743e4deed2d560ec10250f27`.
- Bounded developer candidate [#2140](https://github.com/TrillionniumFoundation/Hepta/pull/2140),
  observed head [17399543284801097db82c2d72e00ed4de47b6a8](https://github.com/TrillionniumFoundation/Hepta/commit/17399543284801097db82c2d72e00ed4de47b6a8),
  tree `b7cad2874dc35e467bdc3f62739daf5e3fbeb751`. Its checked-in aggregate
  package and host observations name their **tested** source separately.
- [#2050](https://github.com/TrillionniumFoundation/Hepta/pull/2050), explicit
  Mac scalar slot mode, was observed independently as a separate draft. Its
  mode is **not** in either audited registry or Python source inventory here.
  The Mac packaging evidence in #2140 therefore does not establish that mode's
  installation or deployment.

Use the immutable [main registry](https://github.com/TrillionniumFoundation/Hepta/blob/62649f3b05e84ef1309837de52958ca6df8fb923/docs/HIA_LANGUAGE_REGISTRY.json)
and [candidate registry](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/docs/HIA_LANGUAGE_REGISTRY.json)
for exact ordinary route declarations, not the presence of experiment files.
There are six main and eight candidate build profiles. All declare
`native_execution_qualified=false` and `whole_native_delivery_qualified=false`;
the registry itself grants no execution.

## Target and evidence matrix

| Target | Main source declaration | #2140 source delta | Observed qualification (bounded, source-bound) | Still required |
| --- | --- | --- | --- | --- |
| Linux x86-64 LP64 | Default hosted Direct ELF object/shared; explicitly pinned bounded primitive v8/v9 native selfhost and separate complete-pipeline object | Existing five selected native development module profiles remain x86-64; broader selected proposals are not defaults | Actual classic + keyword readback on a prior exact #2140 tree; **also** actual same-source desktop cold timeout below | Exact current-source installed compiler/Worker/Runtime pair, full native ownership and precise scope of verifier and performance |
| Linux AArch64 LP64 | Explicit hosted Direct ELF object, primitive v1–v8, 50 opcode names, layout-only plan | v9 and 54 named opcodes; no ordinary register-assignment plan or general native selfhost claim | Exact main native ARM host job completed successfully (see below); candidate CI remains queued | Candidate source/ABI/loader evidence, general native compiler and installed Runtime; opcode availability is not a proof of all programs |
| macOS ARM64 (minimum 13 for object target) | Explicit hosted primitive-v8 scalar Mach-O object, one function/block, ≤6 args/64 ops, u8/u32/u64, const/wrapping add/sub/mul | Adds explicit hosted scalar module object, ≤8 independent one-block functions, same per-function cap, usize64 + wrapping cast, no effects/relocs/imports | Separate finite physical selected artifacts; actual Darwin ARM64 packaging roundtrip on predecessor #2140; distinct #2050 slot branch is not included | Matching exact-source slot/installed Runtime release, broader Darwin ABI (including stack args, typed modules/resources, floating/vector types), selfhosting and CI |
| Android AArch64 | Explicit hosted primitive-v8 scalar ELF object with the same narrow single-leaf scope | Explicit hosted scalar module ELF object as above | Separate selected API24 Bionic DSO artifacts on actual API36 phone, finite original cases; no Android source-package installation | Ordinary execution/Worker, APK/JNI/Bionic service delivery, broader ABI and GPU/NPU; no checked-in Android device gate in the observed native-platform workflow |
| Windows x86-64 | No ordinary registered source target/profile | Explicit experimental direct COFF scalar/constant-divide and selected PE/link evidence; not an ordinary registry route | Static PE/CRT cross-link and Linux Microsoft ABI diagnostics; actual Windows hosted job failed before native observer (see below) | A genuinely qualified Windows host admission/custody owner, actual loader/ABI and installed release prerequisites; no substitution of Linux calling convention for Windows execution |
| macOS x86-64, Windows ARM64, iOS, other architectures/accelerators | No matching ordinary build/installation profiles in the audited registries | No additional ordinary profiles | No qualification established by this audit | Distinct ISA/object/link/OS/ABI/package declarations, then independent exact-source evidence |

The ordinary selfhost compiler's declared host and target are both Linux
x86-64 LP64; a hosted A64 encoder/object writer or a selected A64 guest
self-generation experiment is not the general selfhost route. The standalone
source/target matrix also does not grant an installed MCP/Worker profile.
The [exact Runtime-pair CI](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/.github/workflows/hia-runtime-exact-pair.yml)
uses the Linux x86-64 host path with separately scoped installed controls.

## Actual source-package and host observations

The [pyproject](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/pyproject.toml)
declares setuptools, `hia-core` 0.3.0, Python >=3.11, optional pinned Z3,
a Python `hia` console entry, and explicit package data; neither a wheel build
nor this package metadata implies target execution. Candidate package-data
declarations differ from main. No published GitHub release was returned by the
repository release listing during this audit, which is not a statement about
private artifacts or external package indexes.

- [Linux x86-64 source sdist composition report](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/docs/evidence/hia-2126-current-sdist-declared-regression-20261225/REPORT.json):
  tested source tree `f4215cd908c07e3730b5f1a20b82ef42eeded09b`.
  2,365/2,365 explicitly declared members byte-exact, 3,427 regular archive
  members including 1,062 implicit members, 11 packaging tests and original
  source gate pass. This is not full developer execution.
- [Actual Mac ARM64 packaging report](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/docs/evidence/hia-2126-current-sdist-declared-regression-20261225/MAC-PACKAGE-REPORT.json):
  tested source `5641d8771d98a1ec31fbf75f29de46c3cd53b6a3` /
  `773363be0c03522fd2e383ae5b8a2a2fee435490`, actual Darwin ARM64 CPython
  3.14.3, 11 packaging tests, sdist 39,263,806 bytes and 2,365/2,365 declared
  members exact. Direct and sdist-derived wheels each 7,243,718 bytes with
  631 exact corresponding payload members and 631 checked RECORD rows; ZIP
  hashes differ. Product installation and target native execution both false.
  This is source-package portability, not universal wheel runtime support.
- [Actual ROG same-source readback](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/docs/evidence/hia-2126-current-sdist-declared-regression-20261225/ROG-CURRENT-READBACK.json):
  same tested 5641d877 tree, Linux x86-64 CPython 3.14.4; classic
  71.410765390 s (11 outer/5,157 nested true), keyword nested
  72.363370489 s (5 outer/5,171 nested true), original 180+3 gate, both
  cleanup complete, exact native fixed points. [Author refresh](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/docs/evidence/hia-2126-current-sdist-declared-regression-20261225/ROG-AUTHOR-REFRESH-SUMMARY.json)
  checked 96 Core authors and 264 generated outputs, no native/formal/release claim.
- [Actual desktop negative](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/docs/evidence/hia-2126-current-sdist-declared-regression-20261225/DESKTOP-COLD-NEGATIVE-REPORT.json):
  same 5641d877 source, Linux x86-64 CPython 3.12.3, original cold
  `QUALIFICATION_TIMEOUT`, owner -9, six outer checks true, no final nested
  report, cleanup complete, keyword not started. The independent ROG success
  does not erase this negative or establish its cause.

These retained files are aggregate receipts, not a replay of the private raw
observations in this audit. None qualifies the later 17399543 head by inheritance.

## Hosted CI: actual job status versus checked-in configuration

The exact [native platform workflow](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/.github/workflows/hia-native-platforms.yml)
is byte-identical on both subjects. It declares independent Linux x64 fixture
production and Linux ARM64 native execution, and dependent Mac ARM64 plus
Linux ARM64 same-source scalar consumers. The Mac job requires actual hosted
Mach-O/loaded-byte ABI observations, not merely an ARM runner label.

- Exact main [run 51574948821](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51574948821),
  [Linux ARM64 job 159402525102](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51574948821/job/159402525102)
  **completed success**. Its actual log ends with mode
  `linux-aarch64-native`, PASS, exact commit 62649f3b... and tree 189b18b3...,
  source manifest SHA-256
  `de67eba074fb1ac17a0546be483b9adf52a0014cc62ba23de6f1da87a9b0df80`,
  4,456 tracked files. Artifact ID 17783406836, 454,300 bytes, available/not
  expired at audit, digest
  `sha256:1c9f7db9040b37b05660cba3c3feacc59f848971bb76590e47fdd4484d2ed08d`.
  Artifact metadata and job log independently read; archive contents were not
  downloaded/replayed. The enclosing run was queued, Linux x64 job queued,
  dependent jobs not listed yet. The successful independent Linux ARM64 job
  is not a whole workflow pass or Mac pass.
- Exact candidate [PR run 51719268457](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51719268457)
  and [push run 51719261467](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51719261467)
  were queued; both independent jobs queued, dependent jobs not yet listed.
  Six PR and five push workflows were all queued in the exact-head listing.
  No exact-head hosted pass is asserted. The candidate's Windows workflow is
  path-filtered push/dispatch only, not an ordinary PR gate.

## Windows: replace the historical “awaiting run” status with observed failure

The historical [#1397](https://github.com/TrillionniumFoundation/Hepta/pull/1397)
COFF gate has an actual completed [run 51552985101](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51552985101)
on `27a34ffbaefb903648096d02d7d6b91c3ef87915`. Linux producer job 159329298621
passed preparation and uploaded the seven original object/proof inputs.
[Windows job 159522016692](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51552985101/job/159522016692)
downloaded input but **failed before native link/load/observer qualification**.
The actual traceback imports the Core API and loaded-source registration,
which reaches `hia_native_admission_io.resolve_path` and raises:

```text
RuntimeError: native Capture admission requires POSIX capabilities
```

Process exit 1; evidence upload reported no output files. The refusing
[admission implementation](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/hepta/hia_native_admission_io.py#L293-L303)
is byte-identical Git blob `c7c36032b2f116a3f7d602a252551bad3c7f5f48` on
that failed source, audited main and #2140. This is a concrete Windows host
admission boundary, not a successful native ABI test or a reason to remove
the existing guard. Earlier static COFF/PE and Linux Microsoft ABI evidence is
still independently useful and stays scoped. No re-run or modification of the
refusing route.

For historical context the exact candidate contains [selected Windows PE
cross-link evidence](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/experiments/hia_win64_ndu_pe_link_20261224/README.md)
and [same-source Linux Microsoft ABI diagnostics](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/experiments/hia_resource_v8_win64_20261224/README.md)
(two runs of 1,077 original calls, no PE launch). The genuine Win64 CRT import
link does not establish actual Windows CRT resolution, unwind or loader behavior.

## Separate earlier physical target scopes

The retained [Mac/Android selected v8 resource experiment](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/experiments/hia_resource_v8_macos_android_20261224/README.md)
records 1,077 actual native calls each on distinct Mac and Android artifacts
with independent loaded bytes/ABI observer; the original v8 source is pinned
to #1510. The [Mac](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/experiments/hia_macos_ndu_word_object_20261224/README.md)
and [Android](https://github.com/TrillionniumFoundation/Hepta/blob/17399543284801097db82c2d72e00ed4de47b6a8/experiments/hia_android_ndu_word_object_20261224/README.md)
selected original v9 NDU application receipts each record 11 cases (6 accepted,
5 refusal/no-write) on exact separately linked target artifacts. They are not
ordinary installation receipts, general target coverage, new current-head
observations, or accelerator qualification.

All future acceptance still requires separately identified exact sources and
qualified target/runtime/installation/evidence scope. No compiler/backend,
guard, package manifest, generated source identity, installed state, device,
native execution, CI configuration or prior failed evidence was changed by
this documentation audit.
