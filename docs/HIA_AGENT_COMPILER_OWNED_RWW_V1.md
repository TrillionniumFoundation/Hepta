# Compiler-owned R/W/W Agent discovery contract v1

The compiler-owned Agent profile provides an **explicit source-export, compile-only
route**. It remains unselected by default. An administrator must supply the actual
source root and all four original code-owner manifest/hash pairs. Reading this
guide does not select the route, execute a compiler, grant memory ownership or
qualify a delivery.

## Discover and read the contract

Call `hia_describe` with `section: "manifest"` or `section: "backend"`. The manifest
resource map contains `compiler_owned_rww_contract` and
`compiler_owned_rww_guide`. Read either issued artifact through the existing
`hia_read` paging contract and check its complete SHA256. The contract schema is
`hepta.hia.agent.compiler-owned-discovery.v1`; its status is
`AVAILABLE_EXPLICIT_SOURCE_EXPORT_UNSELECTED` in the default service, or
`SELECTED_SOURCE_EXPORT_COMPILE_ONLY` in the explicitly selected service.

The capability identifier `hepta.hia.agent.compiler-owned-rww-source.v1` names
this distinct source-export Agent integration. The product identifier
`hia.compiler-owned-rww.v1-linux-x86_64` names the separate product policy.
Neither is an issued Agent backend reference. Passing either text to
`hia_describe.backend_profile` is refused with `E_HIA_PROFILE` before a builder
or owner can be called. Select only a backend reference actually returned by
`hia_describe`; the existing selection is unchanged.

The eleven tool names and caller input schemas remain unchanged. Only verify/emit
results add a separate `compiler_owned_source_profile` branch; every old result
branch and selection remains intact. Source, guide and catalog bytes participate
in the actual identity, so clients must rediscover issued references. Historical
hashes are not aliases.

The source worker accepts the explicit administrator fields
`--compiler-owned-source-profile`, `--compiler-owned-source-root` and four pairs
`--compiler-owned-source-{graph,object,linker,frontend}-manifest` /
`--compiler-owned-source-{graph,object,linker,frontend}-manifest-sha256`.
The root must equal the actual canonical complete source export. The explicit
source launcher is `tools/run_hia_compiler_owned_source_worker.py`; it preserves
isolated Python startup and the original worker envelope. This is not an
installed-package alias. Other producers, the ordinary helper scope and ambient
helper manifests cannot be mixed with this route. No caller request can provide
these administrator fields.

An explicitly selected service supports context, original-workspace import,
Core admission and canonical `hia_emit` delivery only. It continues refusing
`hia_evaluate`, `hia_adopt`, `hia_rollback`, slots and live resource inputs.

## Fixed product interface

The separate product wrapper constructs the exact original `f0` closure. It does
not accept an arbitrary workspace. The original compiler source has 466,227
bytes and SHA256
`afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76`.
Its closure has 125 functions, 1,470 blocks and 8,136 operations. `f0` returns
`u32`; the other 124 functions return `u64`. Internal bool parameters and
comparison values do not add a public bool result.

| Position | Product parameter | Logical role | Required storage authority |
|---|---|---|---|
| 0 | `readbuf` | `compiler_input` | Owned read-only input |
| 1 | `mutbuf` | `compiler_output` | Distinct owned exclusive mutable output |
| 2 | `mutbuf` | `compiler_workspace` | Distinct owned exclusive mutable workspace |

The effect mask is 14 (`read`, `write`, `trap`). The independent policy is
`owned-compiler-rww-3mib.v1`: each payload is at most 1 MiB, and the aggregate
payload bound is 3 MiB. These are payload limits, not a bound on process RSS,
canaries, code images, logical slots or result storage. The product's original
two-second target owner remains unchanged. The discovery artifact repeats the
actual pure product policy so callers can distinguish these facts from Agent
availability.

The nested resource-v2 build stays
`NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED`. Its separate 2 MiB memory-intent
policy neither establishes live storage nor grants the compiler-owned 3 MiB
policy. A descriptor, profile string, successful compilation or readable receipt
is not proof of actual ownership.

## Source-export compile-only bridge

The source product entry is
`hepta.hia_compiler_owned_modules.build_compiler_workspace`. It depends on the
complete source export, including `tools.build_hia_json_preflight.current_sources`
and the original compiler-workspace constructor. Its source/cold checks must
remain intact. The current installed v1 Agent route deliberately runs without
`tools` or `tests`; changing its profile string cannot satisfy the source product
contract.

The **source-export-bound** producer and Agent bridge:

- Bind the four actual code-owner roles `graph`, `resource-object-v2`,
  `resource-linker-v2` and `resource-module-frontend-v2`, with their exact original
  manifests, image bytes, source identity and same-source cold admission.
- Compare the admitted caller candidate with the fixed original `f0` workspace
  before and after production. Calling a fixed builder while ignoring a different
  caller candidate would not establish the requested result.
- Preserve every public builder source check and the complete original v2
  workspace/Core/packet/object/linkage evidence.
- Retain the complete `compiler-provenance.json` and
  `compiler-owned-policy.json` as separate original artifacts, with exact hashes
  and bindings to the original nested build receipt.
- Issue an explicitly unexecuted compile-only result and continue refusing live
  resources, evaluation, adoption, rollback and slot execution.

The real route calls `build_compiler_workspace`; it does not substitute a
different builder after accepting the candidate. Candidate retention stores all
five original admission byte values: workspace, compiler provenance, canonical
Core, graph receipt and source binding. Emission repeats complete admission in
the producer before byte production. It then retains exactly twelve original
files, including the separate provenance and policy, and checks their complete
raw joins.

Completed replay checks all original bytes and current source/owner identities
without reissuing graph, frontend, object or linker entries. A retained admission
is comparison evidence, never permission to invoke a native target. The nested
build's graph-entry count describes that original builder only; it is not a total
for candidate admission, verification and producer freshness checks.

Installed delivery still needs a separately reviewed source/cold/asset custody
contract. No installed qualification is inferred from this source route.

## Qualification and activation

Discovery and its Source controls prove only the tested discovery and refusal
behavior. They do not run a builder, target, owner, native image or model and do
not prove that the full compiler fits its unchanged time bounds. Historical
component results and a declared profile cannot qualify this Agent route.

Target execution remains disabled. No environment observation, receipt, resource
read or caller-supplied boolean can activate it. Pairing and any future execution
require their own exact source identities and reviewed qualification. The
implemented compile-only route does not transfer old profile results or
establish that the original compiler fits its unchanged target time bound.
