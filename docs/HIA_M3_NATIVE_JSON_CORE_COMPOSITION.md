# Explicit M3 private JSON and Core composition

This development profile adds two actual M3-built JSON owners to the separately
admitted M3 native Core installation. It preserves the existing four v9 object
profiles. It is an explicit selection, not a default Worker or Runtime upgrade.

| Contract | Exact value |
| --- | --- |
| Worker wire | `module-built-classic-v9-generational-native-json-core-object-development-v1` |
| Composition profile | `hia.current-v9-generational-module-native-json-core-compiler-linux-x86_64.v1` |
| Outer schema | `hepta.audit.current-v9-generation-native-json-core-installation.v1` |
| Manifest basename | `module-generation-json-core-manifest.json` |
| CI projection kind | `generation_core_json` |
| Private descriptor schema | `hepta.hia.m3-private-json-owners.v1` |
| Raw observation schema | `hepta.hia.module-core-json-intake-observation.v1` |
| Same-call Core observation schema | `hepta.hia.module-core-json-admission-observation.v1` |

## Construction and original custody

The input is the original selected M3 Core outer manifest. Its original M0,
unchanged 19-stage generation chain (175 calls), separately completed 16-call M3
installation, and one actual M3 Core compilation remain required. The selector
does not rewrite their receipts or treat another source root as the original.

`build_json_core_profile.py` invokes that actual M3 entry twice: once with
`examples/hia_bootstrap/json_decode.hepta`, once with
`examples/hia_bootstrap/json_canonical.hepta`. It retains each complete source,
actual output prefix, full output and workspace, guards, physical nine-field
captures, and the original process request. Each call's monotonic start and end
must lie inside the same original owner window. The original M3 three-buffer ABI
and role capacities remain unchanged.

The compilation owner retains wall 20 seconds, CPU 10 seconds, address space
256 MiB, stack 8 MiB, and cleanup 3 seconds. The controlled interruption occurs
after both actual calls and their complete buffers are saved. The parent must
observe the expected termination and ECHILD, recheck the entire original
storage, and refuse publication. A successful recovery starts in a different
fresh output directory and makes two new calls. A pending, partial, UNKNOWN or
interrupted result is not selectable.

Publication renames a completed staging directory atomically only after all
checks. The two new inner manifests use image basenames. The outer manifest
binds the original Core outer path and original nine-field capture. The private
descriptor binds the original Core inner manifest, both JSON inner manifests,
and the same actual M3 compiler image SHA. The Core helper bundle is unchanged.

The versioned source closure includes the selector, builder, raw-intake owner,
service and Worker routing, both original JSON sources, the generation driver,
controls and this document. Fresh qualification begins with a new M0 built
from the final clean candidate in its fixed original source root. Historical
d0be or other source results do not qualify a changed candidate.

## Private routing and the five stages

The private JSON images are fixed instances belonging to one process and
thread. They are neither global class replacements nor environment selections.
The only existing `native_helpers_sha256` still identifies the single Core
helper bundle. Setting either JSON environment selector, including an empty
value, is refused in this profile.

Only `agent_program` and Core-JSON `agent_candidate_import` enter this raw
artifact scope. RPC envelopes, metadata, public dict inputs, assembly inputs,
and other profiles retain their original paths. A ContextVar token and a
private per-owner checkpoint bind each call; nested calls and foreign-thread
access refuse. Exit and exceptions restore the token. A failed call clears
prior success and cannot publish an old successful admission.

| Stage | Actual owner | Input | Limits |
| --- | --- | --- | --- |
| `edit_decode` | JSON decoder | Original artifact bytes | 262144 nodes, depth 128 |
| `core_submitted_decode` | JSON decoder | Same original bytes | 262144 nodes, depth 64 |
| `core_canonicalize` | JSON canonicalizer | Same original bytes | 262144 nodes, depth 64 |
| `core_detached_decode` | JSON decoder | Actual canonical result | 262144 nodes, depth 64 |
| `primitive_core_admission` | Core admission | Same canonical bytes | Original Core bounds |

