# Native workspace compilation pipeline

The explicit `hia-workspace-compile` filter composes the **current** HIA workspace
JSON materializer, complete primitive Core admission, HIA Core JSON frontend and
mandatory native HIA semantic compiler inside one copied Linux x86-64 executable.
The full Core type/call/resource/loan/CFG check is mandatory before representation
or compilation; selecting this path never substitutes the old host checker.
It does not carry a
second, older fact-encoder/materializer implementation. It preserves the current
workspace JSON path and its original public names, privacy, cycle and capture
avoidance policy. Default selections remain unchanged; there is no host fallback.

The compiler pipeline accepts **primitive v6–v9**. All modules in one workspace
must declare the same version. Older schemas and nominal types are refused,
never silently upgraded or erased. The compiler retains each version's feature
rules and its existing capacity limits.
Representation is not semantic admission: all private functions are checked,
including unused ones. Invalid SSA and owner drop under a live loan are refused
by full native Core admission before the compiler or stdout. Only ELF relocatable objects are returned;
an executable project still requires linking.

## Build and use

The sealed native release supplies both `hia-workspace-compile` and
`hia-elf-link`. For a project exporting an integer-returning, no-argument
`start`:

```sh
/absolute/installed/hia-workspace-compile < workspace.json > workspace.o &&
  /absolute/installed/hia-elf-link start workspace.o > workspace &&
  chmod +x workspace
```

Build from a clean checkout with a completed matching-source original/modified
cold replay. A completed older-source receipt is not sufficient. Refusal precedes
output creation:

```sh
python -B -m tools.build_hia_core_workspace_pipeline \
  --compiler /absolute/current-cold/B3.image.bin \
  --cold-report /absolute/current-cold.json --output /absolute/new-native
/absolute/new-native/hia-workspace-compile < workspace.json > workspace.o
```

The existing hosted file-custody tool can explicitly select the complete filter:

```sh
python -B -m tools.compile_hia_core_workspace --source workspace.json \
  --pipeline-manifest /absolute/new-native/build.json --output /absolute/new-object
```

Do not provide separate graph/workspace/frontend/compiler selections with this
manifest. The hosted tool checks current source and executable identities, runs
exact immutable executable bytes through a sealed code descriptor, and performs
only wire/file/artifact custody. It does not decode the workspace payload, render
Core, run the host Core checker or fall back to an older bridge. The standalone
filter requires no Python, second executable, payload filesystem opens or PATH.
The build/authoring and file-custody tools themselves **still require Python**.

## Profiles and failure semantics

Existing Core checker/compiler/qualification-child limits and cold deadlines are
unchanged. Input is at most 8 MiB; the linked JSON view is at most 8 MiB, rendered
assembly and ELF output at most 1 MiB. Decoder key scratch uses separate 16-MiB
output views. The shared private arena is at least the current workspace arena
and private graph tables, and is explicitly cleared to the next image's fresh
initialization ABI before reuse. Full Core admission uses disjoint 64-MiB state
and 32-MiB JSON arena regions; these regions are reused only after it returns.
No scratch aliases cross image calls. The unchanged 256-MiB child address limit
still bounds the complete copied filter.

The existing compiler's 128-function, 256-block-per-function and 1,536-total-block
limits still apply even when workspace representation succeeds. The trusted HIA
application packer has an explicitly separate `4 * 1 MiB + 4096` byte bundle
profile for four <=1-MiB images plus their syscall ELF envelope. This does not
expand a compiler source/output/scratch buffer or an existing qualification-child
profile. The v2 bundle magic and build schema reject older three-image bundles;
there is no old-bundle fallback. Other application generators/images are unchanged.

Standalone statuses: 0 success, 2 policy/representation/semantic refusal, 3 byte
or arena capacity, 4 I/O failure, 64 unexpected arguments. Read/write EINTR is
retried. A real nonblocking partial write followed by EAGAIN returns 4 with an
exact output prefix; stdout is not transactional publication. Check the exit
status before publishing. The hosted route checks successful output before
creating its new output directory; existing output paths are not overwritten.

