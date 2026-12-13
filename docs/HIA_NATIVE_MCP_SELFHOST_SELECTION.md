# Native MCP selfhost producer selection

The HIA MCP configuration owner, durable request preparer and terminal report
owner now carry the four optional administrator selections used by the current
Runtime provider. The executable changes are the checked-in HIA programs
`mcp_service_config.hepta`, `mcp_job_bridge_provider.hepta` and
`mcp_terminal_admission.hepta`; their Python files are source authors.

The reference semantic source is Runtime `src/mcp/hia_provider.rs`, Git blob
`1e81b72164e4378c0dd0617e78f5ad3e21577eb4`, independently re-read from Runtime
main during implementation. Its field admission, argument order, durable
identity and result bindings define this compatibility change.

## Selection and effect

| Field | Admission and behavior |
| --- | --- |
| `selfhost_compiler_manifest` | Requires the digest field. The absolute installation path must be permitted by the host read policy, outside protected paths and outside mutable Worker state. The exact path enters Worker argv and the prepared terminal expectation. |
| `selfhost_compiler_sha256` | Requires the manifest field and exactly 64 lowercase hexadecimal characters. The exact digest enters argv, profile identity, process identity and the terminal expectation. The selected Worker authenticates the manifest bytes against this pin. |
| `selfhost_delivery_profile` | Requires the compiler pair. Only `selfhost-scalar-shared-v1` and `selfhost-scalar-leaf-v1` are admitted. Absence preserves canonical object production. |
| `selfhost_execution_profile` | Requires the compiler pair and its corresponding delivery. Shared requires `selfhost-scalar-shared-execution-v1`; leaf requires `selfhost-scalar-leaf-execution-v1`. Delivery alone grants no evaluation or adoption capability. |

Optional JSON `null` has the same meaning as absence, matching the Runtime
typed profile. Normalization omits absent selections. Original field and slot
ordinals, the complete ordinary profile wire, the ordinary process arguments
and its identity are preserved when none of these options is selected.
Unknown profile keys remain errors. Duplicate selections, including escaped
JSON key spellings, remain errors. No wildcard profile, additional executable
authority or alternate unknown-field policy is introduced.

The exact normalized profile is hashed by the existing native Worker prepare
image. The actual process argument vector also includes each selected option,
before `--request-json-stdin`. Both the Worker request and complete durable
process identity therefore change if an operator changes the selection. A
mutation's existing request key remains stable, so the existing registry sees
a changed request identity under the original key instead of silently creating
an independent mutation. Exact retries retain the same complete preparation.

The terminal owner binds completed results as follows:

- Emit must identify `hia-direct` for an unselected producer and `hia-selfhost`
  for a selected compiler. Object selection requires canonical object output
  without a linker; shared selection requires canonical shared output; leaf
  selection requires explicit scalar leaf shared output. The selected delivery
  field must be exact. With no selected delivery the field must be absent,
  including refusal of an injected `null` field.
- A native-artifact lowering proof under shared or leaf delivery must use the
  corresponding independent selfhost validation method. The other producer's
  proof method cannot substitute for it. Existing subject, claim, checker,
  installation and native-helper digest bindings remain in force.
- Evaluate and adopt require the separately selected execution capability.
  Their result must carry that exact capability. A delivery-only profile
  cannot complete either operation. Existing slot predecessor and generation
  transition checks are unchanged.
- A valid terminal domain rejection still passes through without inventing
  successful result fields.

## Executed controls

Run the complete component campaign with a new output directory outside the
checkout:

```sh
python -B tools/qualify_hia_mcp_selfhost_profile.py --output /tmp/mcp-selfhost-components
```

The campaign builds fresh B0/B1/B2/B3, checks the existing current compiler
source/image binding, compiles the changed HIA components and executes their
native images. The provider's JSON decoder, SHA continuations, Worker request
encoder and process identity encoder all run their actual native programs.
The observer stops preparation at the original durable registry boundary; it
does not fabricate a remote launch or a completed workload.

The 15 native component test methods cover admitted combinations, unchanged
absence, historical refusal of the new configuration, required pairs, malformed
hashes, path policy, profile mismatches, unknown and duplicate keys, exact argv,
profile/request/process identity, retries, and emit/proof/execution binding
controls. The retained c379 source fixtures are unchanged.

Three separately labelled reference business tests then use the native MCP
configuration, preparation and terminal owners around the real Python reference
Worker. They demonstrate distinct object/shared/execution discovery, actual
object emission by the pinned native HIA compiler, exact request replay, and
refusal of a syntactically valid but incorrect manifest digest before Worker
state creation. An independent C caller executes the emitted object's wrapping
`u8` addition for all 256 input values. The object producer receipt records
sealed native compilation and no Python emitter or external linker.

These business tests are **reference configuration compatibility** evidence.
They do not establish native Worker lifecycle compatibility.

Source interpreter controls are available separately:

```sh
python -B -m unittest tests.test_hia_mcp_selfhost_profile
python -B -m unittest tests.test_hia_mcp_bridge_environment tests.test_hia_mcp_service_environment tests.test_hia_mcp_terminal_native.McpTerminalSourceTests
```

## Remaining native Worker integration

The installed native Worker entry still admits its existing immutable
`HIAWEC01` configuration and protocol 03 capsule. The four additional CLI
arguments are not yet represented in that entry/capsule or routed to its
native emit, verification and execution owners. Accepting those arguments
while retaining the original producer would violate the contract above.

The native scalar leaf input/producer/shared pipeline and `hia-scalar-leaf-build`
already exist in the current source. Their standalone bundle does not grant
Agent lifecycle authority. Connecting that real product requires preserving
compiler manifest custody, producer-sensitive backend identity, selected
discovery/profile data, emitted receipt provenance, independent proof method
and execution capability through the existing native Worker lifecycle.

The native Worker's leaf tool schema is also separate from this owner-only
change. Its current public catalog exposes shared selfhost delivery; adding
leaf result types must be coordinated with the actual native lifecycle and
catalog identity, not inferred from configuration acceptance.

Accordingly the campaign records `whole_native_worker_qualified`,
`whole_native_delivery_qualified`, `whole_service_qualified` and
`whole_cold_qualified` as false. It does not update the public source contract,
Worker manifest or release qualification. Integration must regenerate those
from the final source tree and pass the original complete gates.
