# HIA selfhost scalar shared delivery

`hepta.hia.agent.selfhost-shared-scalar.v1` adds a deliberately bounded delivery
step after the operator-selected HIA compiler's ordinary object emission. The
compiler keeps its existing object-only profile. The new helper consumes that
object and uses an independently pinned GNU ld image to produce a shared ELF.
It does not run another code generator or reinterpret the compiler receipt as a
receipt for the linked artifact.

## Administrator selection

Select all five flags on the same one-request worker invocation:

```sh
python -B -E -s -m hepta.hia_agent_worker --installation-manifest \
  --selfhost-compiler-manifest /srv/hia/compiler/compiler-manifest.json \
  --selfhost-compiler-sha256 MANIFEST_SHA256 \
  --selfhost-delivery-profile hepta.hia.agent.selfhost-shared-scalar.v1 \
  --selfhost-linker /usr/bin/ld \
  --selfhost-linker-sha256 LINKER_EXECUTABLE_SHA256
```

The existing compiler digest hashes its full manifest file; the additional
linker digest hashes the resolved GNU ld executable bytes. The selected worker
backend identity includes both producer and delivery descriptions. The resolved
linker path is part of this delivery identity, so moving the linker requires
rediscovery and a new backend pin even when its bytes are unchanged. Configuration
does not come from an Agent tool argument or an environment-selected fallback.

Omitting the delivery triple keeps selfhost object-only behavior. An incomplete
triple, an unknown profile, or a triple without the compiler pair fails before
worker state creation. The hosted direct producer remains a separate selection.

## Admitted language and target

| Property | Shared delivery v1 |
| --- | --- |
| Host and target | Linux x86-64, little-endian LP64, existing selfhost host gate |
| Source | Explicit primitive `hepta.hia.program.v8`; no structured-source conversion |
| Functions and exports | Exactly one function, exactly its one scalar export |
| Public parameters | Zero through sixteen non-unit scalar parameters |
| Result | Exactly one non-unit scalar result |
| Value types | `i8/u8/i16/u16/i32/u32/i64/u64/isize/usize/bool` |
| Control flow | Acyclic `ret`, `jump`, `branch` blocks |
| Operations | Constants; wrapping add/subtract/multiply; bit and boolean operations; comparisons; select; wrapping integer casts |
| Effects and imports | Empty effects, no object undefined symbols, no final unresolved imports |
| Other delivery choices | No Agent machine plans, foreign buffer exports, calls, buffers/loans, unit values, checked arithmetic, traps or loops |

The broader compiler's original scalar object profile still admits its existing
internal language features. Those object capabilities do not enlarge this new
shared profile. A passing symbol inventory is a boundary observation, not a
semantic or memory-safety proof.

## Pinned linkage and process ownership

The exact link argument sequence is:

```text
-m elf_x86_64 -shared -z defs -z noexecstack -z relro -z now
--build-id=none --hash-style=both INPUT_OBJECT -o OUTPUT_SHARED
```

No library, search-path, plugin, script, C-driver or compiler-fallback argument
is accepted from the caller. The fixed environment is `PATH=/bin:/usr/bin`,
`LC_ALL=C`, `LANG=C` on the qualified Linux host. The object and output names are
inside a captured output directory. Publication uses the existing verified,
no-replace publication helper and checks the original remaining deadline.

The selected executable is read as a bounded stable regular file, checked
against the administrator's SHA256, copied into a kernel-sealed executable memfd
and read back by the existing selfhost seal helper. The process guardian executes
`/proc/OWNER_PID/fd/FD` while the owner retains that sealed descriptor. Its actual
argv, selected logical argv, owner, seal set, image length/hash, complete streams,
exit status and guardian source identity are recorded. The binary used for
`--version` and for linkage follows the same path. This binds execution to the
captured linker image rather than only observing a pathname before and after it.

The GNU ld dynamic loader and shared-library dependencies, the operating system,
the Python host and process owner remain trusted. This profile is not a
hermetic toolchain, an untrusted-code sandbox, or a selfhosted dynamic linker.
The separate HIA-native static linker is not substituted into shared delivery.

## Receipt layers

