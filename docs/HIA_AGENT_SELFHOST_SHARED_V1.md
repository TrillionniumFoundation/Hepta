# Explicit selfhost scalar shared delivery for Agent tools

An administrator can select `selfhost-scalar-shared-v1` for one installed
worker. This is a finite Linux x86-64 delivery profile: a pinned native HIA
compiler emits the actual object, GNU ld links that object without imports,
and the independent supplied-byte checker must complete five fresh obligations
before the final shared artifact is published. It does not load or execute the
generated program. Evaluation and adoption are unavailable in this profile.

## Administrator selection and identity

The worker accepts these three administrator options together:

```text
--selfhost-compiler-manifest /absolute/compiler-manifest.json
--selfhost-compiler-sha256 SHA256_OF_THE_ORIGINAL_MANIFEST_BYTES
--selfhost-delivery-profile selfhost-scalar-shared-v1
```

The manifest schema is `hepta.hia.program-selfhost-compiler.v1`. Its original
byte digest pins the manifest; the manifest separately binds the actual
compiler executable, source inputs and cold-report identity. Selection is
administrator configuration, never a tool argument. The non-default delivery
selection enters the producer description and therefore the backend identity,
discovery profiles and frozen context. The installation probe and every request
must use the same selection. A raw manifest pin is an identity, not a proof of
compiler correctness or a replay of its recorded cold qualification.

Omitting the delivery option retains the original canonical object producer.
Its description omits `delivery_profile`, and its `hia_emit` result omits
`selfhost_delivery_profile`. Selecting neither compiler option retains the
direct producer. A delivery option without paired compiler pins, an unknown
profile, a different active producer, or a component-selector conflict refuses
before compilation. The adapter never clears the active selection to obtain
access to a standalone API.

The one-request Python worker is not the MCP server. A runtime adapter must
register the exact generated catalog, bind administrator configuration into
its request/profile identity and forward the fixed options above. A Python
worker test alone does not qualify the Rust router, SSH transport or a deployed
runtime. Each exact source pair needs its own real joint qualification.

## Discover and author the admitted Core

Start with `hia_describe(section="manifest")`, then read `tool_catalog`,
`profile_manifests.backend`, `profile_manifests.validation`, `examples`,
`verification_examples` and `selfhost_shared_guide` through `hia_read`.

The selected profile accepts explicit primitive `hepta.hia.program.v8` Core
with one function, one `u8` parameter, one `u8` result, no effects, one
straight-line block and at most 64 operations. The operations are `const`,
wrapping add/subtract/multiply, and/or/xor/not. The public result is normalized
in the complete RAX register even when the caller's argument has nonzero high
bits. No borrowed entry, foreign export, imported call, machine plan, source
upgrade or implicit optimization is admitted.

Use the actual discovered example and its workload to create immutable
artifacts, freeze a context, import a candidate and request Core admission.
The Agent selects any code transformation explicitly. This finite producer
does not search for faster code.

## Emit and verify distinct evidence

Call `hia_emit` with `output_kind="shared"` and canonical lowering using the
actual issued profile/context/candidate/verification references. Success has
`codegen_backend="hia-selfhost"`,
`selfhost_delivery_profile="selfhost-scalar-shared-v1"` and `linker_used=true`.
It always has `native_execution_observed=false` and `adopted=false`.

The `hepta.hia.agent.build.v3` record keeps three separate observations:

1. `object_artifact` contains the actual native compiler stdout. The original
   `producer_receipt` binds this object, input bytes, manifest and executable.
2. `linked_receipt` binds that object's bytes, the final shared image, the
   closed zero-import ELF layout, actual linker commands and the original fresh
   validation. The body prefix and public wrapper suffix are both covered.
3. `linked_validation_queries` retains all five original SMT query artifacts.

