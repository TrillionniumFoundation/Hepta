# Synchronize native catalog consumers with the common catalog

## Exact failure and scope

The scalar-liveness source candidate is
`d6a337d65604c2f88194e3c922ad4222091cebd5`, with tree
`9f542e9bb0723cc1a2b502449691ed6568a790aa`. Its original source-derivation
[run 46934120030 / job 143650934085](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46934120030/job/143650934085)
passed. A second independent source-derivation
[run 46934208820 / job 143651244460](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46934208820/job/143651244460)
also passed. These successes do not grant complete cold or installed-release
qualification.

The original ordinary source
[job 143651244917](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46934208839/job/143651244917)
failed its unchanged regeneration comparison. Five Agent schema assets still
embedded an older catalog digest. Their generator, catalog and source bytes
were unchanged from the common source parent `123097b282009b2b70717dd12dfdfaba7e2a16cc`.
The shared catalog is 233,999 bytes with SHA-256
`f1c10babb9443f4b2e8b5cd4a22929f99fd8d82468609bfa04bb99a465e20e6c`.

Inspection of the other generators which embed this complete digest found
three more stale consumers: the SQLite rollback policy and both MCP controller
bootstrap policies. The source workflow's 127-generator loop does not regenerate
these three assets. All eight assets in this change are outputs of their existing
authors; no schema rule, catalog field, admission check or compiler algorithm
changes here.

| Existing author command | Regenerated assets |
| --- | --- |
| `python -B -m tools.generate_hia_agent_schema` | `agent_schema`, `agent_payload_schema`, `agent_plan_schema`, `agent_response_schema`, `agent_verify_response_schema` |
| `python -B -m tools.generate_hia_sqlite_store` | `sqlite_rollback_policy`; the driver and transaction sources remain byte identical |
| `python -B -m tools.generate_hia_mcp_service bootstrap` | `mcp_service_bootstrap` |
| `python -B -m tools.generate_hia_mcp_http bootstrap` | `mcp_http_controller_bootstrap` |

The five Agent schemas and two bootstrap policies each update their eight digest
words. The SQLite policy's generated character comparisons also change register
numbering where ordinary constant reuse applies; its original author and rules
are unchanged.

## Actual component execution

The existing Agent source check first failed on the frozen parent. After normal
generation, all three `AgentSchemaSourceTests` passed. The original source job's
complete 127-generator sequence then executed successfully and left the selected
source bytes unchanged. All six `SqliteStoreSourceTests` passed, including exact
source round trips, the existing CFG limits, invalid resource events and error
boundaries.

Five native schema images were independently constructed through the original
four pinned assembly, projection, backend and packer roots. The existing eight
`AgentSchemaNativeTests` and `AgentResponseSchemaNativeTests` executed with all
five matching component manifests: **8 tests, 560 subtests, zero skips, all
passed**. This includes the existing service tests which make entry into the
hosted schema validator an assertion failure. The current catalog was actually
refused by the original schema image before testing the regenerated images.

The normal image loader was used. Its 26 image selections were observed: all
five image byte sequences read from executable memory matched their manifests,
and the observed mappings were readable, executable and not writable. This is
component evidence; it does not substitute for the complete installed image and
final ELF gates.

The original and regenerated SQLite rollback admission policies were also
compiled through the four original roots and executed. **All 73 cases passed**:
the original policy rejected the current catalog, the regenerated policy
published exactly the nine expected fields, all 64 single-position digest
changes were refused, and all seven required-field omissions were refused.
This test executes admission only; it does not claim that a SQLite transaction
or an installed rollback has been qualified.

## Complete source binding

The unchanged native contract producer was freshly constructed and invoked
twice, including capture after publication of its own contract. Both complete
outputs were identical and matched the independently serialized expected
authority. The only eight source leaves changed from the parent contract are
the generated consumers above.

- Native source authority: **1,881 paths**, unchanged.
- Actual source bytes after regeneration: **340,220,639**.
- Native support contract: **369,426 bytes**, SHA-256
  `e281bca34247af9e923bd29b5d4017281168aecb37412c7ea1688a9b7d7b5d4e`.
- Original preseed: **14 sources and all 53 native invocations passed**.
- Original preparation: **60 phases and 479,882 qualification nodes**, both
  recipe serializations identical, `changed_sources=[]`.
- All 13 original native worker author checks, both cold gate checks, release
  recipe and support-contract checks passed.
- Complete source manifest: **188,196 bytes**, SHA-256
  `e3abf9efb7ad1dd8f67127d242579ba4c607ce23b1e2c14642eb1e0adec7d414`.

The workflow retains its exact manifest assertion with this new digest. Its
original 180-second work and 3-second cleanup limits, seven construction stages,
two phase workers, one archive worker and 20-minute orchestration limit are
unchanged. Development preparation explicitly records the modified parent
checkout; clean-commit CI must execute independently.

## Preserved evidence and remaining release gate

`docs/evidence/native_catalog_bindings/20ed0eea1ba2.json` binds four ordered
concatenation parts of the complete evidence archive. The archive is **7,965,739
bytes**, SHA-256
`a80b94c1c71d47bb68dd2e24d4e1c125f6689ac25e8dfa874a909ba44620ca38`.
It contains **497 files / 58,194,621 bytes**, including original CI failures,
the red source test, all selected development generation observations, original
preseed and preparation, the fresh native producer inputs and outputs, native
component construction, loaded-image observations, rollback requests and
outputs, and the relevant exact sources. Every archived file, digest and mode
was read back against its captured source. `inventory.json` is the complete
member inventory. Join the four parts in numbered order before opening the
gzip tar archive; the receipt binds each part and the complete archive.

The previous exact formal, native and final-machine jobs correctly rejected the
inherited frontend manifest before native cold execution because it described
the previous backend source. That guard remains unchanged. This successor needs
its own original traced source-derivation job and matching thirteen delivered
inputs, followed by complete cold, installed execution, rollback and final
machine-byte qualification on that exact source/delivery pair. None of the
component reports claims those remaining gates passed.
