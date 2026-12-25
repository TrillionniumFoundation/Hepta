# Large raw assembly profile on Linux x86-64

The explicit `hia-large-assemble` filter consumes v8 or v9 HIA assembly on stdin.
It emits a flat x86-64 buffer image on stdout. The existing reserved
`selfhost_exec` module label selects the syscall-only executable wrapper.
The ordinary compiler, the wide JSON / scalar ELF filter and their admission
rules are unchanged. This is a development profile. No MCP or Worker default
selects it.

## Reproduction

Use an empty, private directory outside the source tree as `work`. A clean
source checkout, standard seed dependencies and an x86-64 Linux host with
at least 8 MiB of usable process stack are required for these tests.

```bash
set -euo pipefail
umask 077
python3 -IB tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
python3 -IB tools/build_hia_large.py \
  --compiler "$work/cold.cold/qualification.evidence/B3.image.bin" \
  --cold-report "$work/cold.json" --output "$work/large"
exe="$work/large/hia-large-assemble"
env -i PATH= LANG=C "$exe" < examples/hia_bootstrap/selfhost_large.hepta > "$work/rebuilt"
cmp "$work/rebuilt" "$work/large/compiler.bin"
env -i PATH= LANG=C "$exe" < examples/hia_bootstrap/agent_response_schema.hepta > "$work/schema.bin"
python3 -B -m unittest tests.test_hia_large
lean formal/HiaLarge.lean
```

The build first verifies the cold manifest and the captured source.
B3 translates the large compiler to G1. Each successor processes the
same raw assembly with a different initial workspace fill. The build
requires G2, G3 and G4 to be byte-identical. G4 produces the independent
executable. It must reproduce both the flat image and its own executable
from source with an empty PATH. The executable does not invoke an external
assembler, linker, optimizer or Python. The initial authoring, bootstrap and
custody steps still use the repository's host tooling.

## Supported programs and exact limits

One implicit buffer entry takes a read buffer and two mutable buffers and
returns u32. Every function must have one scalar result. Calls preserve the
type, effect, alias and ownership checks, including the existing conservative
restrictions on self-calls. Every internal call, including a direct self-call,
uses a fresh frame. Explicit export lists and scalar ELF objects are refused.
The input, output and compiler scratch sizes remain individually capped
at 1 MiB. Payload sizes of the resulting programs depend on their own ABI.

| Table | Capacity | Byte interval in scratch |
|---|---:|---|
| Function | 192 | [4096, 65536) |
| Block | 2432, up to 256 per function | [65536, 415744) |
| Local values | 2048 per function | [415744, 448512) |
| Argument scratch | 16 per list | [448512, 449536) |
| Relocations | 16000 | [449536, 833536) |
| Private call graph | 192 by 192 | [833536, 870400) |
| Reserved graph state | 192 words | [870400, 871936) |
| Incoming block flags | 2432 | [871936, 874368) |

Each 144-byte block has a 32-byte header, six 16-byte arrays for the
SSA identifier halves, type, root, parent and origin, then two 8-byte
edge fields. All later capability, name, keyword, constant and result
storage stays in the existing wide layout. The operation limit is 10240.
Other admission and image-size bounds still apply, so reaching one
maximum does not imply all maxima fit simultaneously.

## Stack contract

The private ABI reserves a budget of 4194304 bytes for active HIA frames.
After saving the public arguments the wrapper initializes edx. Each entry
charges its probed frame plus 16 bytes for the return address and saved rbp.
An unsigned subtraction with a borrow traps with UD2 before frame allocation.
Otherwise the remainder is saved at rbp minus 16, next to the result pointer
at rbp minus 8. The caller reloads its own remainder before every internal
call. Sibling calls reuse the budget. The 80-byte wrapper and up to 16 bytes
from a rejected call are additional. Use a controlled process with stack
headroom for the host, operating system, signals and external operations.
The budget measures active private frames only. It neither guarantees
termination nor limits the number of instructions or heap allocations.

The Lean file proves table arithmetic, separation of private slots and
the budget recurrence on lists of active calls. It assumes the frame
and cost definitions and does not verify emitted instructions, the
operating system, or whole-program safety. Native tests check the actual
cost immediates, the last successful recursive and mutually recursive
depth, and the first rejected depth in a disposable process. Emission
and execution remain distinct observations.
