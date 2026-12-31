# Explicit module selfhost Agent object route

The operator profile `hepta.hia.agent.module-selfhost-object.v1` selects the existing native module graph and pinned selfhost compiler independently. It accepts the declared module workspace through the existing `hia_candidate` import format, retains the entire admitted canonical Core, and emits an ELF object through `hia_emit`. The default direct emitter, Typed workspace route, and existing module-built profiles keep their original selection and scopes.

This route's implementation is separate from Rust MCP/SSH transport qualification. The discovery declaration keeps `MCP_available=false` and `Rust_MCP_transport_qualified=false` until the corresponding execution evidence is available. A finite source test or successful object build does not qualify the full transport, installed Worker, or release.

## Operator selection

Supply all five fields to `python -m hepta.hia_agent_worker`:

- `--module-selfhost-profile hepta.hia.agent.module-selfhost-object.v1`
- `--module-selfhost-graph-manifest /absolute/graph-manifest.json`
- `--module-selfhost-graph-manifest-sha256 <complete SHA256>`
- `--selfhost-compiler-manifest /absolute/compiler-manifest.json`
- `--selfhost-compiler-sha256 <complete SHA256>`

The manifests and their adjacent images must satisfy the original ownership, regular-file, no-symlink, single-link and byte limits. The graph manifest keeps its original five-field schema. The compiler keeps its original source, cold-report, executable and provenance admission. Both selections are reread for each request and at scope exit. Their identities are retained in the issued candidate and build records.

Tool arguments cannot select executable paths, replace these pins, add an unreviewed backend, or turn on execution. The operator selection is exclusive with native helpers, other producers, and execution profiles.

## Original interfaces and complete Core

The ordinary module graph resolves explicit imports and exports. The same interface checks preserve namespaces, signatures, effects, returned-loan parameter positions, and target restrictions. The route supports the original primitive v8/v9 selfhost object domain on Linux x86-64 with scalar public exports. Internal calls and resources remain governed by the original checker and compiler. Public resource-descriptor exports remain refused.

A candidate retains the original input bytes, deterministic workspace projection, interface receipt, structural origin, complete canonical Core, and both fixed selections. Verification reruns the original graph and interfaces. Emission reruns admission again, compares the entire canonical byte string and typed canonical JSON metadata to the issued candidate, then passes that complete Core to the original selfhost builder. The module adapter does not inline functions or fall back to another emitter or linker.

The supported proof request is only `core_admission`. Object emission does not establish behavior equivalence, encoding correctness, lowering refinement, machine refinement or target execution. Shared-library delivery, evaluation, adoption, rollback and slot invocation are refused by this profile.

## Mapping and replay

Source and complete source maps use the same completed native graph as candidate admission. Their availability is explicit in candidate diagnostics. Mapping describes original source locations and related loans; it grants no extra admission or execution authority. No machine-location map is supplied by this object continuation.

Completed request replay checks the retained original input, canonical Core, full interface and compiler receipts, all fixed selections, and object bytes. It does not rerun graph construction or compilation. A changed selection or malformed retained relation is refused. New request keys repeat the normal fresh admission.

## Component controls

`tests.test_hia_agent_module_selfhost` contains finite source controls for operator fields, selection drift, typed JSON identity, request journals, schema boundaries, replay and discovery. These tests explicitly mock graph/compiler results and do not claim native qualification.

`tests.test_hia_agent_module_selfhost_native` requires a source-matched fresh cold report. It uses the final ordinary generation `generations[-1]` (B3), builds the graph in its original flat-x86-64 format, and builds the Core JSON compiler from the same B3. It exercises actual graph and compiler calls, whole-Core object equality, v8/v9 internal returned loans, real Python worker pin forwarding, drift/refusal boundaries and independent C object consumers.

The independent C callers run after the object build. Their observations remain distinct from the unexecuted-object build receipt. Rust MCP, SSH, device and full installed-release qualification remain separate.
