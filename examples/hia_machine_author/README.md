# Rebuild the ordinary x86-64 instruction encoder in HIA

This example builds the existing `machine_encoding` owner without reading its
checked-in target or running the Python AST generator. It uses the
[native assembler](../hia_assembler/) and a copied
[author kit](../hia_author_kit/README.md). It also builds an executable test
adapter for the existing private 64-byte instruction packet.

## Standalone build on Linux x86-64

Use the `bin` directory produced by the native assembler build and the `kit`
directory produced by the author kit. Choose a fresh external output
directory. Only consume results after the command succeeds.

```sh
sh examples/hia_machine_author/rebuild.sh "$ASSEMBLER_BIN" "$KIT" "$NEW_DIRECTORY"
```

The command captures the inputs and checks their hashes. Native HIA programs
compose the functions, parse assembly, render Core and emit machine bytes.
The shell provides file transport, one-byte selectors, timeouts, checksums
and comparisons. The command needs neither a Python installation nor an
external assembler or linker.

| Artifact | Result |
| --- | --- |
| `readable.hepta` | Complete editable assembly v2 with named operands and comments |
| `numbered.hepta` | Assembly v2 with the historical numeric identifiers |
| `core.json` | Core document parsed by the native HIA assembly frontend |
| `machine_encoding.hepta` | Canonical 30,865-byte assembly v1, identical to the reference |
| `machine_encoding.flat` | Original 37,233-byte three-buffer native encoder |
| `encode` | 38,328-byte executable test adapter |

## Function sources

The seven encoder-specific functions were transcribed once from the
checked assembly into v2, with descriptive suffixes, typed literal and
call shorthand, abbreviated entry blocks and comments. They are the
editable inputs in `encoding.hia.inc` and `memory.hia.inc`. Changes to
those inputs must be reviewed against the historical source and image
pins. Seven other functions come from the kit's scalar leaf source.

| Encoder | Implementation |
| --- | --- |
| f0–f2 | Packet decoding, operand admission, signed 32-bit check |
| f3–f5 | Data transfer, integer arithmetic and control operations |
| f6 | Scalar leaf f14, register pair encoding |
| f7 | Memory addressing, REX, ModRM, SIB and displacement |
| f8–f13 | Scalar leaf f15–f20, byte and word helpers |

`compose.hepta` takes a one-byte selector followed by the named input.
`X` and `Y` select the two ranges of the pinned scalar leaf and remap
both definitions and calls. `N` removes the local descriptive suffixes
after numbered function and value names. `R` selects function bodies
after the original header. These operations are specialized to the pinned
assembly forms. They are not a general identifier transformation.

The readable assembly is compiled directly **before** removing any suffix.
The command also rebuilds the renderer from the Core JSON frontend with the
kit's renderer author. A small HIA entry sets its private limits to 16,000
nodes and depth 32. The native parser and renderer then reproduce the
historical v1 assembly from the numbered v2 source. The classic compiler
and the new assembler compile that v1 source. All three flat images must
match exactly.

## Packet test

The adapter consumes one little-endian `HIAX6402` packet. It validates the
status and output extent and writes the original eight-byte length followed
by up to 63 instruction bytes. No output instruction is executed. For a
single `ret` encoding, all six argument words are zero. The
command ID is 30.

```sh
{ printf 'HIAX6402\036'; dd if=/dev/zero bs=55 count=1 status=none; } |
  "$NEW_DIRECTORY/encode" | od -An -tx1
```

The expected bytes are `01 00 00 00 00 00 00 00 c3`. This private packet
does not convey source admission, ownership or permission to execute code.
The public Code interface still performs its own operand checks and manages
labels, fixups and relocations.

## Independent observation

Use the checkout, B3 and nested report matching a completed cold report.
The extra single-executable assembler is optional for the observer. It is
absent from the standalone build's dependencies.

```sh
python -I -B examples/hia_machine_author/observe.py \
  --assembler-bin "$ASSEMBLER_BIN" --kit "$KIT" \
  --cold "$COLD" --cold-pin "$COLD_PIN" --output "$NEW_OBSERVATION" \
  --standalone "$SINGLE_ASSEMBLER"
```

The observer compares the canonical source and Core document, independently
compiles both spellings with B3 and checks the adapter and author images.
When selected, the pinned single executable must also reproduce the flat
encoder and command from their sources.

It runs the repository's 159 public instruction cases through the reference,
the rebuilt flat encoder and the packet command. The reference instruction
methods are disabled during both native runs. The observer compares final
bytes, repeated finalization, labels, fixups, relocations and diagnostics.
It checks 37 commands, 194 calls per native route and 147 accepted plus 12
refused cases. Twelve malformed packets and six malformed composition inputs
must independently exit 2 with empty standard output.

`evidence.json` records a run against Hepta
`c53a47f1727609d48b5a8464fc41dfc03d2b9bc7`. The local inputs have separate
pins. The original cold contract, Python regeneration checks, installed
selection and production release gates remain unchanged. The examples
establish reproducibility and tested behavior for this encoder only.
