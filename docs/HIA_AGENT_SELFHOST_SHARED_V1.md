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
