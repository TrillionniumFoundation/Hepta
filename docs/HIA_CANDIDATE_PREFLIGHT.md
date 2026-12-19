# HIA candidate preflight profiles

`tools/hia_candidate_preflight.py` prepares a private, source-bound runtime configuration and checks discovery captures or an actual isolated stdio discovery probe. It does not install a worker, change a live configuration, restart a service, add a gateway permission, emit code or adopt a candidate.

## Legacy and selected candidates

A configuration without optional worker selectors retains `hepta.hia.unified-candidate.v1` and the exact three-field installation identity: `worker_sha256`, `backend_sha256` and `catalog_sha256`. Its pin validator still refuses arbitrary metadata or additional fields.

An explicitly selected worker uses `hepta.hia.unified-candidate.v2`. Its `worker_selection` record has exactly `schema: "hepta.hia.worker-selection.v1"` and an `options` object containing the selected fields below. The record, complete worker profile, complete configuration and source pair are separately bound by the candidate's retained identities.

| Selection | Required fields and combinations |
| --- | --- |
| Native helper bundle | `native_helpers_manifest` and `native_helpers_sha256` together |
| Selfhost object compiler | `selfhost_compiler_manifest` and `selfhost_compiler_sha256` together |
| Scalar shared delivery | Compiler pair plus `selfhost_delivery_profile: "selfhost-scalar-shared-v1"` |
| Scalar shared execution | Shared delivery plus `selfhost_execution_profile: "selfhost-scalar-shared-execution-v1"` |
| Native scalar leaf delivery | Compiler pair plus `selfhost_delivery_profile: "selfhost-scalar-leaf-v1"` |
| Native scalar leaf execution | Leaf delivery plus `selfhost_execution_profile: "selfhost-scalar-leaf-execution-v1"` |

Null values, partial pairs, unknown fields, unknown versions and crossed delivery/execution profiles are refused. The selected manifest paths must fit the existing host's read policy, avoid protected roots and remain outside mutable worker state. Host execution/write requirements, state/source separation, source-root checks and resource limits remain mandatory.

For the object/shared producer, the compiler manifest must identify `hepta.hia.program-selfhost-compiler.v1`, its matching x86-64 profile and ELF output. The leaf selector requires `hepta.hia.native-scalar-leaf-producer.v1`, its matching leaf profile and ELF relocatable output. Helper manifest versions v1, v2, v3 and the v4 artifact-custody capsule are recognized. The worker remains responsible for the full selected manifest, executable, source, cold-report and composition checks; the preflight does not substitute a partial manifest check for those requirements.

## Measured identities and command selection

Preparation first checks the configured authority and paths. The measured checkout and Python executable must equal the configured working directory and executable. Only the worker's fixed manifest entry point is invoked, with the selected fields translated to its existing fixed argv options. No state root or request-execution argument is added to that command.

The actual worker installation manifest is still a flat identity object; it does not acquire producer/version metadata from this preflight. Selection of a compiler/delivery/execution profile is bound through the actual backend identity and the explicit candidate/configuration record. Only an explicitly selected native helper bundle permits the fourth manifest field, `native_helpers_sha256`, and its value must equal the selected bundle pin. The absence, mismatch or unexpected presence of that field is refused.

Preparation replaces only the three measured source pins in the private configuration copy. It does not guess or silently replace a helper or compiler manifest pin. Loading a v2 candidate rechecks the selected manifest invocation and pins, so a prepared record cannot silently reuse a changed selected installation. Captured and probed manifests follow the same three- or four-pin rule. A v2 capture/probe report uses `hepta.hia.candidate-preflight.v2`; v1 reports retain their existing schema. Consumers that only accept v1 must continue to refuse the new schema until separately updated and reviewed.

The v4 capsule uses this same native-helper pair and fixed manifest command. The actual worker must accept its complete artifact/source custody before returning all four installation pins. A schema-only capsule, a failed worker command, a changed capsule or a missing/mismatched helper pin cannot qualify a candidate. This version recognition adds no producer selector, request-execution argument or service activation.

## Complete source pipeline candidate v3

The existing Runtime/Worker profile `hepta.hia.agent.complete-pipeline-source-object.v1` uses `hepta.hia.unified-candidate.v3`, a `worker_selection` record with `schema: "hepta.hia.worker-selection.v2"`, and a `hepta.hia.candidate-preflight.v3` report. The earlier v1 and v2 candidate contracts retain their existing behavior. A v2 record cannot carry the complete pipeline selection, and v3 cannot carry the earlier helper/selfhost selections. Consumers that only support v1/v2 must reject v3 until explicitly updated.

All six administrator fields are required together:

| Field | Existing producer requirement |
| --- | --- |
| `complete_pipeline_source_profile` | Exactly `hepta.hia.agent.complete-pipeline-source-object.v1` |
| `complete_pipeline_source_root` | The actual configured and measured worker source directory |
| `complete_pipeline_source_manifest` | Original complete pipeline build manifest |
| `complete_pipeline_source_manifest_sha256` | Exact lowercase SHA-256 of that manifest |
| `complete_pipeline_source_cold_report` | Distinct original matching-source cold report |
| `complete_pipeline_source_cold_report_sha256` | Independent exact lowercase SHA-256 of that report |

