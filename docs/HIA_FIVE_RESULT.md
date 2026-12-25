# HIA five-result profile and agent block projection

The profile is an explicit Linux x86-64 producer for programs that need
four or five private return positions or up to 32 non-entry block arguments. The host entry and public scalar ELF
conventions are unchanged. The default selfhost compiler still has its
three-result limit. Select the variant explicitly when its profile fits.
The ordinary compiler never invokes the block projection command.

## Reproduce

Use a clean checkout, the standard seed toolchain, and a fresh absolute
directory outside the checkout as `work`.

```bash
set -euo pipefail
umask 077
python3 -IB tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
python3 -IB tools/build_hia_five_result.py \
  --compiler "$work/cold.cold/qualification.evidence/B3.image.bin" \
  --cold-report "$work/cold.json" --output "$work/five"
python3 -B -m unittest tests.test_hia_five_result tests.test_hia_agent_block_projection
lean formal/HiaBlockProjection.lean
lean formal/HiaWideBlock.lean
```

The builder checks source identity against the cold report, then compiles
`examples/hia_bootstrap/selfhost_five.hepta` with ordinary B3 and with
each successive native generation. W1 uses B3's private frame layout.
W2, W3 and W4 must agree byte for byte. W4 builds the primitive reader
and the packer. The resulting `hia-five-import-elf` accepts the same
primitive JSON revisions as the [primitive reader](HIA_PRIMITIVE_IMPORT.md).
It emits an ELF relocatable object on stdout. Check the exit code before
consuming the output. Neither Python nor a system assembler is invoked by
the deployed filter. The Python authoring driver shares the ordinary
generator and its authoring-time transformations. Hosted seed construction,
packaging, projection and test oracles remain separate dependencies.

A nominal module must first be elaborated to primitive Core. The command
rejects raw composite declarations. A module outside the supported resource,
entry or block limits can still be refused even with five results.

## Explicit reduction of dead edge arguments

```bash
source=tests/fixtures/hia_payload_bound/legacy_core.core.hepta
"$work/five/hia-five-import-elf" < "$source" > "$work/original.o"
python3 -IB tools/hia_agent_block_projection.py propose "$source" > "$work/candidate.json"
python3 -IB tools/hia_agent_block_projection.py check "$source" "$work/candidate.json"
"$work/five/hia-five-import-elf" < "$work/candidate.json" > "$work/checksum.o"
readelf -Ws "$work/checksum.o"
```

A proposal starts from direct reads, every entry parameter and every
resource. Backward demand follows every incoming argument to a fixed point.
The independent structural replay recovers ordered retained positions from
both verified inputs. It permits only removal of non-entry scalar
parameters and corresponding actual arguments. Re-verification checks the
remaining reads. A changed instruction, trap, effect, branch, resource or
public interface fails replay. No new parameters or blocks are allowed.

Both the original and the candidate fit the v2 producer. No proposal is
needed to compile the original. On this fixture 1,152 of 1,842 block parameters and 1,195 incoming arguments
are removed. Maximum block width falls from 25 to 10. The original fixture
is unchanged. Keep the input, candidate and checker digests with each
decision. A proposal is never automatically adopted or executed.

## Internal CFG representation

The v2 producer keeps the 16-parameter bound on function declarations,
calls, and entry blocks. Edge moves use 32 slots of 16 bytes each before
the result area. Every successor receives the predecessor values before
any destination SSA slot is changed.

The 320-byte block record contains six 32-byte arrays starting at 32, 64,
96, 128, 160 and 192. The parser writes the low and high bytes of each
variable number and its type. Incoming transfers write the root, parent
and original formal positions independently, so parsing a forward target
cannot overwrite its incoming loan state. The root and parent occupy five
bits each during transfer. No external buffer limit or function-parameter
limit changes. The Lean layout lemmas bound the arrays and check all
2,048 variable encodings and 1,024 pairs of root and parent positions.
These are representation facts only.

## Verification boundary

The private frame reserves 608 fixed bytes. Five result descriptors occupy
offsets [512,592). Each function record keeps five result types at
[192,232) and five provenance words at [272,312). Parser result staging and
return identities occupy [1040576,1040656) and [1040656,1040696) within
the existing workspace. The tests exercise scalar tuples, final-slot
shared and mutable loans, wrong origins and widths, nonzero workspaces,
older refusal cases and ELF identity against direct assembly.

The Lean file models projected reads, parallel transfers, finite execution
prefixes and numeric layout bounds. It assumes deterministic block semantics
with retained reads and unchanged world transitions. Parsing, the relationship
between the checker and these assumptions, instruction selection, the loader
and OS behavior are outside that proof. A fixed point checks reproducibility.
It cannot establish semantic correctness of the whole toolchain.
