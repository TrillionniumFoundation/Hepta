# Complete intermediate workflow history

This source-only component binds both physical workflows at public source
`66217b4d163341a0f90a2d26f0735dd4a3325a39` to every intervening public Git
version and to the exact endpoint admitted by the unchanged service-history
reader. It preserves all old reader bytes, fixture pins, expected counts and
qualification boundaries. It does not switch the workflow entrypoints or
qualify either workflow's current execution.

## Why a separate history component is necessary

The current release-input workflow is 15728 bytes with SHA-256
`1c11c2376d520bf24cb74d98c016bdad36ee267b451bad3f554d221d08736848`.
The current native-source workflow is 38204 bytes with SHA-256
`9fe00c708a438a8caa369bdd92d333d35917a2837fd80b628db3b8834547eec7`.
Neither equals the fixed service-history endpoint. Changing only a profile
string would leave this complete-byte history gap unresolved.

The new `tools/hia_native_final_workflow_history.py` composes with
`tools/hia_service_source_history.py`; it does not change that reader's
`IDENTITIES` or accepted domain. Its v1 fixture is independently pinned to
34062 bytes and SHA-256
`8a82bb9c1afab7dc39fc28600fdcfbc97948486370e4a766f5481f7352bf83e5`.

## Complete public endpoints

| Workflow | Historical service endpoint | Current endpoint's public change commit | Versions / relations |
| --- | --- | --- | --- |
| `hia-native-source-derivation.yml` | `d7e68b751e1c1357a43e03e6b84790b7dc0b3163` | `8e7f88913c46e24c9aca3bf459c1e1cf7ee63409` | 7 / 6 |
| `hia-release-input-custody.yml` | `02e8cf2790078231b75d751144dd97b9cdc9b08b` | `692797ba58bd02ed23c810ba32d4796ebebbf924` | 2 / 1 |

The native-source chain includes, in order, `d7e68b7`, `692797b`, `ee88ad0`,
`63ac939`, `d80a189`, `937970b`, and `8e7f889`. Every complete version was read
at its explicit public commit. All nine returned Git blob SHA-1 identities
were independently recomputed from the downloaded file bytes.
`provenance.json` records the full commit, tree, blob, byte count, SHA-256 and
source URL for every version. The final versions remain byte-identical in the
component's `66217b4` baseline.

The fixture contains exact byte splices with both complete endpoint hashes.
The reader reconstructs all intermediate versions, checks their Git blob
identities, and replays every relation forward before supplying the recovered
service endpoint to the original reader. It additionally replays the existing
current-source and generation-source workflow relations unchanged. Their
complete before/after endpoints must occur in the reconstructed history.

The endpoints were selected by their existing complete-byte pins, not by
assuming the earliest similarly named commit had those bytes. No remote read,
Git invocation, process launch, workflow execution or fixture regeneration is
needed to consume this relation.

## Interfaces

- `workflow_versions(name, raw)` returns all checked complete historical
  versions and their identities, oldest first.
- `service_workflow(name, raw)` returns the precise historical service endpoint
  for a private retained-test reader.
- `workflow_predecessor(name, raw)` composes the new history with the complete
  original service inverse and its original forward-replay checks.
- `observation()` records data-history results with all execution and
  qualification flags false.

The caller's physical bytes remain unchanged. These historical bytes are test
and comparison inputs; they are not a substitute for current descriptor or
Git source capture.

## Validation and remaining work

`python3 -B -m unittest tests.test_hia_native_final_workflow_history -v`
passed all **4 tests** in 0.189 seconds. Process and network launch APIs were
guarded during project import and every test. The checks covered both complete
service inverses, all nine intermediate Git blob identities, both existing
current/generation relations, and preservation of every source/qualification
boundary. An independent source check compared all nine public inputs with the
fixture and confirmed the original workflows, old readers, old fixtures,
native authority and SUPPORT bytes remain unchanged.

This component closes only the intermediate workflow-history gap. The old
service-capture retained scope still needs an explicit final-domain fixture
binding. Current 1878 source capture checks and the complete workflow selection
of the existing final capture, prepare, validator, product, frontend and export
entrypoints remain separate work. The original 60 phases, 479890 qualification
nodes, process ownership, budgets and complete old test obligations remain in
force. No native workload, original reproduction payload, full CI, deployment
or cold qualification was run here. Current HOLD is unchanged.
