# HIA Core

HIA is typed abstract assembly and structured Core for AI agents. It checks
explicit control flow, types, effects, capabilities, ownership and borrowed
resources before machine-code generation. Assembly uses the `hia-asm.v1`
header; structured Core retains its versioned primitive or composite schema.
Source files use `.hepta`, with `.core.hepta` for paired JSON projections.
The `hia` command and `hepta.hia.*` wire schemas retain their names.

The native Linux x86-64 implementation includes HIA programs for parsing,
verification, lowering, object and executable construction, source inventories,
release packaging, Store and Worker policies, and build admission within their
explicit domains. Complete release acceptance requires the matching gates below. The retained
assembly adapters supply bounded operating-system and machine-call mechanisms.
Their exact bytes are source-bound with the HIA programs that use them.

[CURRENT.md](docs/CURRENT.md) explains how to identify the selected source and
read its matching acceptance evidence. A source manifest or an earlier
successful build does not qualify a changed checkout. Component results and complete release acceptance
have separate scopes.

## Fixed installation profiles

The canonical native distribution uses `native-c703-v1`. The separate
`agent-extended-v1` reference distribution preserves the main branch's Typed,
scalar-leaf and finite ARM interfaces. Each distribution has a fixed installed
catalog and its own source contract, installation and qualification. The profile
is chosen during construction; a tool request cannot switch it. See
[installed Agent contract profiles](docs/HIA_AGENT_INSTALLED_CONTRACT_PROFILES.md).

This source composition awaits its own complete generation and release
acceptance. Earlier component or platform results retain their original source
identities. The extended distribution retains its declared hosted seed and
reference owners; it does not establish a wholly HIA-native product.

## Use an installed release

Ordinary pip builds install the complete native command and Worker package.
Python import API users must explicitly select the reference profile. See
[Python package distribution and its qualification gate](docs/HIA_NATIVE_PYTHON_DISTRIBUTION.md)
for the interface change, build commands and matching cold-input requirements.

The standalone release contains `hia` and the companion programs its pinned
dispatch table names. The public CLI supports capabilities, Core verification,
assembly admission, compilation, assembly rendering and opcode discovery.

```sh
hia capabilities
hia check-assembly examples/hia_bootstrap/bytesum.hepta
hia verify examples/hia_program/counter.hepta
```

For a captured [HIASET01 release collection](docs/HIA_NATIVE_RELEASE_COLLECTION.md),
check its supplied digests and use its matching `hia-release-set` installer in a
new private directory. `SOURCE_COMMIT` is supplementary provenance; the package,
source manifest and actual executable hashes remain authoritative.

```sh
sha256sum --check SHA256SUMS
chmod 500 hia-release-set
mkdir -m 700 hia-install
digest=$(sha256sum store.hiapack | cut -d ' ' -f 1)
env -i PATH= ./hia-release-set install "$PWD/hia-install" "$digest" < store.hiapack
env -i PATH= ./hia-release-set verify "$PWD/hia-install" "$digest" < store.hiapack
env -i PATH= "$PWD/hia-install/$digest/hia" --version
```

The digest selects the immutable installation. Selecting a running Worker,
changing an active release and installing runtime job routing are separate
state transitions with their own current-generation and byte-identity checks.
Package verification alone does not establish that a live endpoint uses it.

### LLVM compilation dependency

The public LLVM compilation API uses a complete external Clang installation.
Its native driver admission accepts major versions 20 through 99 for the admitted
Linux x86-64 target. The default tool name is `clang`; the driver verifies the
actual executable's version and target before compilation.

Native Worker child launches use an empty environment. In that environment,
the native tool resolver searches `/bin:/usr/bin`. A caller invoking the API
inside an existing process uses that process's actual environment; an explicitly
empty `PATH` makes a bare tool name unresolved. The source construction and
reconstruction commands below retain their empty-`PATH` execution conditions.

## Build and qualify from source

### Supply an admitted Linux x86-64 bootstrap

The `Makefile` takes explicit `BOOTSTRAP` and `NATIVE_BUILD` inputs.
`BOOTSTRAP` is an absolute directory containing the seven admitted Linux
x86-64 native seed tools and their corresponding manifest. Verify every
seed against that manifest's digests before use. `NATIVE_BUILD` is the
absolute path to the matching source-bound `hia-cold-build` executable.
Its own digest, source identity and construction evidence must also match
the selected construction inputs.

The checkout includes the fixed bootstrap trust inputs in
`native/bootstrap/linux-x86_64/`, together with their manifest and
construction evidence. Continue to supply `BOOTSTRAP` and `NATIVE_BUILD`
explicitly after checking those recorded identities. The release and
installed-source-rebuild records bind the actual seed locations and bytes
to the particular source build being qualified.

Use a dedicated checkout owned by your account on an executable local
filesystem. Native source capture requires private directories and read-only
input files. After checking the input manifests and digests, replace the
absolute paths below with those admitted inputs. These commands set the
checkout modes and write build outputs into a new directory under your home.