The original 8 MiB input limit is unchanged. A completed primitive intake has
exactly three decoder API completions, one canonicalizer completion, and one
Core completion in that order. The schema restriction consumes the original
decoded document classification, without a second host payload parse. Original
Core errors still precede profile acceptance. Composite and other nonprimitive
inputs do not gain this profile's primitive intake claim.

Retained observations bind the original artifact reference, original and
canonical byte lengths and hashes, each stage's actual inputs and budgets,
scope and invocation, all three owners and the M3 compiler. Consumers check
those original fields; reading or replaying an observation is not a new native
execution or a restoration of physical custody. An error without a completion
observation does not mean that no native entry was attempted.

## Host responsibilities and authority

The native decoder handles JSON syntax, Unicode, keys and hierarchy. The native
canonicalizer handles the admitted integer/string/bool/null wire subset. Python
still converts UTF-8 API values, materializes foreign integers and objects,
enforces structure limits and snapshots, handles composites and VerifiedProgram
custody, allocates scratch memory, owns processes, publishes artifacts, and
maintains the Worker journal. Metadata and RPC JSON remain hosted.

The profile emits canonical objects only. It grants no evaluation, adoption,
rollback, slot invocation or slot-status authority. It does not prove parser
refinement, compiler correctness, all-input equivalence or a self-hosted Worker.
The complete 126-function, 1520-block, 8057-operation compiler subject remains
an object-only Worker case. Its resource-bearing `f0` remains unexported and
refused at the original Core boundary. Actual installed M3 construction calls
are distinct from executing the emitted complete-compiler object; the latter
continues to have zero target invocations.

## Commands and independent observations

Use the final candidate's original source root and a fresh canonical external
output path. The environment must omit ambient `HEPTA_` and `HIA_` selectors.
The shown SHA placeholders mean exact hashes of the original files, not a
release assertion.

```sh
python -I -S -B experiments/hia_compiler_modules_v9_generations/build_json_core_profile.py \
  --core-manifest /absolute/original/module-generation-core-manifest.json \
  --core-manifest-sha256 EXACT_CORE_OUTER_SHA \
  --expected-head EXACT_SOURCE_HEAD --output /absolute/fresh/json-interrupted \
  --interrupt-after-native

python -I -S -B experiments/hia_compiler_modules_v9_generations/build_json_core_profile.py \
  --core-manifest /absolute/original/module-generation-core-manifest.json \
  --core-manifest-sha256 EXACT_CORE_OUTER_SHA \
  --expected-head EXACT_SOURCE_HEAD --output /absolute/fresh/json-recovered

python -I -S -B experiments/hia_compiler_modules_v9_generations/run_json_core_controls.py \
  --manifest /absolute/fresh/json-recovered/installation-files/module-generation-json-core-manifest.json \
  --manifest-sha256 EXACT_JSON_OUTER_SHA \
  --expected-head EXACT_SOURCE_HEAD --output /absolute/fresh/json-controls

python -I -B experiments/hia_compiler_modules_v9_generations/run_json_core_worker_qualification.py \
  --manifest /absolute/fresh/json-recovered/installation-files/module-generation-json-core-manifest.json \
  --manifest-sha256 EXACT_JSON_OUTER_SHA --output /absolute/fresh/json-worker
```

The host Worker observer uses an isolated normal-site interpreter with the
schema dependency admitted before any tool call. Native builders and control
children retain `-I -S -B`. The ordinary Worker retains its original 45-second
per-process owner and 600000/10000 ms context/native budgets.

The functional controls separately observe raw word-memory programs, invalid
JSON and recovery, the complete compiler, its borrowed-export refusal, and real
JSON output/workspace boundary calls with full guarded storage. They forbid the
submitted payload from reaching hosted JSON parsing/encoding or host Core
declaration/body policy. Package mutations never map an image. Ordinary Worker
qualification verifies issued identities, original import/verification/emission
observations, exact complete object re-emission, replay and all existing
object-only refusals. Rust/SSH/MCP qualification is a separate same-source
observation and cannot be inherited from these local results.

