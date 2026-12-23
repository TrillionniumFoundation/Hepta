# M3-produced native Core composition

This opt-in development profile composes the complete installed M3 module
compiler and the existing complete HIA Core admission program. It leaves the
first three worker profiles distinct.

## Related M0 Core composition source-count contracts

The M0 Core composition builder at
`experiments/hia_compiler_modules_v9_worker/build_core_profile.py` has three
explicit source-count contracts. Its retained `cold-source-members-v1` contract
still refuses more than 2,048 complete cold source members. The one fixed
generated `docs/HIA_SELFHOST_CORE_SUPPORT.json` remains outside that cold member
count and is captured and pinned. A larger current checkout cannot enter v1.

The retained `module-and-cold-source-domains-v2` contract composes the complete
independently validated cold source identity, the original module source member
set, and the unique generated support contract. Its cold bound remains the
single 1 MiB complete source map; v2 does not acquire a new file-count limit.

New current M0 Core builds must pass
`--source-count-contract module-and-cold-source-domains-v3`. This selects the
v3 installation, source-map and build schemas and the
`hia.current-v9-module-native-core-compiler-linux-x86_64.v3` profile. V3 adds a
4,096-file bound on the complete capture, including the unique generated
support contract exactly once. The bound is checked against the same
validated snapshot before opening source members. The complete graph records
the selected contract, both member sets, their exact overlap, source counts and
byte totals. No source is removed to fit the bound.

Module members remain bounded at 2,048 in all three contracts, including the
support contract already present in that module set. The complete v2 or v3
graph, including all pins and both member lists, must fit in the original
single 1 MiB map. Individual source files retain their original 4 MiB limit and
the installation manifest retains its 65,536-byte limit. Every captured member
is read and rechecked; neither version splits the map into separately admitted
parts.

The public Worker selector remains explicit and operator-pinned. It chooses
the contract from the already admitted manifest and never falls back to a
different version. The builder's omitted flag continues to select v1. The
manifest carries the full selected contract, and the registry and generated
support document project the same three declarations and current v3 arguments.

Source controls retain the v1 2,048/2,049 boundary and distinguish the v3
4,096/4,097 complete-capture boundary from v2's byte-only cold bound. The
complete retained v1 source domain is checked separately; no current files are
removed to simulate it. All original compilation, native execution and
cleanup budgets remain in force. No source-count contract conveys native
qualification.

The later M3-generation Core and private-JSON compositions retain their own
existing module-source graphs and original generation records. They are not
relabeled as this M0 Core v3 installation.

## Identity and authority

The worker profile is
`module-built-classic-v9-generational-native-core-object-development-v1`.
The outer schema is
`hepta.audit.current-v9-generation-native-core-installation.v1`, with profile
`hia.current-v9-generational-module-native-core-compiler-linux-x86_64.v1`.
The selectable basename is
`installation-files/module-generation-core-manifest.json`.

The outer package references the original M3 manifest by canonical absolute
path, exact SHA256 and all nine opened-file fields: device, inode, mode, uid,
gid, link count, size, mtime_ns and ctime_ns. It retains the original M0 root
and HEAD, unmodified nineteen-stage M0-to-M3 lineage, all 175 generation calls
and the separate successful 16-call M3 installation. Exact stage names,
predecessor admissions and original candidate prefix custody distinguish M3
even when another generation produces equal machine bytes.

The Core manifest uses the existing low-level
`hepta.hia.core-admission-native.v1` schema. Its compiler_sha256 is the actual
M3 linked image used by this new invocation. No cold-origin Core build receipt
or prior M0 Core package is substituted. The helper bundle has exactly one
selector, `HEPTA_HIA_CORE_ADMISSION_MANIFEST`, pinned to this Core manifest.

Generated subject objects remain unexecuted. The complete 126-function compiler
subject still follows the object import/emission path, with f0 resource exports
refused. Executing the fixed compiler fixture to build the Core owner does not
grant a tool caller permission to execute a generated target.

## Actual compilation and custody

`build_core_profile.py` consumes the actual M3 installation, its original
generation directory and original installation backings. It reconciles all
175 and 16 earlier calls before and after the new Core compilation. The new
child unpacks the original M3 objects and linked descriptor, invokes the exact
slot entry through the existing OwnedCompiler and compiles the complete
`examples/hia_bootstrap/core_admission.hepta` input.

Each attempt performs one actual compiler call. Output and workspace retain
their original 1 MiB logical capacities, guards, disjoint live allocations and
complete bytes. The observation includes the true returned u32, slot ABI,
source immutability, compiler image identity and monotonic start/finish inside
the original owner request window. Limits remain wall 20 seconds, CPU 10
seconds, address space 256 MiB, stack 8 MiB and cleanup 3 seconds.

The parent reads original mutable backings only after complete ECHILD cleanup.
The returned prefix becomes the Core image; the full output tail must retain
its original fill. Complete output/workspace hashes, identities and guards
are checked. Original request, owner, result, source, image and backing files
are pinned with all nine fields and rechecked by selection. A copied package
can retain references to present originals; it never recreates their custody.