## Finite typed modules across independent images

The registered `scalar_workspace` release DAG adds the separate native product
`hia-workspace-scalar-link`. It accepts the same workspace JSON on stdin and one
public, no-argument entry name. It emits an ELF executable on stdout without
executing it:

```sh
/absolute/installed/hia-workspace-scalar-link entry < workspace.json > program
```

The product calls five HIA owners: the existing workspace JSON materializer,
mandatory complete Core admission, a graph/type-bound per-module projector,
the original typed scalar module producer, and the existing static linker.
The syscall carrier only transports bounded buffers and sequences these calls.
It contains no JSON, symbol, type, instruction or relocation policy, performs no
filesystem opens or subprocess launches, and requires no Python runtime.

This route has the explicit `hia.scalar-module-slots.v1-linux-x86_64` ABI. Its
source domain is primitive Core v8, one block per function, one unsigned scalar
or Boolean result, no effects, and an acyclic call graph. Scalar types are
`u8`, `u16`, `u32`, `u64`, `usize` and `bool`; operations are constants,
wrapping arithmetic, bitwise operations and direct calls within that domain.
The projector preserves each real body and emits only its used cross-module
imports. The module producer independently validates every complete body,
import signature and export signature. The linker retains the original typed
symbol namespace, unresolved-symbol checks and PLT32 relocation checks.

Every module image still has at most 128 definition-plus-import records,
16 parameters per function, 2,048 scalar values and a 1-MiB source, output and
workspace envelope. The workspace graph still has at most 1,024 definitions;
this product admits at most 64 module images and keeps the linker's 8-MiB wire
and output limits and 16-MiB state. The actual `2 + 127 = 129`-definition control
therefore crosses the previous whole-image boundary through separately checked
images. It does not increase any compiler's per-image limit. The five-image
product packer has a separate `5 * 1 MiB + 4096` bundle envelope.

Standalone status codes retain the workspace convention above. Input and all
intermediate outputs stay private until every native owner succeeds; the final
stdout write still has ordinary partial-I/O semantics. The command provides no
adoption authority and adds no MCP tool. The protocol-03 installer publishes a
digest-bound `hia-workspace-scalar-link` alias and
`scalar-workspace-toolchain.json`, binding the actual executable, package and
every HIA/carrier source. It keeps `hia-workspace-compile` and its descriptor.

The ordinary native release DAG captures all inputs, compiles each role twice,
compares complete images, runs the HIA packer, checks the entire five-image ELF,
and recaptures sources before publication. Registration adds stage 37 while
preserving all complete prior 36 stage rows. Development controls exercise the
129-definition case, complete unsigned 64-bit results, all 16 ordered argument
slots, unchanged caller bytes after a callee edit, ABI/type/relocation refusals,
original capacity boundaries, mandatory Core rejection and copied execution
without a host runtime. These are component controls. Matching merged-source
cold, actual ordinary release/wheel construction, installed Worker/MCP and
installed-source reconstruction remain separate acceptance gates.

## Required evidence and remaining closure

Independent VM bytes and refusal canaries precede a fresh native seed. Native
controls cover full four-image packer boundaries, original/modified actual
projects with independent Core VM oracles, public/private symbol policy, native
SSA/loan/invalid-unused-function refusals, copied empty PATH/one exec/no opens or
children, real EINTR/descriptor/memory failures, and 128/129-function partial-write
boundaries. A refusing Core image demonstrably stops a workspace that the actual
compiler would otherwise accept, proving that this additional gate is mandatory.
Source/contract CI, fresh exact-source cold, real source-bound builder
and public-route acceptance, installation/lifecycles and complete current-source
regression are separate gates. No development control substitutes for those gates.

General/nominal Core, runtime/library coverage, durable Agent editing and
persistence, native-only authoring/build/installation and whole delivery remain
OPEN. This route does not qualify an unrelated consolidated main commit, promote
a release, alter a live service or retire older evidence.