The linked receipt is rechecked against the immutable stored object and final
image before a completed result is returned. A copied receipt does not grant
permission to execute. The original frozen context deadline covers emission;
the builder has an additional at-most-60-second total cap, original compiler
and linker caps, and fresh bounded proof before publication. Expired,
unsupported, refuted or incomplete results do not publish a completed artifact
result. These are admission deadlines and bounded external commands, not a
hard real-time theorem for arbitrary Python I/O.

Request `hia_verify` with claim `lowering_refinement` and native subject
`{kind, backend_profile, native_artifact, build_receipt}` using the exact issued
references. This runs a new independent validation of the retained object,
final image and Core, without invoking the compiler or reemitting code. The
method is `independent_selfhost_scalar_shared_validation`, service profile
`hia.agent.selfhost-pure-u8-scalar-shared.x86_64.v1`, and artifact profile
`hia.safe-core.pure-u8-selfhost-scalar.supplied-elf.x86_64.v1`.

The five obligations cover nonvacuous caller assumptions, modeled memory
bounds, SysV stack/saved state, modeled termination and all-input Core-to-final
results. A completed proof requires the exact checker/solver identities and
complete ordered original queries. An `unknown` or `refuted` result cannot
satisfy a proof requirement. A replay under the original request identity
observes the retained result; a new explicit verification request performs a
fresh proof. The store may deduplicate equal query bytes without changing that
distinction.

`encoding_check` remains a separate same-producer comparison: it reruns the
pinned compiler and linker and compares the entire object and final image.
It is not the independent semantic claim, even though new shared publication
itself also requires independent validation.

## Limits of the result

The Python Core/x86/ELF models, canonical admission, hashing and pinned Z3 are
trusted components. Real caller stack liveness, hardware ISA correspondence,
actual loader mapping, signals, concurrency, faults, exhaustion and side
channels are not proved. No whole-language soundness theorem, whole-worker
self-hosting, universal safety, loaded-byte observation, production activation
or cross-platform shared delivery follows from this profile.

`hia_evaluate` and `hia_adopt` explicitly refuse for this worker selection.
The earlier default direct profile and canonical object profile keep their
original gates and receipt shapes. The new source and any runtime adapter
must qualify separately; earlier object-only joint CI and standalone scalar
measurements do not establish this new source pair.


## Separate execution selection: selfhost-scalar-shared-execution-v1

A second, independent administrator option enables evaluation and future
lease calls for the same bounded pure-u8 delivery subset:

```text
--selfhost-execution-profile selfhost-scalar-shared-execution-v1
```

This option requires both compiler pins and
`--selfhost-delivery-profile selfhost-scalar-shared-v1`.
It is never a tool argument or an environment override. The producer
description adds `execution_profile`, so the backend identity, discovered
profiles, context and actual emitted artifacts bind the selection.
Omitting this option preserves the delivery-only refusal described above.
No additional instruction, type, foreign-buffer or platform scope is admitted.

Check the actual backend profile before using this route:
`execution_profile` must name the execution selection, and
`evaluate_supported` and `adopt_supported` must both be true. The completed
`hia_evaluate` and `hia_adopt` results carry the exact
`selfhost_execution_profile` value. The field is absent when this selection
is absent; `null` is not an alternate default.

### Immutable subjects and every actual load

Emission retains an immutable execution subject containing the complete
original native build inputs, Core identity, producer and installation,
object reference and bytes digest, final image digest and public signature.
Each native artifact's metadata points to its own subject through the full
issued `id`/`sha256`/`uri` reference and a checked artifact kind. Baseline,
candidate and retained lease are checked independently. Equal final bytes do
not let one artifact's metadata or build history stand in for another.

A load uses a new child under the existing process-group owner, parent-death
signal, wall/CPU/address-space limits and disabled core dumps. The following
operations consume that child's original native and context deadline:

1. Re-admit the exact retained primitive Core, actual object and final image.
2. Run all five fresh supplied-byte proof obligations in that same child.
   Retained build or verification receipts never skip this computation.
3. Seal the captured final bytes, load only the checked zero-import image,
   and bind the actual entry and complete RX segment to those exact bytes.
