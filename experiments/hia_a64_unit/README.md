# Combined AArch64 HIA unit experiment

[unit.hepta](unit.hepta) is one native ARM64 assembler. It handles the
previous [explicit v8 scalar profile](../hia_a64_export/README.md),
[private objects](../hia_a64_local_object/README.md), four v6 signed
exports and explicitly named selfhost_exec programs. The checked Python
entry point requires one of the four modes below. It revalidates Core,
pins the compiler image and compares the complete result against a
separate encoder before returning bytes. The raw native tool assumes
prior validation. It has no external compiler or linker dependency.

| --kind | Source or intent | Native output |
| --- | --- | --- |
| exec | selfhost_exec with the private three-buffer entry | Linux AArch64 ELF64 executable |
| local | v8/v9 without explicit exports, other module names | ET_REL with hidden local functions only |
| scalar | explicit v8 unsigned scalar export | AAPCS64 ET_REL |
| signed | explicit v6 (i32,i32) to i32, effects(trap) | AAPCS64 ET_REL with Linux process traps |

Private descriptors 256 through 259 denote (u64,usize), (bool,u64),
(u32,usize,usize) and (usize,usize) respectively. The caller receives
up to three values through x0, x1 and x2, saves the extra results in
distinct slots, then uses the existing single-value path for the first.
Void internal helpers have no result spill. A single-value tail call
cannot bypass the multi-result checks. The previous bool.not support
is retained. Explicit checked narrowing from usize to u32 and trap user
are used by the real two-result normalizer.

The signed profile consumes only the low 32 bits of the two incoming
registers. Values in private slots are sign-extended. Division and
remainder reject zero divisors and signed minimum divided by minus one.
Overflow and narrowing faults terminate the isolated Linux process with
status 86. This profile is unsuitable for direct calls inside a long-lived
application that expects recoverable exceptions.

## Replay

Use Linux, Python 3.12, trusted qemu-aarch64, Clang 19 and LLD 19.
LOCAL_STAGE3 is the preceding local-object compiler. Use an external,
fresh output directory. The repository's current production entry points
and admission gates are unchanged.

```sh
A=experiments/hia_a64_unit
Q=$(command -v qemu-aarch64)
OUT=$(mktemp -d)/build
python3.12 -IB "$A/test_unit_profiles.py" -v
python3.12 -IB "$A/qualify_unit.py" "$LOCAL_STAGE3" "$Q" \
  "$(command -v clang-19)" "$(command -v ld.lld-19)" "$OUT"
python3.12 -IB "$A/checked_unit.py" "$OUT/stage3" --qemu "$Q" --kind signed \
  < benchmarks/hia_upstream_factorial/floor_reference.hepta > "$OUT/checked.o"
cmp "$OUT/checked.o" "$OUT/floor_reference/subject.o"
```

For the full [recorded trial](observation.json) on Linux x86-64, append
`--layout "$CAPACITY_BUILD" --normalize "$NORMALIZE_BUILD" --old "$HIA_AS_NATIVE"`
to the qualification command. Those optional inputs are the original
capacity build's hia-as, the normalize build's legacy, tuples and request
files, and the older standalone assembler. All files are hash-checked.
Three recent x86 tools reproduced one identical x86-to-ARM64 compiler,
which rebuilt the 655,360-byte ARM64 image and all 28 selected products.
The original, smaller x86 assembler refused this larger compiler source
with status 2 and no bytes. G0 through G3 on ARM64 were identical.

## Observed boundary

This targeted trial exercised 28 pinned inputs, including the 19 previous
object refusals, five previously supported explicit scalar files and four
selfhost_exec tools. Native and cross-host results matched the separate
encoders. The 79 recorded tool calls include ten rejected sources. The
normalizer produced the expected 587,373 bytes from the 588,448-byte
request. It rejected the short request and trapped on both malformed edits.

The 1,809 additional Linux QEMU calls comprise 758 retained local-object
cases, 27 real lexer and constant-parser cases in the 30-function bootstrap
component, and 1,024 signed calls with 104 expected process traps. Signed
calls use a Cartesian product of 16 boundary values. These are finite
observations. The trap categories come from the reference interpreter.
The native observation is the exit code and absence of output. For eight
affine cases only the contract's first 200 of 232 bytes have an expected
value. Component-generated constant instructions are compared byte for
byte and are never executed by this trial.

The earlier 347 non-selfhost_exec encoding results require a separate
mode choice. This experiment preserves private object linkage for those
module names. It makes no general ABI, compiler-correctness, arbitrary
heap-owner, phone execution, signing or deployment claim.
