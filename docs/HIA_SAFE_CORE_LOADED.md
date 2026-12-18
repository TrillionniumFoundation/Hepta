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

## Explicit scalar-call live binding

The existing two-to-four-function acyclic scalar-call supplied-ELF profile now
has an explicit live-binding path. The combined API freshly runs all original
model obligations and derives the exact source function inventory before binding
the sealed file, exported entry and complete executable segment. It accepts no
previous validation receipt. Default and leaf layout rules are unchanged.
See [HIA_SCALAR_CALLS_LOADED_V1.md](HIA_SCALAR_CALLS_LOADED_V1.md) for the exact
profile, retained normal native observations and remaining trusted components.
