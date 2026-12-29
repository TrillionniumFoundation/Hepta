# Private ARM64 module objects

[local.hepta](local.hepta) is a separate experimental assembler for
primitive v8/v9 modules without an explicit exports declaration. It
emits one AArch64 ELF64 ET_REL file, binding every function as STB_LOCAL
and STV_HIDDEN. The caller makes a deliberate choice to keep these
functions internal, including scalar functions which other profiles
may expose. No public ABI, production CLI, deployment or device behavior
changes here. For explicit public scalar exports use the
[scalar experiment](../hia_a64_export/README.md).

Every local function takes the same private HIA calling convention. x0
points to a sequence of 16-byte slots, carrying a scalar or buffer address
in the low word and zero or a byte length in the high word. x16 tracks
the remaining non-tail call budget. The result is a single scalar in x0.
A caller is responsible for correct scalar representation, argument
types, buffer lifetime, disjoint mutable regions and sufficient stack.
The trial starts with budget 127. A function uses a 32 or 36 KiB local
frame plus the frame record. A checked fault terminates the **entire
Linux process** with status 86. These private objects are for isolated
tests and internal linking only.

The HIA reader preserves names while allocating dense local indices. It
reserves at most 786,432 bytes for the local SSA packet, then a separate
area for the source names and their sort order. After instruction emission
and internal branch fixups it writes an aligned text section, sorted
symbol and string tables, an empty relocation section and a nonexecutable
stack note. The added operations cover unsigned checked arithmetic,
bitwise NOT, and a subset of signed i64 constants, comparisons, wrapping
casts and checked add/subtract/multiply. Private tag 42 is reserved.
A separate selfhost_exec branch still builds the compiler itself.

Use [checked_local.py](checked_local.py) to require Core admission, the
selected local profile, a pinned tool and an independent whole-object
comparison. The raw binary assumes prior verification. The comparison
encoder reversibly normalizes local names only inside its own reference
model. All native assembly inputs retain their original bytes.

## Reproduction

Use trusted Linux x86-64, Python 3.12, QEMU AArch64, Clang and LLD 19.
Obtain EXPORT_STAGE3 from the preceding explicit export experiment.
Create an external output directory with a fresh final component.

```sh
A=experiments/hia_a64_local_object
Q=$(command -v qemu-aarch64)
OUT=$(mktemp -d)/build
python3.12 -IB "$A/test_local_object.py" -v
python3.12 -IB "$A/qualify_local.py" "$EXPORT_STAGE3" "$Q" \
  "$(command -v clang-19)" "$(command -v ld.lld-19)" "$OUT"
python3.12 -IB "$A/checked_local.py" "$OUT/stage3" --qemu "$Q" \
  < benchmarks/hia_source_scan/scan.hepta > "$OUT/checked.o"
cmp "$OUT/checked.o" "$OUT/scan/subject.o"
```

Append `--linux-assembler "$HIA_AS_NATIVE" --android-assembler "$HIA_AS_ANDROID"`
to the qualification command to reproduce all 68 assembler calls.
Both bridges produced an identical 519,478-byte x86-64 to ARM64 tool.
It rebuilt the compiler and all 14 objects. The ARM64 seed and three
self-builds produced four identical 524,288-byte images.

## Results and limits

[observation.json](observation.json) covers exactly the prior 19
refusals. Four older v6 programs with explicit signed exports and one
multi-result component module were refused by this profile. Fourteen
other files produced 35 local function symbols. This is a separate
profile from the 432 executable encoding matches and five explicit
scalar objects in the preceding inventory.

The [test caller](driver.c) uses a checked table of local offsets and
parameter shapes. [LLD](trial.ld) links each complete object in a distinct
section. [Readback](local_trials.py) verifies the function names, local
linkage, sizes, offsets and the complete linked bytes in a nonwritable
executable segment. Clang builds only the caller. HIA emits every subject
object directly. Trials use QEMU Linux and do not access a device.

| Workload | Trials | Expected process traps |
| --- | ---: | ---: |
| Four source scan implementations | 136 | 0 |
| F32 patch and short read | 5 | 1 |
| Q53 optimizer, Q96 affine and Q48 bias fixture cases | 62 | 0 |
| Root choice and scalar fixture | 24 | 0 |
| Original and optimized adjust, all byte inputs | 512 | 0 |
| Single mutable slot | 2 | 1 |
| Histogram and JSON marks | 17 | 0 |
| Synthetic u8/u32/u64/i64 checked arithmetic | 96 | 34 |
| Total | 854 | 36 |

All cases matched. For the eight affine inputs the reference covers the
first 200 of 232 returned bytes. The replay checks the full extent and
retains digests of the entire response. The remaining 32 scratch bytes
have no expected value. Passing these selected workloads establishes
neither general semantics preservation nor complete ISA safety.
