# Explicit ARM64 supplied-object proof through the Agent worker

This optional profile connects the independent supplied-object model to the
existing eleven Agent tools. It does not execute, link, load or adopt ARM code.
The hosted scalar producer alone still provides Core admission only. Selecting
the new proof profile changes the selected backend and validation identities;
an old build or proof from another installation is not transferable.

## Administrator selection

Use the same two options for the installation-manifest query and each worker
request:

```
--hosted-scalar-object-profile hepta.hia.program.macos-arm64-scalar-object-hosted.v1
--hosted-scalar-object-proof-profile hepta.hia.arm64-scalar-supplied-object-semantics.v1
```

The other admitted producer is
`hepta.hia.program.android-arm64-scalar-object-hosted.v1`. The exact pairs are
macOS `arm64-apple-macos13` / `MACHO64` and Android
`aarch64-linux-android` / `ELF64`. The proof option without an admitted hosted
producer is refused. Native-helper and selfhost selections remain exclusive;
inherited helper selections are rejected without clearing the environment.
These are administrator options, never caller-supplied tool arguments.

The result marker is `hosted_scalar_object_proof_profile`. An opted-in `hia_emit`
result contains it alongside the existing producer, target and format fields.
An opted-in `hia_verify` result and receipt contain it with `target_triple` and
`object_format`. All three new verification fields are absent with the default
selection. Discovery exposes the exact selected validation profile, this guide
and a bindable `supplied_arm64_object` request example.

## Call sequence and exact subject

Read the catalog and profile resources through `hia_describe`. Freeze a context
using the discovered profiles; a 60-second context budget is recommended for
the complete import, emission, retained evidence and verification sequence.
The object-producing objective still requires `core_admission`; object
refinement is a separate post-emission check, never an adoption prerequisite
that could enable a slot or execution path.

Import a finite primitive-v8 Core candidate, obtain Core admission, and emit a
canonical object. The retained build must belong to that exact candidate,
context, installation and target. Then request:

```json
{
  "base_program": null,
  "subject": {
    "kind": "native_artifact",
    "backend_profile": "replace with discovered profile reference",
    "native_artifact": "replace with the exact emitted artifact reference",
    "build_receipt": "replace with its exact build receipt reference"
  },
  "claims": ["lowering_refinement"]
}
```

This fragment describes the relevant fields; the discovered example contains
the complete typed request and its required context, candidate, validation
profile, catalog digest and request key. References are objects, not the
illustrative strings above. Core subjects accept only `core_admission`.
Encoding checks, behavior equivalence, machine plans, shared output,
evaluation, adoption and rollback remain unavailable for this ARM selection.

## Independent model and trusted assumptions

The method is `arm64-scalar-supplied-object-smt-v1`; its checker name is
`hepta.hia_arm64_object_validation._validate`. Its service profile is
`hia.agent.arm64.scalar-supplied-object.v1`. It consumes the actual retained
Core bytes and object bytes, not a regenerated expected encoding. The separate
object parser, A64 decoder and symbolic model described in
`HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md` determine the accepted finite layout
and instruction subset. Passing build/header checks alone grants no proof.

Every successful proof retains these five ordered original obligations:

1. A satisfiable caller precondition, with a complete entry `x0`–`x30` and SP witness.
2. Private-frame accesses remain in bounds and read initialized cells.
3. Modeled integer saved state and SP are preserved.
4. The complete straight-line body returns through the restored LR.
5. The entire returned `x0` equals the zero-extended Core result for every input.

The first query must be SAT; each remaining violation query must be UNSAT.
SAT in a violation query may establish a scoped refutation with its original
complete input witness. An unsupported instruction/layout, unknown solver
result, incomplete capture, changed identity or late result cannot establish
refinement. Z3 is pinned to distribution `4.15.4.0` / engine `4.15.4`, with the
actual Python bindings and library identities retained. The Python models,
parser, hashing, interpreter and solver remain in the trusted computing base.
No kernel-checked model soundness or hardware refinement theorem is supplied.

The conditional result covers supplied scalar objects, modeled integer state,
stack and return behavior. It does not prove a final executable, actual loaded
bytes or mappings, actual caller stack liveness, complete ABI/ISA, FP/SIMD,
concurrency, side channels, wall time, process exhaustion or universal safety.
`global_safety_proved` and `execution_authority_granted` remain false. The raw
standalone model's `mcp_arm_proof_enabled: false` is preserved without rewriting:
that model is not an Agent authority; this separately identified adapter owns
the scoped protocol result.

## Installed owner and one deadline

The public CLI is an explicit package resource at
`hepta/_data/tools/check_hia_arm64_scalar_object.py`. The installed manifest
hashes it. Its outer process and its `--worker` child import `hepta` from the
same bound installation root, and report the actual module locations. The
adapter verifies those locations as well as the source hashes before accepting
a result; the source checkout and current directory are not fallbacks.

The adapter invokes that actual public CLI once. Its original internal maximum
is 15 seconds, including input capture, queries, cleanup and publication.
Each owned process uses the existing bounded capture/lifecycle machinery and
three-second cleanup reserve. The adapter does not reset the context deadline;
it reserves time for outer cleanup and evidence retention. An insufficient
remaining budget returns unknown without launching. Source/owner identity,
original stdout receipt SHA, actual outer exit, inner process terminal and all
raw input/result/query identities must agree. A successful isolated
`attempt.json` is not approval without that complete original terminal.

Parent filesystem operations use cooperative deadline checks. Hard process
lifecycle supervision applies to the owned children; no claim is made that an
arbitrary blocked filesystem operation is forcibly interruptible. Unknown
cleanup does not become a fabricated reap receipt or an automatic retry.
Partial files are retained when ownership cleanup or durable capture is not
established. The Agent context is checked again before publishing the response.

## Raw evidence, compact result and replay

`verification-evidence` contains the scoped binding, a compact model projection,
source/checker/solver identities, the original owner terminal and a
`raw_artifacts` inventory. Each raw entry binds a name, byte length, SHA256 and
artifact reference of kind `arm64-object-proof-raw`. The complete outer streams,
owner/worker reports, exact input snapshots, original request, partial model
diagnostic and every emitted SMT2 file remain separately readable artifacts.
The compact projection removes inline SMT2 text only; it retains query hashes,
outcomes and witnesses. This avoids forcing large original reports through the
8 MiB JSON input limit or the Runtime worker's compact report limit.

`queries` lists the original ordered query artifacts. Their names, bytes and
SHA256 must match both the retained raw files and each original obligation's
`smt2_sha256`. The service never uses the x86 checker's differently named query
fields for this profile. Replayed completed requests read and recheck the
original source, object, build, target, raw terminal and query artifacts. They
do not invoke a new CLI or solver. Identity, solver-file and raw-artifact
reconsumption share the original context's remaining deadline; a completed
proof replay after that deadline is refused without starting a new owner.
Changed/corrupt retained evidence is refused;
unknown requests keep their original identity and cannot be upgraded by replay.

This interface adds a finite independent supplied-byte check. It does not make
the hosted Python worker selfhosted or qualify target-device execution.
