# Compiler-owned R/W/W Agent discovery contract v1

The compiler-owned product profile has **no selectable Agent route**. This guide
and the accompanying discovery artifact describe that boundary. Reading them does
not install a producer, compile a candidate, execute a compiler, grant memory
ownership or qualify a delivery.

## Discover and read the contract

Call `hia_describe` with `section: "manifest"` or `section: "backend"`. The manifest
resource map contains `compiler_owned_rww_contract` and
`compiler_owned_rww_guide`. Read either issued artifact through the existing
`hia_read` paging contract and check its complete SHA256. The contract schema is
`hepta.hia.agent.compiler-owned-discovery.v1`; its status is
`UNAVAILABLE_DISCOVERY_ONLY`.

The capability identifier `hepta.hia.agent.compiler-owned-rww-source.v1` names
this unavailable Agent integration. The product identifier
`hia.compiler-owned-rww.v1-linux-x86_64` names the separate product policy.
Neither is an issued Agent backend reference. Passing either text to
`hia_describe.backend_profile` is refused with `E_HIA_PROFILE` before a builder
or owner can be called. Select only a backend reference actually returned by
`hia_describe`; the existing selection is unchanged.

The eleven tool names, input/output schemas and existing producer selections
remain unchanged. The new module and guide participate in the actual installation
identity, so clients must rediscover the exact issued references; historical
identity hashes are not retained as aliases. This contract adds no operator flag,
caller field, native
entrypoint or activation switch. It does not enable `hia_emit`, `hia_evaluate`,
`hia_adopt` or `hia_rollback` for the compiler-owned profile. Existing profiles
retain their own behavior and restrictions.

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

## Required future compile-only bridge

The source product entry is
`hepta.hia_compiler_owned_modules.build_compiler_workspace`. It depends on the
complete source export, including `tools.build_hia_json_preflight.current_sources`
and the original compiler-workspace constructor. Its source/cold checks must
remain intact. The current installed v1 Agent route deliberately runs without
`tools` or `tests`; changing its profile string cannot satisfy the source product
contract.

A future, separately reviewed **source-export-bound** Agent producer must:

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

That bridge is **not implemented by this discovery change**. Installed delivery
would additionally need a separately reviewed source/cold/asset custody contract;
no installed qualification is inferred here.

## Qualification and activation

Discovery and its Source controls prove only the tested discovery and refusal
behavior. They do not run a builder, target, owner, native image or model and do
not prove that the full compiler fits its unchanged time bounds. Historical
component results and a declared profile cannot qualify this Agent route.

The execution state is disabled. No environment observation, receipt, resource
read or caller-supplied boolean can activate it. A future implementation and
paired qualification require an explicit source change and review; this guide
does not authorize that work or transfer earlier profile results.
