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

The compiler pipeline accepts **primitive v6–v8**. All modules in one workspace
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
output creation. The builder uses the same complete cold-admission gate as the
native frontend builders, including the current native-v2 domain and its original
checks. Native compiler calls retain that report's execution observer; a native
report is never relabelled as a hosted-v1 receipt:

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
still bounds the complete copied filter. The hosted sealed-descriptor route also
sets that 256-MiB address limit, the original 10-second CPU limit and zero core
limit before execution, retaining any stricter inherited soft or hard limit. Its
20-second wall timeout is unchanged. Standalone callers must supply their own
process limits, as qualification does.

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
