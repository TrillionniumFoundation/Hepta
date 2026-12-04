# Explicit native workload environment

The original entry admits at most 128 inherited entries. The launcher retains a stricter workload bound of 64 entries including its two owner fields. A user service can inherit a manager environment larger than the workload bound before a small HIA request is applied.

The optional `hia_environment_profile` value `explicit-request-v1` selects a declared workload environment. A configured HIA worker profile and the Runtime process request carry the same field. Omission keeps the original inheritance behavior and original durable binding bytes. A present field accepts only that exact string: null, booleans, unknown values and duplicate typed declarations are refused.

For the explicit profile, the launcher supplies exactly the requested environment plus `HEPTA_RUNTIME_JOB_ID` and `HEPTA_RUNTIME_WORKER_ENTRY_FD`. The actual inherited `INVOCATION_ID` is retained separately for owner identity and cannot be supplied by the request. Requested `INVOCATION_ID`, the two owner fields and `HEPTA_RUNTIME_ENGINE_SCRATCH` are refused. The existing 64-entry workload, 128-entry adapter, 8192-byte entry and 65536-byte launch-frame bounds remain unchanged.

Selection is bound to the complete HIA worker profile and the complete process request digest. The native bridge emits the same selected field in the original startup metadata, and submit preserves it in the original request JSON. A changed selection cannot match a prior request with the same operation key. Legacy requests retain their original digests; this change does not authorize replay of an uncertain older effect.

The explicit profile requires the complete configured native Linux operator transport. A missing native transport does not silently select a legacy helper or isolated jobctl route.

## Evidence and qualification scope

The launch candidate has eighteen actual generated-HIA VM controls, and the caller has six actual generated-HIA controls. The caller controls compare the complete old binding and startup bytes when the field is absent, compare the new canonical binding with an independent JSON encoding, check original field/slot ordinals, reject invalid and duplicate declarations, and exercise native-host selection. Checked-in caller HIA is compared with the normal author output.

The three original caller author fixtures under `tests/fixtures/hia_mcp_environment_c379/` are complete bytes from `c3796719e1a57028d33ae3de28a67a39c14466d1`. They serve only the original-byte compatibility controls.

These unit results do not establish a full native release, installed Worker, real MCP adoption/rollback, or cold recovery. Those gates must execute the exact combined source and resulting installation under the original budgets.