```sh
set -eu
umask 077
HIA_SOURCE_ROOT=$(pwd -P)
HIA_BOOTSTRAP_BIN=/absolute/path/to/admitted-native-seeds
HIA_COLD_BUILD=/absolute/path/to/matching/hia-cold-build
git ls-files -z | xargs -0 -r chmod u=rX,go= --
find . -path ./.git -prune -o -type d -exec chmod 700 -- {} +
HIA_BUILD_ROOT=$(mktemp -d "$HOME/hia-native.XXXXXXXX")
/usr/bin/env -i PATH= LANG=C LC_ALL=C /usr/bin/make \
  SOURCE="$HIA_SOURCE_ROOT" \
  BOOTSTRAP="$HIA_BOOTSTRAP_BIN" \
  NATIVE_BUILD="$HIA_COLD_BUILD" \
  OUTPUT_PREFIX="$HIA_BUILD_ROOT/hia"
```

The `Makefile` sequences the native entries below. Each entry retains its
source and result checks. A changed checkout needs matching source-bound
construction inputs and fresh qualification. The bootstrap manifest and
evidence identify their own admitted source and executable bytes.

### Native construction stages

The native workflow has three explicit public stages. Each output directory must
be new. Each named input is an absolute path to the captured, matching artifact;
directory names do not confer authority.

| Stage | Native entry and required inputs |
| --- | --- |
| Construct the cold toolchain | `hia-cold-build --source ABS_SOURCE --bootstrap ABS_BOOTSTRAP --output NEW_ABS_BUILD` |
| Run complete cold qualification | `hia-cold --source ABS_SOURCE --output NEW_ABS_COLD --toolchain ABS_TOOLCHAIN --bundle ABS_DESCRIPTOR` |
| Admit the actual result and construct the source builder | `hia-source-bootstrap --source ABS_SOURCE --cold ABS_COLD --bootstrap ABS_BOOTSTRAP --output NEW_ABS_BUILD` |

The first stage executes the source-bound production recipe with the admitted
independent seed roots. The second runs the complete 60-phase catalog, including
independent references, B0/B1/B2/B3, the changed-source generations and all
required original/modified qualification families. Its computation deadline is
180 seconds, followed by at most three seconds to confirm process cleanup.
The third captures the actual B3 and cold report, performs strict report/source
admission before executing B3, and constructs and rebuilds the ordinary source
builder. It rechecks the captured inputs before issuing its final receipt.

The installed `hia-source-build` then compiles, packages and checks HIA source
kits and native release members. The complete release gates additionally require
the ordinary source build, package installation, Worker installation and an
installed whole-source rebuild. These stages retain their own evidence; a
successful fixed point does not imply they completed.

The cold construction output contains `cold-bundle.hiadat`, `hia-cold`,
`hia-cold-build`, `hia-source-bootstrap` and the source-bound toolchain roots.
The post-cold output supplies the ordinary native entry and its capabilities:

```sh
hia-release-build --output NEW_ABS_RELEASE --compiler ABS_B3 --cold-report ABS_FINAL_COLD_JSON --source ABS_SOURCE
```

The ordinary entry also accepts the explicit `--timeout-seconds SECONDS`
option. Its compiler and report must match the captured complete cold run.

- [Self-host compiler and complete cold contract](docs/HIA_SELF_HOSTING_CORE.md)
- [Cold toolchain build entry](docs/HIA_COLD_BUILD_ENTRY.md)
- [Post-cold source bootstrap](docs/HIA_COLD_SOURCE_BOOTSTRAP_ENTRY.md)
- [Ordinary native source builder and release member formats](docs/HIA_NATIVE_SOURCE_BUILD.md)
- [Machine-readable compiler support](docs/HIA_SELFHOST_CORE_SUPPORT.json)

## Agent and proof contracts

Agent operations bind immutable Core, artifacts, context, objective, workload,
target, installed implementation and generation. Discovery supplies the actual
tool catalog and validation profiles. Verification, emission, evaluation,
adoption, use and rollback retain distinct decisions. A serialized receipt is
evidence about its exact subject; it grants no execution authority by itself.

- [Installed native Slot inspection and generation leases](docs/HIA_NATIVE_SERVICE_SLOT_LEASE.md)
- [Reading scoped proof results](docs/HIA_AGENT_PROOF_RESULTS.md)
- [Independent Safe Core machine validation](docs/HIA_SAFE_CORE_MACHINE_VALIDATION.md)
- [Explicit machine plans](docs/HIA_AGENT_MACHINE_PLANS.md)
- [Borrowed-buffer invocation and lifecycle](docs/HIA_AGENT_BUFFER_LIFECYCLE.md)
- [Planning, budgets and complete cost evidence](docs/HIA_AGENT_MACRO_POLICY.md)
- [Borrowed-byte ABI and finite bootstrap components](docs/HIA_DIRECT_BYTE_BOOTSTRAP.md)