This selection excludes all other helper, producer and execution selectors. Path policy covers the source root, its fixed `tools/run_hia_complete_pipeline_source_worker.py` launcher, both original records, and the fixed `hia-workspace-compile` sibling of the build manifest. Each must be permitted by the existing host read policy, outside protected paths and mutable worker state. The manifest does not supply an arbitrary executable or launcher path.

The manifest observation uses the same isolated source entry as Runtime: the configured Python executable, `-I -B`, the fixed launcher and the six explicit flags, followed by `--installation-manifest`. It retains the existing 60-second manifest timeout and adds no state root or request argument. The build/cold records are independently pinned and rechecked around the subprocess. Their version/status checks only route the selection; the real Worker still checks the exact current source closure, full original cold checks, component identities, executable bytes and live producer ownership before returning its three installation pins.

Preparation additionally compares the fixed launcher bytes with the selected Git blob and retains `pipeline_launcher_sha256`. Loading v3 rechecks those bytes and the selected commit before invoking the Worker again. This separate pin leaves the existing Worker inventory/hash algorithm unchanged. The complete source route also refuses ignored bytecode caches, native shadow modules and symbolic links in its `hepta/` and `tools/` source trees. The earlier routes retain their original source checks.

The profile retains its existing compile-only Core-to-object scope. This preflight does not enable evaluation, adoption, rollback, a new target, a new public MCP input field, or a different process owner. An incomplete discovery operation retains its original owner and `observe_original` recovery. The separate actual complete-pipeline MCP and object-consumer gates remain necessary for native delivery and use evidence; a v3 preflight pass is not that qualification.

## Independent worker inventory

The preflight hashes production Python modules, the pinned contract's literal `DISCOVERY_FILES`, and its explicitly recognized native/build-resource collections. It does not import or execute inventory expressions. Resource paths, total counts and duplicates are checked; every measured source/resource is also compared with the selected Git commit's original blob bytes. Packaged `hepta/_data` assets are not counted as Python modules.

The recognized collections include the explicit `OBJECT_VALIDATION_FILES` literal introduced by the ARM64 object profiles. Its validator script is measured as source data and compared with its Git blob; inventory collection does not execute it. A source control compares the recognized collection names with the actual installation-manifest resource loop.

ARM64 `hosted_scalar_object_*` selections remain unsupported by this preflight version. They are refused as unknown profile fields; adding their source resources to the worker inventory does not authorize an ARM producer, supplied-object proof or target execution.

Older source fixtures containing only `DISCOVERY_FILES` retain that inventory. A future unrecognized resource collection cannot be silently qualified: if it contributes to the actual worker manifest, the independently measured worker hash no longer matches.

## Evidence limits

### Complete discovery-resource observation

`probe --read-discovery-resources` additionally reads every reference in the
exact live manifest's `profile_manifests` and `resources` maps. The ordinary
probe keeps its existing manifest-only behavior when this option is absent.
The additional observation uses the same configured stdio MCP client and
`hia_read`; it does not select another Worker or install a producer.

Each page must retain the complete issued artifact reference and UTF-8 encoding.
The probe follows the returned cursor, refuses repeated cursors and empty
nonterminal pages, and checks SHA-256 over the complete concatenated bytes.
Profile digests must match the manifest's profile table; any declared catalog
or implementation identity in their contents must match that same installation.
Exact reference aliases share one read while retaining all declared names.
Conflicting IDs or URIs, absent or empty resource/profile maps and mismatched
profile names fail before observation.

The operation is bounded to 64 declared references, 512 total pages, 65,536 bytes
per page and eight MiB of complete resource bytes. These are probe bounds, not a
change to the server's artifact or producer limits. An accepted or unknown read
returns its exact original arguments, cursor, response and durable owner through
the existing `observe_original` recovery record. The probe never creates a
replacement request or converts an incomplete observation into a pass.

The new `discovery-resources.json` output uses
`hepta.hia.discovery-resource-observation.v1`. It retains each original page,
all resource references, total byte/page counts and the exact manifest artifact
identity. The existing preflight report binds this file through its capture
digest. Its scope is the resources and profiles issued by that manifest; it
does not recursively follow links inside documents or qualify compiler
execution, installation activation, device behavior or an old state migration.

Unit tests exercise selection pairing, schema versions, paths, fixed argv and pin rejection. Cross-repository integration uses the selected Runtime's real contract/snapshot helpers, with committed inert worker and MCP protocol fixtures. Those fixtures do not qualify native producer execution, an installed endpoint, a hardware platform or deployment.

A real default-worker manifest comparison additionally checks the production source/resource inventory. Native helper and selfhost installation still require their own actual selected manifest, complete runtime/worker qualification and installed entrypoint evidence. Empty isolated stores do not prove compatibility with old production contexts, leases, operations or rollback state.

The admitted selections are the existing x86-64 object/shared/leaf routes and the separately versioned complete source pipeline object route above. A broader ARM producer or another target-selection field needs its own explicit version, source pair and acceptance evidence; unknown selector fields remain refused.