4. Observe complete 64-bit RAX values, including four explicit argument
   high-word patterns per workload case. The ordinary logical input and
   result remain `u8`. The parent independently rejects noncanonical probe
   words, high result bits, inconsistent probes or a mismatch indication.
5. Recheck the complete live RX bytes and mapping after the calls, then close
   the loader and descriptors. Confirm termination before retaining the
   bounded original proof queries and returning an observation.

The nondumpable child opens a read-only, close-on-exec descriptor for its own
memory before disabling dumpability. This descriptor is created by the fixed
child, never supplied through a request or inherited from the parent. The
binder takes its own duplicate and checks read-only access, close-on-exec
custody and the current process's procfs inode/device before reading.
Wrong, closed, writable or non-current memory descriptors fail closed; there
is no privileged or alternate read path. Disabling core dumps remains in force.

The five SMT queries and proof result are retained for each completed load.
The store can deduplicate equal query bytes; a query reference alone does not
show that a new proof occurred. Execution observations additionally bind the
subject, exact worker/checker source, distinct child PID, original deadline
and before/after loaded-image observations. The four finite ABI probes are
observations; the broader all-input statement remains the checker's modeled
claim under its declared assumptions.

### Evaluation, adoption and lease lifecycle

Use actual issued references throughout this sequence:

1. Import the baseline under a setup context. Freeze a comparison context
   with that baseline, a complete immutable workload, objective and cost
   policy. Import the candidate under the comparison context.
2. Verify baseline admission and the candidate's required claims, including
   exact baseline-to-candidate equivalence when requested. Emit both shared
   artifacts, then request independent refinement for the exact candidate
   Core/object/final subject.
3. Call `hia_evaluate` with both artifacts, the candidate's real build receipt
   and qualifying verification receipts. Both sides take the fresh load path.
   An incomplete proof, unknown termination, budget failure, ABI mismatch or
   observed behavior mismatch cannot become an accepted evaluation.
4. Call `hia_adopt` only when the frozen correctness/performance acceptance
   and exact expected generation/epoch are met. Adoption validates both
   immutable subjects and retained completed execution evidence. It executes
   no program. It does not grant a reusable proof permit for later loads.
5. An authorized consumer uses
   `HIAAgentService.acquire_slot -> invoke_lease -> release_slot` with the
   same operator selection, source installation and state root. Every
   `invoke_lease` repeats the fresh child proof and live-image binding.
   A held lease retains its generation across rollback; rollback affects
   future acquisitions and preserves the existing generation/epoch rules.

The runtime's mutation owner remains the existing tool plus request key.
Changing a profile cannot create another owner for an uncertain operation.
The original request and budget stay fenced after lost or unknown outcomes;
observing the original identity never silently starts another native call.
Default and selected native budget, slot and journal owners retain their
existing policies.

### Costs and acceptance scope

The call-latency sample reports only measured ctypes calls. Fresh proof,
process startup, loading, complete-byte observations, ABI probes, query
retention and cleanup remain in the observed wall-cost and native-budget
accounting. A future lease call uses its existing per-invocation native cap;
it does not reset the earlier search ledger or establish the total cost of
all future use.

Unknown model tokens, model time or discovery costs remain `null` and
incomplete. The frozen `expected_invocations` remains unchanged in the
cost ledger. The implementation does not establish a complete optimization
economy: `require_net_benefit=true` retains the original
`E_HIA_COST_INCOMPLETE` adoption refusal. A finite lifecycle exercise may
explicitly freeze `require_net_benefit=false` and its original performance
acceptance, including an explicitly chosen `allow_unchanged` policy. Such an
exercise establishes the observed control path under those conditions, not
NDU success, a performance improvement, production profitability or zero
search/model cost.

Actual loaded-byte observation narrows the former loader-observation gap.
It does not prove the Python checker, solver, operating system, loader,
hardware, later concurrency or side channels sound, and it does not create
a whole-language or absolute-safety theorem. The worker and an actual
runtime adapter still require qualification at their exact source and
configuration identities.