The self-host compiler has a bounded language profile. Independent machine
validation has a narrower, separately selected model. Finite native tests,
source closure and byte fixed points do not prove the entire language, hardware
ISA or physical execution environment sound. Unsupported input, unknown proof,
expired budget and unconfirmed process termination remain explicit failures.

## Extended reference interfaces

The explicit `agent-extended-v1` reference distribution exposes a Python-hosted
`hia` bridge. An explicitly selected
[two-image HIA CLI owner](docs/HIA_NATIVE_CLI_CONTROL_RECOVERY_20261111.md)
now controls all fifteen actions, argument/help/error presentation, sequencing
and current selfhost-build selection. Semantic action bodies, file policy and
successful JSON presentation remain named foreign owners; this is not a
standalone wholly native CLI.
The independently built
HIA-native stdio application supports `capabilities`, `verify`, `compile`,
`render-assembly`, direct HIA-source `assemble`, `check-assembly`, and `catalog` on
Linux x86-64 without Python at runtime; see [native stdio](docs/HIA_AGENT_STDIO_NATIVE.md).
The ordinary `hia build --backend selfhost` route can explicitly select an
operator-pinned HIA compiler for bounded primitive Core v8 ELF objects. Its
native frontend and code generator execute without the Python emitter or an
external linker; the CLI, admission and publication bridge remain hosted.
See [native compiler selection and its supported profile](docs/HIA_PROGRAM_SELFHOST_BUILD.md).
The separate [native patch application](docs/HIA_CORE_PATCH_CLI.md) performs
snapshot-bound edits with native whole-Core checks of both base and candidate.
The [native patch-result application](docs/HIA_CORE_PATCH_RESULT_CLI.md) also
constructs the complete diagnostic bytes. Its explicit ordinary Agent route
consumes and stores opaque payload bytes, preserving the existing request journal.
An explicitly selected [native nominal type session](docs/HIA_COMPOSITE_TYPES_NATIVE.md)
owns declaration checks, generic binding, finite layouts and partial-record
obligations for all four composite versions, source-level returned-loan origins,
parameter admission and task-protocol checks. A separately selected
[native task-helper generator](docs/HIA_TASK_HELPERS_NATIVE.md) constructs the
complete start, poll, cancel, join and close Core functions. The selected
[complete function bundle](docs/HIA_COMPOSITE_FUNCTION_NATIVE_DESIGN.md) owns
nominal SSA/CFG, record/enum/partial/task operations, terminators and generated
entry-name loan binding in HIA. The [complete selected nominal route](docs/HIA_COMPOSITE_NATIVE_INTEGRATION.md)
also moves constructor admission, ordered signatures, complete function/helper
aggregation, late limits, exports and primitive schema selection into HIA.
Its five explicit owners use eleven images; the surrounding bridge retains
foreign-object and packet custody. Within this extended distribution, the default route and durable Agent retain
their hosted owners; the canonical native distribution is qualified separately. Native normalization preserves the existing primitive Core recheck.
An explicitly selected [native worker request kernel](docs/HIA_WORKER_REQUEST_NATIVE.md)
owns ordinary JSON, finite binary64 canonical bytes, request digests and envelope
admission while preserving the existing service's durable request identity.
An explicit [native journal owner](docs/HIA_AGENT_JOURNAL_NATIVE.md) supplies
reservation, replay, conflict and unknown decisions and canonical response/cost
instructions; SQLite durability and tool effects retain their existing owners.
The [pinned helper bundle](docs/HIA_NATIVE_HELPER_WORKER.md) selects existing
kernels and that journal through ordinary worker callers. Selected
[execution budgets](docs/HIA_EXECUTION_BUDGET_NATIVE.md) preserve the original
SQLite accounting and unknown-outcome fencing. Selected
[candidate attempt budgets](docs/HIA_CANDIDATE_BUDGET_NATIVE.md) preserve the
original context counter, request replay and committed charges. Selected
[slot and lease state](docs/HIA_SLOT_LEDGER_NATIVE.md) also owns adoption's
evaluation-completion, outcome and net-benefit decisions, while the existing
store retains SQLite effects, receipt binding and request replay. Selected
[retirement state](docs/HIA_RETIREMENT_STATE_NATIVE.md) owns release decisions
while the original process retains actual foreign resources and system calls.
The separate [native release installer](docs/HIA_RELEASE_INSTALL_NATIVE.md)
checks and publishes a bounded immutable release from an operator-pinned bundle.
It does not select the active worker or replace the service journal.
The [native release selector](docs/HIA_RELEASE_SELECTION_NATIVE.md) verifies
installed release bytes and provides explicit status, compare-and-swap
activation and previous-release rollback. Its durable selection is independent
of the ordinary worker; default service migration remains open.
Full native Agent editing/persistence, modules/build, runtime and installation
acceptance are still open. No interpreter, Rust or LLVM fallback is selected by
the Agent entry. Standalone Core research backends remain explicitly scoped.
