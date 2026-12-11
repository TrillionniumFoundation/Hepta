# Safe Core proof and actual loaded bytes

`hepta.hia_safe_core_loaded.bind_loaded_safe_core_artifact` connects the existing
supplied object/final ELF binding to a live Linux x86-64 mapping. It does not
compile, load, execute or accept a serialized proof as authority.

The check requires all of the following in the same observation:

- The existing closed ELF, relocation, executable segment and export contract.
- A fully sealed, still-open descriptor whose complete bytes equal the supplied
  final image. An owned duplicate is used and only that duplicate is closed.
- The resolved function address maps the same device/inode and exact checked ELF
  export offset. Another function in the same file does not qualify.
- The entire executable segment, including `.text` and PLT, has continuous
  private, nonwritable executable mappings of the expected file offsets.
- The actual process memory bytes equal those checked final executable bytes.
  A sealed file hash alone cannot detect private copy-on-write changes.
- Mapping identity and permissions still agree after reading the actual memory.

Missing `/proc/self/maps` or `/proc/self/mem`, an unsealed descriptor, stale
loader mapping, wrong entry, short read, changed executable bytes, unknown
permissions or a gap is a refusal. There is no weaker fallback.

## Explicit selfhost scalar entry

`bind_loaded_selfhost_scalar_artifact(object_bytes, final_bytes, export, fd,
entry)` is a separate public entry for the restricted selfhost scalar image.
It always invokes the independent no-import selfhost ELF binder. It accepts no
caller-selected binder, layout, proof receipt or execution authority. The
existing `bind_loaded_safe_core_artifact` default and explicit scalar-leaf
selection keep their original accepted layouts and report format.

Before loading, obtain a fresh `validate_selfhost_scalar_artifact` result for
the exact Core, object and final image. That semantic check enforces its
unsigned/bool, at-most-six-word, effect-free scalar profile. Retain the sealed
descriptor and the caller's own loader reference; before the first target
function invocation, call the selfhost loaded observer and compare its entire
`image_binding` with the fresh checker's `image_binding`. Observe again after
the finite calls when collecting before/after evidence. The loaded observer
does not perform the Core semantic check or make that comparison on behalf of
a lifecycle consumer.

The new report schema is
`hepta.hia.safe-core-selfhost-scalar-loaded-binding.v1`. Its explicit artifact
profile is `hia.safe-core.selfhost-scalar.no-import-elf.x86_64.v1`; it records
the exact export, entry file offset, complete sealed bytes, whole executable
segment and repeated kernel mapping observations. This image has no PLT,
imports or initialization hooks under its separate structural ELF contract.
The loader's own behavior remains outside the live-byte observation.

`semantic_validation_performed`, `native_function_invoked`,
`serialized_evidence_is_authority` and `execution_authority_granted` are false.
The observer neither opens selfhost `evaluate`/`adopt`/`rollback` nor changes
the MCP catalog. A serialized successful observation cannot authorize later
execution or establish that private memory has remained unchanged.

The additional regression module is
`tests.test_hia_safe_core_selfhost_loaded`, appended to the original formal
workflow test inventory. It links the already committed affine byte fixture,
performs a fresh five-obligation semantic check, and checks the exact loaded
image before and after finite inputs including nonzero high ABI bits. This
is independent checker/binder/loaded-byte qualification of that supplied
fixture, not a claim that the current selfhost compiler produced it. The new
negative controls observe isolated private changes in the body, wrapper and
text tail; altered bytes are never called. Other controls retain the descriptor
after refusal and cover the wrong entry, other inode, unsealed file, changed
extent or permissions, unavailable/short memory observations, incomplete RX
coverage and changed repeated mapping evidence.

## Current compiler integration gate

`tests.test_hia_agent_selfhost_loaded` adds one test to the native-application
workflow, after its original modules. It requires
`HEPTA_HIA_SOURCE_BUILD_COLD_REPORT` and refuses a development compiler. The
original `AgentSelfhostSharedTests` fixture builds its compiler frontend from
that matching cold report; its fourteen tests are not inherited or changed.
The source contract and exact workflow inventory include the new module.

One disposable isolated Python child compiles a real candidate, requests a
fresh service `lowering_refinement` proof with the compiler and linker
unavailable to that proof request, retains the five SMT queries and exact
object/final bytes, then checks the no-import ELF before loading. The child
uses the invoking Python environment with `-I`; pinned dependencies must be
installed in that environment rather than supplied only through `PYTHONPATH`.
It observes the sealed mapping with the fixed selfhost loaded binder and
requires full `image_binding` equality with the fresh proof and the
service-retained entry offset before any target call. It calls the original
image for the 256 u8 inputs, observes again, and closes its own loader reference,
descriptor and fixture. The original gate's stdout retains the actual artifact
bytes, queries, proof, two observations and all finite results for inspection.

This gate qualifies only the exact source/cold/compiler combination that
actually runs it. The earlier supplied-byte controls cannot stand in for this
gate. It does not exercise the service's evaluation budget owner, the runner's
production admission path or a generation lease. Those requirements remain
separate before any selfhost `evaluate`, `adopt` or `rollback` path is enabled.

## End-to-end qualification

After checking out a clean, independently frozen commit, run:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_safe_core_loaded
python -B tools/qualify_hia_safe_core_loaded.py \
  --expected-head FULL_40_CHARACTER_FROZEN_COMMIT \
  --output /absolute/new-loaded-evidence
```

The qualification builds the retained scalar-add, guarded-update and readonly
examples using the direct machine backend. It independently checks the supplied
Core/object/final bytes with the original five all-input model obligations
**before** loading, pins the same final bytes in a sealed descriptor, observes
the exact live executable mapping, performs the retained finite native cases,
and checks the mapping again before closing the library and descriptor. Source
commit, raw tree/file inventory, object/image bindings, SMT queries, actual
mapping and finite observations remain distinct in the report.

Regression controls include a different entry within the same sealed RX file,
a different sealed inode, unsealed input, unavailable process memory, and a real
private COW modification. The COW control restores the original byte and RX
permissions before any subsequent native invocation. It demonstrates an actual
case where the file and inode still agree but the executing bytes differ.

## Scope

This is current local evidence, not enduring attestation or execution authority.
The caller retains its dlopen reference and descriptor and uses the checked ABI.
The sequential host must not concurrently unmap, rewrite or replace the code.
Checks before/after calls do not prevent a hostile host from changing memory
between observations, and a signed or hashed receipt cannot do so either.

The independent Python Core/x86/ELF models and Z3 remain trusted. The kernel,
loader, libc abort target, foreign-pointer liveness and existing Safe Core caller
contracts remain assumptions. No complete ISA refinement, Python checker
soundness, whole-language safety, concurrency, side-channel, hardware-fault or
absolute-safety theorem is added. Finite native observations supplement the
all-input result in the declared model; they do not replace it.