| Layer | Schema and binding |
| --- | --- |
| Original compiler observation | `hepta.hia.program.selfhost-native.v1`; exact Core/input, selected native compiler, sealed compilation capture and object SHA256 |
| Retained object metadata | `hepta.hia.agent.build-object.v2`; same actual object bytes, Core, producer and installation |
| Link observation | `hepta.hia.selfhost-shared-link.v1`; original object hash/size, selected sealed GNU ld identity/argv/capture, final hash/size, ELF inventory and original deadline completion |
| Shared native build | `hepta.hia.agent.selfhost-linked-build.v1`; both original compiler and link receipts, object artifact and final artifact identities |
| Agent shared build | `hepta.hia.agent.build.v3`; candidate/context/target/backend, original object, shared artifact and both producer layers |

The original compiler receipt always describes the object, even when the outer
build describes a shared ELF. Selfhost object emission retains its earlier v2
outer build and v1 selfhost-build schemas. It omits `delivery_profile`. The shared
wire result requires `codegen_backend: "hia-selfhost"`, `linker_used: true` and the
exact delivery profile. Other combinations cannot claim this delivery profile.

Receipt checks use typed JSON equality for the producer and new link contracts. Numbers cannot
substitute for booleans or completed status fields. The exact object and shared
image remain available through their artifact references. Encoding replay
reexecutes the same selected native compiler and pinned linkage and compares
the complete bytes of both artifacts, without invoking the Python emitter or
Python ELF writer. It establishes repeatability under the recorded assumptions.

## Qualification and remaining gates

`tests.test_hia_agent_selfhost_shared` exercises real native compilation and
linkage, actual one-request worker selection, discovery, request replay after
service restart, complete object/final encoding replay and unchanged object-only
delivery. An independent C `dlopen` caller observes all 256 u8 inputs of `x + 7`
with wrapping semantics and both outcomes of a boolean branch. The caller is an
explicit test harness; these calls are not reported as Agent-service execution.
The tests forbid Python emission/ELF writing on the positive shared path.

The fixture requires exactly one of
`HEPTA_HIA_SOURCE_BUILD_COLD_REPORT` (a separately validated matching-source cold
report) or `HEPTA_HIA_SELFHOST_BUILD_DEVELOPMENT_COMPILER` (explicit development
compiler bytes). A development success never becomes a matching-source cold
qualification. Native CI supplies its newly produced cold report. Regenerating
the support contract records source identities and does not claim execution.

## Independent supplied-byte refinement

The separately identified service proof profile
`hia.agent.selfhost-scalar.no-import-elf.x86_64.v1` consumes the exact retained
Core, object and final shared image. Its method is
`independent_selfhost_scalar_machine_validation`; it does not call either the
selected compiler or GNU ld. Discovery and the native verification example
identify this profile separately from same-producer `encoding_check`.

The proof profile is narrower than shared delivery: one effect-free primitive
v8 acyclic function, zero through six unsigned/bool SysV integer argument words,
unsigned/bool results and intermediate values, at most 16 blocks and 64 Core
operations, and the independent decoder's explicit instruction forms. Signed
values, extra ABI words, calls, loops, effects and unsupported instructions do
not gain a proof merely because shared emission accepts them. Bits above the
declared scalar argument width remain arbitrary in the machine model.

The independent ELF binder checks the complete retained object/final text,
the exported wrapper and anonymous body boundaries, symbol/hash lookup,
load mappings and the closed no-import/no-relocation dynamic metadata. Five
ordered SMT obligations require a satisfiable caller contract followed by
unsatisfiable modeled memory-bound, SysV-preservation, terminal-path and
Core-return violation queries. All exact queries, checker/solver identities,
assumptions and open obligations remain attached to the original subject.

Receipt consumption checks those identities again and rebinds the actual
retained bytes with the selected independent binder. Missing or changed
queries, profiles, scopes, solver identities or deadlines cannot satisfy the
claim. A fixed entry deadline covers preparation, decoding, model and solver
work, evidence construction and the final completion check. A preparation
timeout remains an `unknown` scoped result with its diagnostic and no completed
raw proof. These deadline checks do not provide an operating-system hard
real-time guarantee.

`hia_evaluate`, `hia_adopt` and `hia_rollback` still reject with
`E_HIA_SELFHOST_LIFECYCLE` before executing candidates or changing slots,
including when a valid independent scalar proof is supplied. These gates require
their own execution/cost accounting, lifecycle authorization and generation/lease
qualification. The new mathematical validation does not authorize native loading.
The current adapter does not claim full Core self-hosting, universal refinement,
absolute safety, cross-platform delivery or a performance advantage over another
language.
