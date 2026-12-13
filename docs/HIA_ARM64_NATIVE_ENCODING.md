# Explicit HIA A64 instruction encoding

The `hepta.hia.program.arm64-scalar-object-hia-encoding.v1` API uses a separate
HIA component to produce every instruction byte of the existing finite ARM
scalar profile. The component runs as a native **Linux x86-64 LP64** image and
returns **A64** little-endian bytes. Host and output target are different.

Python still admits Core, traverses SSA, assigns stack slots, writes the Mach-O
or ELF container, and publishes the object. This component does not provide an
ARM-hosted compiler, a complete selfhosted backend, a semantic proof, target
execution, linking, installation, or release activation. Existing CLI, hosted
and MCP producers retain their selections; none automatically adopts this API.

## Explicit selection

Build the image with a completed cold report for the **complete current source**:

```sh
python -B tools/build_hia_arm64_encoding.py \
  --compiler /absolute/path/to/matching/B3.bin \
  --cold-report /absolute/path/to/hia-cold.json \
  --output /absolute/new/encoder-directory
```

The shared builder retains exact-source admission, eleven cold checks, three
matching generation hashes, native compiler invocation and input/output
readback. A development image never substitutes for this cold report. The
encoder is a separate HIA program; it does not add functions, blocks or
operations to `selfhost.hepta`, or increase any compiler capacity.

The public Python API requires the absolute local manifest path and SHA256 of
its complete original bytes:

```python
from hepta.hia_arm64_scalar_native import (
    build_arm64_scalar_object_with_native_encoding,
)

receipt = build_arm64_scalar_object_with_native_encoding(
    core_document,
    "/absolute/new/program.o",
    target="aarch64-linux-android",
    encoding_manifest="/absolute/encoder-directory/manifest.json",
    encoding_manifest_sha256=manifest_bytes_sha256,
)
```

The other exact target is `arm64-apple-macos13`. The immutable Core API is
`emit_arm64_scalar_object_with_native_encoding(verified_program, ...)` with the
same required arguments. Discovery is `arm64_scalar_native_encoding_profile(target)`.

This operator selection is not an MCP argument or an ambient default. Nonempty
`HEPTA_HIA_*_MANIFEST` selections are refused by the public object API before
Core admission or encoding. The API does not remove those variables, fall back
to Python instruction encoding, or accept an executable from submitted Core.

The existing loader maps the pinned x86-64 image anonymously, changes the map
from RW to RX, and keeps it alive. It is not a sealed ELF loader or an execution
sandbox. The manifest, installed HIA source, image file, compiler digest and
actual mapped image identity are separately bound. Ordinary files are checked
again after encoding and around publication. This does not prove correspondence
between current Python files and all loaded Python code.

## Closed command ABI

`arm64_encoding.hepta` accepts exactly three buffers: 64 input bytes, 40 output
bytes and 8 cursor-workspace bytes. The input is eight unsigned 64-bit
little-endian words:

| Word | Meaning |
| --- | --- |
| 0 | ASCII `HIAA6401`, interpreted as a little-endian u64 |
| 1 | Command ID, 1 through 10 |
| 2 | Destination register |
| 3 | Left/source register |
| 4 | Right register |
| 5 | Constant, frame size or stack slot |
| 6 | Normalization width |
| 7 | Reserved, always zero |

All fields are validated at their full 64-bit width. No low-bit truncation
precedes admission and no command accepts a preencoded instruction word. Every
unused field is zero. The register set is `{0,1,2,3,4,5,9,10,16,29}`.

| ID / command | Used fields | Additional bounds | Bytes |
| --- | --- | --- | --- |
| 1 / prologue | value: frame size | 0..560, multiple of 16 | 8 or 12 |
| 2 / move | destination, left | Both in the register set | 4 |
| 3 / constant | destination, value | Any u64 constant | 4..16 |
| 4 / normalize | destination, width | Width 8, 32 or 64 | 8, 8 or 0 |
| 5 / load | destination, value: slot | Slot 8..560, multiple of 8 | 8 |
| 6 / store | left, value: slot | Slot 8..560, multiple of 8; left is not x16 | 8 |
| 7 / add | destination, left, right | All in the register set | 4 |
| 8 / sub | destination, left, right | All in the register set | 4 |
| 9 / mul | destination, left, right | All in the register set | 4 |
| 10 / epilogue | None | All operand fields zero | 12 |

Load and store use x16 as a temporary address register. Store of an original
x16 value is refused because address calculation would overwrite it. The finite
lowerer stores x9 and does not need that combination. Add/sub retain the original
ADDS/SUBS forms; normalization is a separate command. The epilogue restores the
original frame and returns. This interface does not authorize arbitrary
assembly programs or establish a general ABI proof.

HIA validates the complete packet and buffer sizes before modifying either
writable buffer. Refusal returns exactly `0xfffffffd`, observed through the full
64-bit return ABI, and leaves all 48 writable bytes unchanged. Success returns
zero. Output bytes 0..7 contain the emitted length; instructions start at offset
8. The cursor equals `8 + length`. The bridge checks the command-specific
lengths in the table and unchanged sentinels in the unused 32-byte capacity.
Normalize-to-64 validly writes length zero and cursor 8; constant zero still
emits one MOVZ instruction.

## Finite object boundary and evidence

Core admission remains explicit primitive v8: one effect-free function, one
straight-line block, one unsigned result, at most six register parameters and
64 operations. Types are u8/u32/u64; operations are const and wrapping
add/sub/mul. No calls, branches, foreign buffers, machine plans, imports or
relocations are added. At most 70 stack slots need 560 frame bytes. The derived
maximum text size is 2,464 bytes; the object limit remains 64 KiB. This bound is
checked separately from functional tests.

Qualification distinguishes the independent Core VM, execution of the x86-64
encoding component, and execution of the resulting ARM code. Native controls
compare all eleven existing programs in both formats: 22 objects, from eleven
Core JSON and eleven case JSON files. They forbid the retained Python encoder
and lowerer on the new path. Exact object/text equality can connect artifacts
to prior finite target observations; it is not a fresh platform qualification
of the complete new source tree.

Source controls cover generation, all commands, boundary values, full-width
packet refusal, unchanged refusal outputs, bridge contracts, strict cold
admission and workflow completeness. Native controls retain command observations,
objects, selected identities, publication receipts and installed-resource
observations. The separate ARM supplied-object semantic validator has its own
proof boundary. Encoding receipts grant no proof or execution authority.
