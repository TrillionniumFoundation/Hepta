# Explicit AArch64 linked-function validation

This independent read-only profile binds a complete supplied scalar object
function to the corresponding file bytes and declared RX segment in one static
AArch64 ELF64 ET_EXEC. It then invokes the existing supplied-object validator,
with its original five fresh SMT obligations and the same total deadline.

A successful result identifies the whole final file by SHA256 and size. The
semantic claim covers only the one complete HIA function. It does not prove the
startup code, observer, other functions, operating system, whole executable or
actual loaded bytes. It grants no execution, adoption, lease or retirement
authority. Existing ARM Agent execution refusals and object-only proof profiles
are unchanged.

## Explicit API and CLI

The new proof profile is:

`hepta.hia.arm64-scalar-supplied-linked-function-semantics.v1`

Only the target `aarch64-linux-android` is admitted by this first slice.

```python
from hepta.hia_arm64_linked_validation import (
    PROFILE, validate_arm64_linked_function,
)

result = validate_arm64_linked_function(
    core_bytes, object_bytes, final_elf_bytes,
    target="aarch64-linux-android", profile=PROFILE,
    timeout_ms=15000,
)
```

The command captures bounded ordinary files in an owned Python child and retains
all three exact inputs, the full nested object report and five SMT queries:

```sh
python -B tools/check_hia_arm64_linked_function.py \
  --profile hepta.hia.arm64-scalar-supplied-linked-function-semantics.v1 \
  --target aarch64-linux-android \
  --source supplied.core.json --object supplied.o \
  --final-image linked.elf --output new-evidence-directory
```

Optional `--source-sha256`, `--object-sha256` and `--final-image-sha256`
pin the captured inputs. The output directory must be new under an existing
ordinary parent. The original default 15000 ms and 100–60000 ms configured
budget remain; input capture, relation checking, solver work, cleanup and final
publication share one deadline. The owner reserves the original three seconds
for child cleanup and 0.25 seconds for publication. An insufficient window
refuses before starting a child.

The command's zero exit and exact stdout receipt SHA are required for a terminal
success. A retained partial file always has `ok=false` and requires a
successful owner terminal; it is not an approval token. The unchanged platform
capture owner and any platform helper are included in before/after source
identity. Its inherited environment is not rewritten, and the independent
validator still refuses selected native helper configuration.

## File binding

The object is admitted by the original closed ARM64 scalar object binder:
at most 64 KiB, at most 4096 text bytes, one ordinary C export, no imports and no
relocations. The Core restriction remains primitive v8, one straight-line
function, at most six unsigned scalar parameters, one unsigned scalar result,
and at most 64 unsigned constant/add/subtract/multiply wrapping operations.

The final ELF limit is 16 MiB with at most 32 program headers, 4096 section
headers and 65536 symbols. It must be little-endian AArch64 ET_EXEC with ordinary
complete section and symbol tables. Section names and symbol strings are
bounded; extended-index tables and unsupported roles refuse.

The exact global default-visible STT_FUNC extent must lie within its complete
nonwritable executable section. Its file interval and virtual interval must
correspond under the same unique RX PT_LOAD. All function bytes must equal the
original object's complete text. Literal and rounded LOAD virtual ranges and
file-backed LOAD aliases are rejected when ambiguous. LOAD alignment is limited
to 16, 32 or 64 KiB. BSS cannot provide function bytes. An explicit nonexecuting
GNU_STACK is required.

The closed static layout rejects interpreter/dynamic headers, nonempty
relocations, undefined external symbols, writable executable mappings,
constructors, TLS and unwind sections. Opaque read-only merged-string data
(`SHF_ALLOC | SHF_MERGE | SHF_STRINGS`) is admitted as data; none of its
contents is part of the function semantics. The ELF entry must be file-backed
in declared RX bytes, but its behavior is not proved.

## Separate proof scope

The new report nests the original object report verbatim. Its original
`final_image_checked=false` and `loaded_image_checked=false` remain.
The new relation records `final_function_bytes_bound=true` only after
complete immutable byte binding. These fields remain false:

- `whole_final_executable_semantics_proved`
- `loaded_image_checked`
- `runtime_mapping_permissions_checked`
- `execution_authority_granted`
- `whole_isa_proved` and `whole_abi_proved`

The original caller assumptions still apply: a private live initialized stack
region, aligned SP and valid LR; trusted independent Core/A64 models, Python and
pinned Z3; no concurrency, signals, timing, FP/SIMD or whole-platform safety
claim. File source identities do not prove correspondence to loaded checker
memory.

The API is independent of the Agent proof catalog. No new MCP tool argument,
operator execution selector or loaded-image capability is introduced.

## Retained inputs and controls

The test capsule preserves actual bytes from public commit
`7be4bd6bd976c23dcbe489fdab5507696f7cf6d3`, under
`docs/audit/evidence/common-7e9761f6-android-retained/`:

| Input | Original SHA256 |
| --- | --- |
| Android original evidence ZIP | `656c4b3302e5d1d72719c949f020023a813cb2763d6db6946dd5c359b8841f1c` |
| Retained subject ZIP | `c50568b041d76923468e4662c8e5867ba2601b1406dce3134741b4f31aafd640` |
| Complete retained subject manifest | `910b2106bb72eaaa2fed52b891b527ae2648d01f1c264c1acf25514483cd44a7` |
| Static linked observer ELF | `e2cf8d682faafc47c78f1e8b69435a431e6131e2e5f6fdfdedad7a87a97b6310` |

The eleven object/Core pairs were produced under source `7e9761f6`.
Those historical observations are input provenance only. Tests on a new source
do not inherit the old producer, cold, platform execution or mapping claims.

Controls use the retained real ELF and harmless metadata or byte mutations:
header and target mismatch, symbol size/visibility/duplicates, range and
permission mismatch, overlapping mappings, BSS, dynamic/relocation metadata,
missing bytes, changed function bytes, incorrect Core semantics, pin mismatch
and deadline exhaustion. A different opaque data byte can retain function
binding while changing whole-file identity; this explicitly tests the limited
semantic claim. No changed ELF is executed.

The guide and retained capsule are source-distribution inputs. Only the
read-only CLI is registered in the existing installed validation-resource role.
Qualification receipts must name the exact new source and actual attempted
gates; this document is not a successful test or cold-start receipt.
