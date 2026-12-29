# Two compiler targets from the original word-tool sources

[bootstrap_v2.py](bootstrap_v2.py) extends the [AArch64 rebuild](BOOTSTRAP_WORD.md)
without changing that experiment. Two original v2 sources now pass through
HIA programs inside emulated Linux AArch64 before taking separate AArch64
and x86-64 paths. Run with the same files, environment and variables.

```sh
python3 -IB "$WORD/bootstrap_v2.py" --hepta "$ROOT" >bootstrap-v2.json
```

The experiment performs 27 guest builds over G1 through G4. At G2 the
original triple builds the extended reader, compiler and writer together
with three additional HIA tools. These six tools rebuild themselves in G3
and G4. Their complete packet, AArch64 text, object and independently
linked image identities must agree. Each of G3 and G4 also rebuilds the
division probe and both word tools and runs the same six application
batches. The Linux replay records 147 guest processes including refusals.

| Additional source | Source bytes | AArch64 text | AArch64 object |
| --- | ---: | ---: | ---: |
| [v2 frontend](../../examples/hia_bootstrap/assembly_v2_frontend.hepta) | 90,012 | 118,220 | 118,904 |
| [Numbered indenter](word_indent.hepta) | 3,436 | 3,696 | 4,376 |
| [x86-64 compiler](../../examples/hia_bootstrap/selfhost.hepta) | 468,872 | 538,812 | 539,496 |

## Two consumers of compact v1

The HIA v2 frontend converts [word_input.hepta](word_input.hepta) and
[native_a64.hepta](native_a64.hepta) to 45,194 and 56,426 bytes of compact
v1. The exact responses feed both paths.

- The strict AArch64 reader expects two spaces before operations and
  terminators. [word_indent.hepta](word_indent.hepta) copies the fixed
  numbered representation, adding those spaces at the beginning of
  value, store, jump, branch and return lines. It distinguishes branch
  from block by the second byte. The output must equal the independently
  rendered verified Core, byte for byte. The HIA reader consumes the
  guest's actual output. The host rendering remains a comparator.
- The HIA x86-64 compiler consumes the compact representation directly.
  The 45,994-byte parser and 52,289-byte emitter must be Linux x86-64
  ELF64 executables and match the existing [parser](word_input.py) and
  [emitter](native_a64.py) hashes. Neither binary runs in this test.
  The same compiler emits 136,038 and 628,108 bytes of raw x86-64 payload
  for the v2 frontend and its own source. These two payloads lack an ELF
  entry wrapper and are checked separately.

[bootstrap_v2_pins.json](bootstrap_v2_pins.json) holds predictions from
independent HIA interpretation before Linux execution. The host still
checks Core, bootstraps the original seeds, prepares the fixed frame
codec and Linux startup, links with LLD, orchestrates QEMU and compares
outputs. The indenter is a bounded layout adapter. Grammar, effect and
type admission remain with their respective readers and verifiers.

## Retained limits

Four bad normalizer inputs, seven indenter inputs and both unindented
reader requests must fail without an output body. Two fresh conversions
must then succeed. The x86-64 compiler refuses the original and extended
AArch64 compiler sources. Both have four blocks in function f1 with 17
parameters, beyond the x86-64 compiler's 16-argument edge limit. This
version records those refusals. It does not alter either old program.
This is a Linux user-mode emulation experiment with the fixed numeric
HIA profile. It makes no physical device, deployment, or general Core
self-hosting claim.
