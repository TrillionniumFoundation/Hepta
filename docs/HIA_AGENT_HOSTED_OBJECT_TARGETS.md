# Administrator-selected ARM object emission through HIA Agent tools

The default service remains the hosted Linux x86-64 producer. An administrator
can select exactly one separate object-only target for an entire worker/service:

| Worker selector | Target triple | Object | Producer profile |
| --- | --- | --- | --- |
| `macos-arm64-scalar-xor-object-hosted-v2` | `arm64-apple-macos13` | Mach-O 64-bit relocatable | `hepta.hia.program.macos-arm64-scalar-xor-object-hosted.v2` |
| `android-arm64-scalar-xor-object-hosted-v2` | `aarch64-linux-android` | ELF64 relocatable | `hepta.hia.program.android-arm64-scalar-xor-object-hosted.v2` |

The option is `--hosted-object-target` on `hepta.hia_agent_worker`.
Programmatic service owners use `hosted_object_target_scope` from
`hepta.hia_agent_object_target` for the service's entire lifetime. It is not an
Agent input field, an executable path, or permission to operate a remote target.
A service rejects changes to this selection during its lifetime. Selecting any
selfhost producer or native-helper manifest together with this route is refused,
including explicit conflicting worker arguments with empty values. Omitting the
option keeps the existing default selection and backend identity algorithm.

## Discovery and object delivery

The eleven-tool catalog and its schemas are unchanged. `hia_describe` publishes
one selected compiler, target, backend and lowering profile. The context freezes
these profiles and the actual installed source identities. Its build-host
observation is separate from the target hardware observation, whose status is
`not_observed`.

The target uses the existing unsigned-scalar XOR v2 producer, without modifying
its admission, encoder or object writers. Its scope remains one function, one
straight-line block, at most six unsigned scalar parameters, one result, at most
64 operations, and const/wrapping add/subtract/multiply/XOR. Existing type, effect,
resource, call and symbol refusals remain in the producer. See
[the portable XOR v2 profile](HIA_PORTABLE_SCALAR_XOR_V2.md).

After retaining a workload/objective/cost policy and freezing the discovered
context, an Agent imports an exact Core candidate and requests canonical
`hia_emit` with `output_kind: object`. The service returns issued artifact and
build-receipt references through the existing schema. `hia_read` returns the
actual object bytes. No assembler, linker or target loader is invoked.

The retained build binds the selected target/profile, actual installed backend
digest, complete object bytes, original producer receipt, canonical Core,
context and issued references. The backend digest includes the actual routing
and ARM producer source closure, not just the target name. Consumption rechecks
the object container/ISA, original producer fields and source snapshot, exact
types, and complete retained byte identity. Object-only work does not use a
shared-image build label.

## Proof and lifecycle boundaries

`encoding_check` reruns the same selected hosted producer and compares the
complete object bytes. A proved rederivation is not an independent machine
semantics proof. A native-artifact `lowering_refinement` request binds its exact
Core/object/build/context and returns only `unsupported`, using the existing
`canonical_lowering_unsupported` checker method. Its solver and validation are
null and queries are empty. It does not call the x86 independent checker or
represent x86 proof assumptions as ARM facts. All results retain
`global_safety_proved: false` and `execution_authority_granted: false`.

Shared emission, Agent machine plans, lowering inspection, foreign-buffer
workloads, evaluation, adoption, rollback, slot acquisition and lease invocation
are unavailable in this route. These checks occur before the corresponding
builder, planner, loader, runner or slot effects. The broader language and
catalog do not expand this selected producer's scope.

Completed context-bound replies are read-only observations of their original
administrator selection. Replaying ARM to a different ARM target, ARM to the
default Linux service, or Linux to ARM is refused. The old completed response
and costs remain unchanged, including the native journal's CACHE/None-ACK
consumer. Same-target replay still rechecks actual source identity; legacy
Linux-to-Linux behavior is retained. This is not a change to terminal
transaction or acknowledgement ownership.

## Validation scope

`tests.test_hia_agent_object_targets` exercises real hosted object emission
through the public service, actual Python worker discovery, exact historical
object digests, selected-source identity, refusal and cached-replay controls.
The native-journal CACHE tests use a controlled protocol owner to exercise its
Python consumer without executing a journal image. They do not qualify a native
journal or a Runtime MCP transport.

The source/object controls do not link or execute the generated ARM programs.
The prior portable-profile hardware reports retain their original source
identities; equal object bytes do not relabel those reports as execution on a
new service commit. A Runtime adapter must independently bind its administrator
selection, worker argv, profile/request digests and returned target/backend
profiles before claiming an actual MCP object-delivery integration.
