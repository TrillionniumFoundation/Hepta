# Current-source v9 module compiler worker

This explicit development profile installs the complete current v9 compiler
through four HIA owners, the existing 99-byte classic-to-slot bridge and the
HIA Core-JSON CLI packer. The ordinary worker consumes the resulting executable
through `module-built-classic-v9-object-development-v1`.

The frozen `module-built-classic-object-development-v1` profile is unchanged.
The new outer profile does not inherit the historical G3 source lineage. HCC5
module framing and the v5 slot ABI remain transport formats; the source and
installation profile are separate v9 contracts.

## Related current-source selections

The [current entry-point table](../../docs/CURRENT.md#current-explicit-compiler-entry-points)
lists all six explicit administrator-selected compiler profiles. This document
describes the original M0 module compiler and its native Core composition.
The [generation route](../hia_compiler_modules_v9_generations/README.md) retains
the separate M3 construction and installation lineage.

The `complete-object-regenerated-v9-object-development-v1` selection uses the
ordinary Worker's complete compiler object to construct a private compiler
installation. Its [construction and Worker procedure](../hia_compiler_object_closure/README.md)
requires the original 49-owner Worker observation, the complete 34-call object
closure, three installation calls, both interruption controls and fresh
recovery. Its separate `run_object_worker_qualification.py` supplies the actual
word and complete-compiler object observations to this directory's common
`run_mcp_qualification.py`. Select the matching outer manifest and profile
explicitly; its local Worker result and real Rust MCP result are separate gates.

## Build and consume

Use a clean exact public checkout and a fresh report path. The original cold
gate retains its 180-second owner and 3-second cleanup bounds:

```sh
python3 -I -B tools/replay_hia_selfhost_cold.py --output /absolute/new/cold.json
python3 -I -B experiments/hia_compiler_modules_v9_worker/build.py \
  --root /absolute/Hepta --expected-head FULL_PUBLIC_COMMIT \
  --cold /absolute/new/cold.json --output /absolute/new/module-build
```

The builder prints the actual `module-manifest.json` path and SHA256. Select
those exact bytes with the ordinary worker's existing administrator arguments:

```sh
python3 -B -E -s -m hepta.hia_agent_worker \
  --selfhost-module-profile module-built-classic-v9-object-development-v1 \
  --selfhost-compiler-manifest /absolute/new/module-build/installation-files/module-manifest.json \
  --selfhost-compiler-sha256 ACTUAL_MANIFEST_SHA256 --installation-manifest
```

The three discovery hashes and request/response wire protocol are unchanged.
The new producer admits explicit primitive v8/v9 Core with scalar exports and
canonical object output. Module selection requires its paired administrator
manifest and pin and is exclusive with other producer, helper, delivery and
execution selections. Tool arguments cannot select it.

## Source and native evidence

The complete compiler has 126 functions, 1520 blocks and 8057 operations. Its
four original bodies are partitioned without renaming or rewriting. The new
module image is 679936 bytes with its callable slot entry at 676568. The former
profile's 676804 entry is not compatible with this image.

Four independently owned stages make 4, 10, 8 and 16 actual native calls.
Every stage retains the original 20-second wall, 10-second CPU, 3-second
cleanup, 256 MiB address-space and 8 MiB stack bounds. After ECHILD, the parent
reconciles original mutable storage identity, full buffers, guards and actual
returned prefixes. Whole-Core admission precedes module compilation. Source
membership, bytes, metadata, current cold input, exact owner roster and every
stage handoff are rechecked before publication. The installer then reads its
own closed manifest through the same selector used by the ordinary worker.

`run_bridge_controls.py` preserves the original five independent machine
observer fixtures and two HIA packer refusals for the actual 99-byte bridge.
`run_worker_qualification.py` sends real ordinary worker requests for all four
v9 word operations, complete encoding re-emission and durable request replay.
It also imports the complete original compiler Core through the existing path
artifact mechanism, preserving all 126 functions, 1520 blocks and 8057
operations. Its native object uses the eight existing implicit scalar exports;
the positive input does not add an export list or remove any function body.
The gate re-emits that complete object and checks fresh worker request replay.
The original Core interface refuses an explicit borrowed `f0` export during
candidate import, before any producer call; this is a separate negative
control. A workload referring to the same compiler's
existing `f66` helper supplies context structure only; no generated object is
invoked and this gate does not claim execution of the compiler entry.
Its observations are local process evidence; Rust MCP/SSH requires its own
separate gate. `run_admission_controls.py` checks actual installation mutations
without mapping or executing any target image.

## Real MCP observation

`run_mcp_qualification.py` observes both complete subjects through the actual
Rust MCP controller and its SSH-owned worker. It retains path-capture bytes,
native object and encoding receipts, original controller replay and fresh
worker replay. It does not invoke either generated object. Its default
`--worker-profile` is the module-only
`module-built-classic-v9-object-development-v1` selection. The explicit native
Core composition selection and its paired manifest are described below.

The caller must supply all four new object observations from the matching
successful local worker gate:

| Required argument | Actual local artifact |
| --- | --- |
| `--expected-word-object-sha256` | SHA256 of `candidate.o` |
| `--expected-word-object-bytes` | Byte length of `candidate.o` |
| `--expected-complete-object-sha256` | SHA256 of `complete-compiler.o` |
| `--expected-complete-object-bytes` | Byte length of `complete-compiler.o` |

The observer also requires the exact public Runtime and Hepta commits, the
actual Runtime executable, and the new installation manifest and its SHA256.
Historical object sizes, copied PASS reports and local object pins do not
provide MCP qualification.

Choose one explicit environment. `existing-dev-ssh-v1` requires
`--existing-dev-root` and `--existing-dev-ssh-target` for an already working,
same-user loopback SSH connection under the Runtime fixture's existing policy.
It does not alter SSH authentication or service configuration.
`github-disposable-ssh-v1` requires `--allow-disposable-sshd` and the original
actual GitHub-hosted runner environment.
`private-local-ssh-v1` requires `--allow-private-local-sshd` and
`--private-local-root`, together with the paired Runtime's private loopback
fixture. It records that fixture's source SHA256 and uses its private SSH
configuration. Omit the existing-dev and disposable-sshd arguments for this
selection. The three environment selections have separate prerequisites and
cannot be combined; a private-local result retains its own environment identity
and does not inherit the original GitHub qualification. The original 180-second MCP,
120-second worker and 45-second installation-discovery bounds remain intact.
At this source publication the real MCP gate is pending execution; its own
completed report on the exact new sources is required.

This remains an explicit repository development installation. The module-only
profile retains host Python whole-Core admission, partitioning, framing checks, source custody,
process ownership and publication. The module-built compiler is not promoted
to a cold-qualified product by its seed's cold report. This profile provides
no shared delivery, evaluation, adoption, rollback, slot or target execution
authority, no automatic user-module partitioning and no all-input refinement
proof. Its separate positive and negative gates must pass on the precise
published source before merge; this document is not an execution receipt.

## Explicit module compiler and HIA Core composition

`module-built-classic-v9-native-core-object-development-v1` adds the existing
HIA whole primitive Core owner to this current-source module installation. Its
separate `module-core-manifest.json` binds the complete original module package,
the exact current cold source closure, one native build of
`examples/hia_bootstrap/core_admission.hepta`, and the original native output
and owner observations. It does not accept the module-only manifest as a
composition manifest or permit a separately selected helper bundle.

The existing Core source is 382714 bytes with SHA256
`24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3`.
Its implementation source uses the v8 language and its admitted input domain
already includes v9 and all four word-memory operations. The composition
reuses this implementation and its strict admission errors.

The complete original compiler is a real admissible-sized subject: 1170914
canonical bytes, 128054 JSON nodes, depth 9, 126 functions, 1520 blocks and 8057
operations. These are below the unchanged 8 MiB input, 262144-node, depth-64,
1024-function and 4096-block-per-function limits. Its existing scratch formula
allocates 56787072 state bytes and 15851042 arena bytes, plus the source bytes.
Capacity arithmetic and generated-source equality are prerequisites. Only the
actual functional gate establishes that the compiled owner accepts these
complete bytes within its original process budget.

First complete the fresh cold and 38-call module installation above on the
exact public successor containing this composition. Then build the paired
Core owner from that same cold B3:

```sh
python3 -I -B experiments/hia_compiler_modules_v9_worker/build_core_profile.py \
  --module-manifest /absolute/new/module-build/installation-files/module-manifest.json \
  --module-manifest-sha256 ACTUAL_MODULE_MANIFEST_SHA256 \
  --expected-head FULL_PUBLIC_COMMIT --output /absolute/new/core-build
```

This additional build retains a 20-second owner and 3-second cleanup. The
original compiler child retains 10 CPU seconds, 256 MiB address space, an 8 MiB
stack, 1 MiB output and 1 MiB compiler workspace. The installer reads the actual
full output after ECHILD, checks the image prefix and unchanged tail, and
reconciles both source and artifact captures before publication. A copied
package preserves byte identity and does not restore past physical custody.

Select the builder's actual new manifest and SHA256:

```sh
python3 -B -E -s -m hepta.hia_agent_worker \
  --selfhost-module-profile module-built-classic-v9-native-core-object-development-v1 \
  --selfhost-compiler-manifest /absolute/new/core-build/installation-files/module-core-manifest.json \
  --selfhost-compiler-sha256 ACTUAL_COMPOSITION_MANIFEST_SHA256 --installation-manifest
```

The producer enters the original `NativeHelpersBinding` with exactly one Core
helper. `native_helpers_sha256` in both installation identity and every worker
reply is the actual `core-helpers.json` digest. The backend hash additionally
binds the complete composition identity, including its embedded original
module identity. The worker requires no additional helper-selection arguments;
supplying such arguments is still rejected before selection. A Runtime
consumer needs its explicit corresponding enum and a required expected helper
digest, supplied as `selfhost_module_native_helpers_sha256`, for this profile.
That field is a reply expectation, not authority to select another helper.

Whole-Core declaration and body policy now enter the selected HIA owner.
Strict host decoding, bounded snapshots, normalization, `VerifiedProgram`
custody, scratch allocation, process ownership, publication and the worker
journal remain. The producer records an observation only after its actual
native `admit` call completes for the exact canonical subject. Verification
evidence uses `module_native_core_admission`; the native producer receipt uses
`native_core_admission` and `native_core_installation`. Replays preserve the
original observation scope and sequence. A retained record cannot grant
execution authority or prove general machine refinement.

## Composition gates

Run the source contract checks and existing module admission, bridge and worker
gates on the same new public head. The new pure source tests can be run with:

```sh
python3 -B -m unittest tests.test_hia_module_compiler_v9_core_producer
```

They check wire types, CLI exclusivity and independent invalid-input fixtures;
they do not map an image or manufacture a qualified positive package. The
additional actual gates require the real composition builder output:

```sh
python3 -I -B experiments/hia_compiler_modules_v9_worker/run_core_controls.py \
  --manifest /absolute/new/core-build/installation-files/module-core-manifest.json \
  --manifest-sha256 ACTUAL_COMPOSITION_MANIFEST_SHA256 \
  --expected-head FULL_PUBLIC_COMMIT --output /absolute/new/core-controls

python3 -I -B experiments/hia_compiler_modules_v9_worker/run_worker_qualification.py \
  --native-core \
  --manifest /absolute/new/core-build/installation-files/module-core-manifest.json \
  --manifest-sha256 ACTUAL_COMPOSITION_MANIFEST_SHA256 \
  --output /absolute/new/core-worker
```

The first gate admits the original and relocated exact package bytes, then
requires ten targeted rejections after updating the enclosing artifact pins.
It independently exercises word memory, an existing v8 input, the complete
compiler and the original borrowed-export rejection. Native cases forbid the
Python declaration and body functions and retain a separate 20-second owner
and 3-second cleanup for each case. Five invalid Core inputs, twelve retained
observation mutations and a changed-selector control must fail at their
specific boundaries. The original Core size ceilings are unchanged.

The ordinary worker gate retains its 45-second process owners, 3-second
cleanup, 512 KiB request ceiling, existing 8 MiB artifact capture and frozen
context budgets. Both the word and complete-compiler subjects must traverse
import, verification, native object generation, encoding re-emission and
fresh-worker request replay. Every reply must retain the actual Core helper
identity, and verification and compiler receipts must contain observations
bound to that whole subject and this composition. The eight existing implicit
scalar exports are preserved; the compiler's borrowed `f0` export still fails
during Core candidate admission. No generated target object is executed.

## Composition over actual Rust MCP and SSH

### Frozen context lifetime and original refusals

The MCP observer uses the original `Session.freeze` context budget of
600,000 ms for each subject. The word-memory subject's shared-output, profile,
execution, adoption, rollback and slot refusals now run immediately after its
own successful import, verification, object emission and encoding check. The
complete compiler's borrowed `f0` export refusal likewise runs immediately
after that subject's successful full-object checks. Each refusal keeps its
original arguments, exact error code and phase/message assertions.

The observer then performs both original controller-restart and fresh-worker
replays for both subjects, retaining the original responses, requests, owner
inventories and build receipt bytes. Context-bound refusals therefore execute
in their issuing controller while the context is live; unrelated whole-compiler
work and transport restarts cannot extend or refresh a frozen context. No new
context, deadline override, Worker limit change or generated-object execution
is introduced. The public administrator-field injection check remains after
the fresh-worker replay and must still launch no Worker.

This ordering repairs the original `a888a961` Runtime
[run 51182056684](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/51182056684)
failure: its first shared-output refusal reused the word context after the
complete-compiler and restart sequence. The service correctly returned
`E_HIA_BUDGET` at `phase=context` before reaching the expected
`E_HIA_SELFHOST_PROFILE` boundary. That original run remains HOLD. The successor
must pass the complete original qualification at its own source identity;
expired-context refusal is never accepted as a substitute for the original
profile and effect controls.

After the combined local worker gate succeeds, select the new profile
explicitly in the same observer. Supply both object SHA256 values and byte
lengths from that exact `--native-core` gate: `candidate.o` and
`complete-compiler.o`. The manifest is the outer `module-core-manifest.json`
from the paired builder; the observer separately checks its embedded original
module manifest and source identity.

The following form uses an existing same-user SSH connection and requires the
corresponding Runtime successor with this explicit composition enum and its
internal helper reply check:

```sh
python3 -I -B /absolute/Hepta/experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py \
  --worker-profile module-built-classic-v9-native-core-object-development-v1 \
  --runtime /absolute/runtime-binary --runtime-source /absolute/Runtime \
  --expected-runtime-source FULL_PUBLIC_RUNTIME_COMMIT \
  --hepta /absolute/Hepta --expected-hepta-source FULL_PUBLIC_HEPTA_COMMIT \
  --manifest /absolute/new/core-build/installation-files/module-core-manifest.json \
  --expected-manifest-sha256 ACTUAL_COMPOSITION_MANIFEST_SHA256 \
  --expected-word-object-sha256 ACTUAL_CORE_WORKER_WORD_OBJECT_SHA256 \
  --expected-word-object-bytes ACTUAL_CORE_WORKER_WORD_OBJECT_BYTES \
  --expected-complete-object-sha256 ACTUAL_CORE_WORKER_COMPLETE_OBJECT_SHA256 \
  --expected-complete-object-bytes ACTUAL_CORE_WORKER_COMPLETE_OBJECT_BYTES \
  --environment-profile existing-dev-ssh-v1 \
  --existing-dev-root /absolute/private \
  --existing-dev-ssh-target ssh://USER@127.0.0.1:22 \
  --output /absolute/private/new-core-mcp
```

For the original authorized GitHub-hosted scene, select
`github-disposable-ssh-v1` with `--allow-disposable-sshd`, omit the existing-dev
arguments and place the new output under the actual runner's temporary root.
The existing environment checks and original SSH owner capture remain intact.

The observer retains all four actual installation hashes, including
`native_helpers_sha256`, in discovery and captured worker reports. In the
Runtime configuration it maps this fourth value only to
`selfhost_module_native_helpers_sha256`; it does not introduce an external
helper selection. The Runtime must check this expected internal helper in
terminal reports, checker installations and native proof selection.

For both complete subjects, the observer validates the actual HIA Core
observation in verification evidence and in the original object and fresh
encoding producer receipts. Each observation binds the exact canonical input,
composition, process scope and invocation. The fresh encoding observation must
differ from the original object observation. Controller and fresh-worker
replays retain the original response and build receipt bytes and do not claim
a new native admission or compilation.

Actual Rust MCP/SSH qualification for this combined profile remains pending
until this explicit selection completes on its exact new public sources.
Module-only and historical PASS records do not qualify the composition. The
180-second MCP, 120-second worker and 45-second installation-discovery bounds
are unchanged. The entire composition remains an explicit object-only
development selection; evaluation, adoption, rollback, slots, shared output
and alternate producer/helper selections remain unavailable.
