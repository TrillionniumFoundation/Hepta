# HIA assembly to x86-64 and AArch64 instructions

The [paired replay](native_front.py) starts from the three-generation fixed
point in a successful, source-matched [cold run](COLD_NATIVE.md). B3 builds
five HIA components. Each build must produce the same pinned bytes twice,
with distinct initial workspace contents. A fresh sealed process runs each
stage. No repository default or running installation changes.

| Stage | Actual producer | Checked output |
| --- | --- | --- |
| Assembly | [HIA frontend](../../examples/hia_bootstrap/assembly_core_frontend.hepta) | Primitive Core JSON from original assembly |
| Instruction selection | [HIA selector](selector/README.md) | Two bytes for the comparison and register order |
| Linux x86-64 | [HIA encoder](../../examples/hia_bootstrap/pair_select8.hepta) | Eight instruction bytes |
| AArch64 | [HIA encoder](arm64/NATIVE12.md) | Twelve instruction bytes |
| Linux object | [HIA ELF writer](COLD_ELF.md) | 664 bytes for calculate in ET_REL format |

The selector receives the native frontend's actual JSON. Its stdout is passed
to both encoders after an independent host check of the same wire, descriptor
and original assembly. Reordering JSON object members during normalization
does not change a checked Core. The native selector and native JSON parser
are both required. A host disagreement stops the experiment.

The [receipt](native-front.json) contains 36 source digests. Every unsigned
comparison and operand order is written as v1, as v2 with entry abbreviation,
and as v2 with a comment and CRLF. Each triple must produce one identical
native wire, Core and x86 object. The independent host compare uses the
pinned [matrix](arm64/matrix.json). For each distinct object, GNU ld
links the new HIA output. The checker verifies all five obligations on
the linked image and a separately generated hosted control must agree
byte for byte. This gives twelve checked subjects. The Arm path stops
after matching the instruction bytes to the reviewed matrix and reference.

Two syntax errors and a short output buffer test the native parser.
A type mismatch and a different return expression reach the selector,
which must reject them. Independent Core checking must reject the former.
The latter is valid Core outside this producer's selection rule.
The [response tests](test_native_front.py) also check descriptor drift,
invalid image pins, partial output after refusal and changed extents.

## Reproduction

Use the trusted Linux x86-64 toolchain in [the Arm replay](arm64/NATIVE12.md)
and GNU ld 2.44. Retain the matching cold report and original evidence directory.

```sh
d=experiments/hia_pair_select8
python -I -B "$d/test_native_front.py" -v
python -I -B "$d/native_front.py" --cold "$COLD" --cold-sha256 "$COLD_SHA256" > local-pair.json
```

Two runs with the same e34644b cold report gave identical receipts. New
cold runs have new report hashes. The native frontend and x86 encoder
are in the cold manifest. The selector, Arm encoder, object writer and
experimental drivers have separate identities. The driver orchestrates
processes, runs Python verification and uses GNU ld for shared libraries.
The linked functions are never loaded by this experiment. These results
establish no production, device, performance or whole-language guarantee.