Controlled interruption follows the actual compiler call and persisted native
result. SIGTERM must be observed and cleanup completed. Its result stays HOLD
with one reconciled call and no selectable manifest. Recovery uses a separate
fresh output directory. Publication stages a closed inventory privately and
performs one atomic rename after all owner, source, buffer, prefix and custody
checks. A later failure retires the published directory.

## Source and command sequence

All new selectors, builders, control drivers, tests, this document and the
complete Core owner belong to the shared source closure. Freeze a new clean
candidate commit before constructing fresh M0. Earlier source or equal-byte
products cannot qualify the new source.

Use absolute paths, task-private TMPDIR, umask 022 and no ambient HEPTA_/HIA_
variables. Native generation and installation keep isolated no-site Python:

```sh
python3 -I -S -B experiments/hia_compiler_modules_v9_generations/build_core_profile.py \
  --module-manifest /absolute/m3/installation-files/module-generation-manifest.json \
  --module-manifest-sha256 M3_PIN --expected-head EXACT_HEAD \
  --output /absolute/core-interruption --interrupt-after-native

python3 -I -S -B experiments/hia_compiler_modules_v9_generations/build_core_profile.py \
  --module-manifest /absolute/m3/installation-files/module-generation-manifest.json \
  --module-manifest-sha256 M3_PIN --expected-head EXACT_HEAD \
  --output /absolute/core-recovery
```

The first command must exit 1 with the specific completed one-call interruption
result and no publication. The second must exit 0 with
`CURRENT_M3_NATIVE_CORE_COMPOSITION_PUBLISHED`, one independently reconciled
Core compile and an exact manifest pin.

Then invoke `run_core_controls.py` with the new manifest, its pin, the same
HEAD and a fresh external output. Package mutations never map code. Three
actual native cases reuse word/memory, complete compiler and f0 borrowed-export
fixtures while forbidding hosted declaration/body verification. Every case
keeps its own wall20/cleanup3 owner. A copied receipt or changed helper cannot
authorize another admission.

Finally use the configured jsonschema-capable observer interpreter with
`-I -B` for `run_core_worker_qualification.py`. The actual host entry checks
normal-site isolated mode and dependency availability before worker dispatch.
It uses the original complete ordinary-worker object corpus with both explicit
M3 and native Core selection. Its schema is
`hepta.audit.current-v9-generation-native-core-installed-worker-local.v1`;
success is
`ACTUAL_INSTALLED_CURRENT_V9_GENERATION_NATIVE_CORE_WORKER_TOOL_PATH_PASS`.
The first three report schemas remain distinct.

## Qualification limits

Source controls, original cold, fresh M0, nineteen generation stages, M3
interruption/recovery, M3 ordinary Worker, Core interruption/recovery, actual
Core controls and the combined ordinary Worker are separate required evidence.
Rust and real MCP/SSH need an explicitly added fourth Runtime profile and
their own matching-source evidence; they are not inherited.

Implementation and pure controls alone do not claim a completed native run.
Hosted strict decoding, snapshots, normalization, VerifiedProgram custody,
allocation, process ownership, publication and worker journal remain. This
development composition supplies no independent all-input refinement proof.

## Catalog source binding for a current pair

The MCP observer binds the complete catalog to the explicitly selected Core
and Runtime Git commits. Both files must have identical bytes, and the worker's
installation catalog digest must identify those same bytes. A digest from a
historical catalog is not a substitute for this source relation.

Before worker installation or MCP transport starts, the observer executes the
original `tools/generate_hia_agent_native_contract.py --check` in the selected
Core checkout. The author still executes all original schema and rejection
checks. It compares both the complete catalog and the complete schema report,
including the author and contract-document identities, without writing either
output. The separate source-check owner uses 20 seconds and 3 seconds cleanup;
a failure, timeout, or unconfirmed cleanup stops the observation. This owner
adds no native call or execution authority and changes none of the original
M0, generation, installation, Worker, or MCP budgets.

The observer retains the exact author request, original owner receipt, stdout,
stderr, selected Git identities, and captured file bytes. It rechecks the
catalog inputs throughout the observation and both complete source identities
in `finally`. The source controls include a successful complete author replay
with zero source-file changes, and rejection after both catalogs, their
digests, and the schema report are changed together. An updated catalog must
come from the original author on the selected source; changing labels or
accepting several unrelated digests does not qualify a pair.

## Current whole Core source

Both current module/Core profiles bind the complete output of
`tools/generate_hia_core_admission.py`, including the existing
`instrument_diagnostics(..., core=True)` transformation. The source closure
includes that author, `tools/hia_native_diagnostic_codegen.py`, and the native
diagnostic protocol. A source control independently replays the original
author without writes and compares its complete bytes with the checked-in HIA
and both producer source maps. A second control changes the Core input and
rebinds all request and native-observation source pins; the fixed current Core
source still rejects it. These source checks do not replace the separate
actual M0 or M3 Core compilation and original functional qualification.
