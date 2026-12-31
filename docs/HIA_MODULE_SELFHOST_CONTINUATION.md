# Explicit pinned selfhost continuation for modules and local packages

## Interface and unchanged direct route

The module graph still resolves the complete workspace once. Whole-Core
admission and exact declared imports, exports, target restrictions, effects and
returned-loan positions must succeed before compilation. The default
`build_module_workspace` and `build_locked_module_package` backend is
`native`; its direct code generation, linkage and receipt schemas are unchanged.

The optional `backend="selfhost"` selection continues from that complete
admitted Core through the existing pinned native HIA compiler. It does not
project only public functions, inline imported calls or retry a native refusal
with Python code generation.

```python
from hepta.hia_core_api import build_module_workspace, build_locked_module_package

module_result = build_module_workspace(
    workspace, "/new/output/module.o",
    native=selected_graph, target="x86_64-unknown-linux-gnu",
    backend="selfhost",
    manifest="/operator/compiler/compiler-manifest.json",
    manifest_sha256=independent_compiler_manifest_sha256,
)

package_result = build_locked_module_package(
    "/absolute/local-package", original_lock, "/new/output/package.o",
    native=selected_graph, target="x86_64-unknown-linux-gnu",
    backend="selfhost",
    manifest="/operator/compiler/compiler-manifest.json",
    manifest_sha256=independent_compiler_manifest_sha256,
)
```

The graph is independently selected by the caller. A package or its lock cannot
choose a graph or compiler. The compiler manifest must be an explicit absolute
path with an independent lowercase SHA256. Existing compiler source, executable
and original manifest checks remain in the selfhost adapter.

The standalone package command accepts the same explicit build selection:

```sh
python -m hepta.hia_module_package build \
  --directory /absolute/local-package \
  --lock hia.lock.json \
  --target x86_64-unknown-linux-gnu \
  --graph-manifest /operator/graph/manifest.json \
  --graph-manifest-sha256 GRAPH_SHA256 \
  --backend selfhost \
  --selfhost-manifest /operator/compiler/compiler-manifest.json \
  --selfhost-manifest-sha256 COMPILER_SHA256 \
  --output /new/output/package.o
```

Compiler selection is rejected for lock, check and core actions. This adds no
main `hia build` grammar, MCP producer selection or installed Worker alias.

## Bounded ABI and one deadline

This continuation accepts only the original Linux x86-64 primitive v8/v9
object profile. It rejects shared output, AArch64/Mac/Android targets and every
explicit external-linker selection. The API may omit `linker` or pass
`linker=None`; the package command omits `--linker`. The omitted direct-route
linker still resolves to its original `ld` default.

The existing selfhost adapter enforces one to 128 scalar exports, at most
16 parameters per export and at most one result. Its scalar type checks,
primitive-schema checks, byte capacities and compiler-side refusals remain
unchanged. A complete linked Core that the direct backend accepts can still be
outside this narrower compiler profile. Such a refusal is final for this call.

Module/package calls retain their finite (0, 300] second budget with a default
of 60 seconds. Selection, one graph resolution, interface validation, native
compilation and the original publication transaction share a single absolute
deadline. The private continuation does not grant a new compiler clock.
The ordinary standalone selfhost entry retains its public signature, original
30-second default and original (0, 3600] caller budget.

## Retained relationships and map boundaries

Successful module results use
`hepta.hia.module-interface-selfhost-build.v1`; locked-package results use
`hepta.hia.module-package-selfhost-build.v1`. They retain the original complete
graph/interface receipt, exact linked Core identity, object bytes identity and
compiler manifest/executable identities. Package results additionally retain
the original package and lock identities.

The whole checked Core object is passed to the original selfhost adapter,
which calls its original Core admission and checks the expected complete Core
SHA256 before compiler selection. It does not rebuild a smaller export-only
input. Existing original-source maps remain separate explicit link/map APIs.
This build continuation emits neither a new source map nor a machine map; a
graph or source identity does not locate selfhost object instructions.

No result authorizes target execution, proves backend refinement, enables MCP,
changes a default backend or establishes whole-language selfhosting.

## Validation boundary

`tests.test_hia_module_selfhost_continuation.ModuleSelfhostContinuationSourceTests`
contains source-level routing, refusal, deadline and exact-receipt controls.
Its mocked graph/compiler observations are explicitly limited to those
interfaces. They are not substitutes for the existing actual graph, cold
compiler, native object, installed-resource and source-map regressions.

A release containing this addition must separately run the existing complete
regressions and fresh same-source native continuation cases. Those cases must
cover real cross-module calls and internal returned loans, actual manifest and
byte drift, complete source/graph/compiler bindings, an unsupported export ABI
and compiler refusal without a direct fallback. Candidate generation or source
test discovery alone grants none of those qualifications.