The fifth Runtime projection uses the same three explicit Worker arguments
and exact outer/backend hashes. Its new object-selection fields are
`private_json_owner_descriptor_sha256` and `owner_binding`, matching
`producer.description().native_json_installation`. The four existing branches
retain their exact meanings.


## Build all current-module installations from one source

The official orchestration entry builds one explicit profile, an explicit
subset, or all five current profiles. It invokes the existing M0, generation,
M3 installation, native Core and private JSON builders. Dependencies are shared:
an all-profile build creates one M0 and one original M0-to-M3 generation chain.

Run it from the final clean source checkout after its official derived authors
and matching-source cold qualification have completed:

```sh
python -I -S -B tools/build_hia_current_module_bundle.py \
  --all-profiles --expected-head EXACT_SOURCE_HEAD \
  --cold-report /absolute/original/hia-cold.json \
  --cold-report-sha256 EXACT_COLD_REPORT_SHA \
  --output /absolute/fresh/current-module-bundle
```

Use repeated `--profile EXACT_CURRENT_PROFILE` instead of
`--all-profiles` for an explicit subset. The five values come from
`hia_current_module_sources.current_module_profiles()`; the retained
legacy Worker profile is not an alias for a current profile. No profile is
selected by default.

The command checks the exact clean HEAD, original source root, current source
inventory, complete cold report and its original B3 before building. The
classic native Core route explicitly selects the declared
`module-and-cold-source-domains-v3` complete-capture contract. It does
not fall back to the retained v1 source-count boundary.

The five installation CLIs retain their original entry points under the source
owner's 180-second limit and 3-second cleanup. Each native owner retains
20 seconds, CPU 10 seconds, 256 MiB address space, 8 MiB stack and 3-second cleanup.
The generation orchestration runs directly in the isolated bundle process and
owns its original full 180-second controller with 3-second cleanup. It has no
second parent deadline. Its original controller request, receipt and streams
remain bound to the result, while entry output is retained separately. The
bootstrap's two output environment variables, import path and output streams
are restored on success and failure. No stage is a separate 300-second
qualification, and late or incompletely reaped children are not accepted.

| Current profile key | Selected outer manifest |
| --- | --- |
| `classic-v9` | `module-manifest.json` |
| `classic-v9-native-core` | `module-core-manifest.json` |
| `classic-v9-generational` | `module-generation-manifest.json` |
| `classic-v9-generational-native-core` | `module-generation-core-manifest.json` |
| `classic-v9-generational-native-json-core` | `module-generation-json-core-manifest.json` |

`bundle-result.json` indexes the requested profiles' exact outer
manifest paths and SHA256 values. Each entry has passed its existing complete
selector and retains its original nested source, owner and installation
relationships. Use that entry's manifest and hash with the explicit
`current-module` API or hosted CLI selection. The API arguments are `manifest`
and `manifest_sha256`; the hosted CLI retains `--selfhost-manifest` and
`--selfhost-manifest-sha256`, together with `--backend current-module` and
`--module-profile`. The index itself is
not a producer manifest. The command never substitutes an inner
`compiler-manifest.json` for the selected outer manifest.

Keep the entire output directory and original checkout at their recorded
paths. This is an administrator installation in that checkout, not a portable
archive: copying matching bytes cannot recreate the original inode identities
or process receipts. A failed stage stops further construction and leaves a
`bundle-failure.json` record without a successful bundle index.
Retained completed stages remain their own evidence, with their original
scope.

A successful build establishes these development installations. Actual public
API/CLI object equivalence, ordinary Worker observations, MCP integration,
release qualification and target execution remain separate same-source checks.
The orchestration tests use finite unexecuted fixtures to test routing and
refusals; they do not establish a native bundle.
