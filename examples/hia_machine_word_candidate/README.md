# Explicit v9 word I/O candidates for the x86-64 encoder

This experiment uses one concrete property of the existing private encoder.
Its packet, result header and output cursor all use 64-bit little-endian
words. The v8 encoder assembles those words one byte per loop iteration.
The v9 candidates change four or five helpers by explicit HIA edits.
No compiler optimization pass or installed default changes.

## Build on Linux x86-64

Start from a successful [machine author build](../hia_machine_author/README.md)
and the [author kit](../hia_author_kit/README.md). Use a fresh directory outside
the checkout. Consume outputs only on success.

```sh
sh examples/hia_machine_word_candidate/rebuild.sh "$MACHINE_BUILD" "$KIT" "$NEW_DIRECTORY"
```

The command pins the inputs, compiles the HIA function author and reuses the
machine author's body selector. It explicitly moves the original module
body into the v9 schema before composing any v9 replacements. The original
author continues to reject cross-schema merges. The compiler must reproduce
the original v8 flat image and packet executable from the v9 control.
The native assembly and packet binaries are built without Python.

| Variant | HIA changes | Flat bytes | Packet command bytes |
| --- | --- | ---: | ---: |
| control | Schema only, identical machine bytes to v8 | 37,233 | 38,328 |
| word | f10 through f13 use checked little-endian word operations | 34,467 | 35,562 |
| inline | Also inline cursor load and update into f8 | 34,407 | 35,502 |

All three share the same command decoder, operand guards, instruction
selection and byte order. The standalone packet format is unchanged.
These commands emit bytes. They do not execute the emitted instructions.

## Independent checks

Run from the matching cold checkout with the nested report and B3 present,
the adjacent machine author example available and the repository's pinned
Z3 Python package. The optional timing flag invokes the native benchmark.

```sh
python -I -B examples/hia_machine_word_candidate/observe.py \
  --machine-build "$MACHINE_BUILD" --kit "$KIT" \
  --cold "$COLD" --cold-pin "$COLD_PIN" --output "$NEW_OBSERVATION" --timing
```

The observer checks the original source against the admitted cold inventory,
compiles v8 and all nine variant images again using B3, and requires exact
byte equality. Each variant runs the same 159 public cases through both
the flat implementation and the executable packet interface. All 37 native
commands must be entered. Reference instruction methods are disabled during
the native comparisons.

For the private three-buffer ABI, the observer compares the entire input,
output and workspace plus status. The cases include all 256 register pairs
for each command, all 64 alignment residues at alignment 64, signed and
immediate boundaries, extra buffer capacity and refusal cases. Each variant
had 9,655 accepted calls and 134 expected refusals. Refused calls had to
leave all three buffers unchanged.

### Scope of the Z3 checks

`prove.py` reads the verified Core of the emitted source files. It requires
the 14 functions in their original order and verifies which bodies changed.
It compares f8 and f10 through f13 on the actual v9 control and each
candidate using a restricted interpreter with LP64 bit vectors and byte
arrays. It follows calls, requires loop branches to simplify to concrete
choices, rejects unknown operations and checks bounds and shift widths.
The solver must first find a satisfiable input domain. It must then reject
both a safety-condition violation and any difference in return value or
either final byte array. Unknown and timeout results fail the check.

The word helpers require a complete accessible eight-byte range. The byte
emitter requires separate buffers, a readable and writable eight-byte cursor
and a cursor within the output. The proof checks these helpers under those
conditions. It does not prove that all callers establish them, that invalid
accesses have identical partial effects, or that the HIA compiler and CPU
implement the modeled semantics. The full encoder and native ABI checks
above are differential tests.

### Local timing

The optional benchmark wraps each encoder in the same HIA loop. Each packet
is encoded 2,048 times before proceeding to the next packet. One untimed
warm-up precedes all six permutations of the three variants. Each sample
covers one complete workload. Buffers are prepared before timing and checked
against a single control call afterwards. Timing includes one Python foreign
function call per packet and the native loop. It excludes source generation,
loading, process startup, host label management and execution of generated
code.

| Workload | Encodings per sample | Control ns | Word ns | Inline ns | Control / inline |
| --- | ---: | ---: | ---: | ---: | ---: |
| One packet per command | 75,776 | 2,045.520 | 385.294 | 328.688 | 6.223× |
| 194 calls from the public cases | 397,312 | 2,306.157 | 437.283 | 342.364 | 6.736× |

The table reports median elapsed nanoseconds per encoding in one local run.
`evidence.json` includes every raw wall and process CPU sample and the packet
stream digests. Repeated identical packets favor warm state and predictable
branches. This measurement addresses the encoder only. It provides no
timing result for generated applications, complete builds, Rust or C++.

The recorded cold checkout is Hepta
`c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`. The candidates remain
separately pinned experiments. They do not replace the qualified image,
publish manifests, or alter an installed selector.
