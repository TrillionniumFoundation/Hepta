# Core v9 native call-graph partitioning on Android arm64

The [eight-function HIA planner](../hia_native_partition/partition.hepta)
ran in two fresh processes on a physical arm64-v8a Android API 36 device.
Each run matched the x86-64 planner **byte for byte on all 62 real
inputs**. The 8,209,909 source bytes describe 2,112 functions and
2,104 strongly connected components. Every request prepends one byte
with value 4. Every call receives an 80,000-byte output range and
131,072 bytes of separate workspace. Each run returned 200,888 verified
output bytes for the real sources.

| Input | Source bytes | Output bytes | Run 1 ms | Run 2 ms |
| --- | ---: | ---: | ---: | ---: |
| agent_response_schema | 569,966 | 42,060 | 45.875 | 45.935 |
| mcp_input_diagnostic | 431,184 | 7,905 | 30.361 | 30.269 |
| mcp_service_setup | 328,293 | 6,680 | 24.166 | 24.279 |
| mcp_sdk_request | 318,356 | 6,185 | 24.094 | 24.075 |
| All 62 inputs | 8,209,909 | 200,888 | 617.619 | 617.941 |

The times are sums of per-request monotonic-clock observations including
the integer ABI observer and the planner. File transfer, buffer setup,
reference generation and byte comparison are outside that interval.
These are two functional trials under ordinary Android scheduling.
No throughput comparison or cross-architecture performance claim follows.

## Direct emission

The new explicit entrypoint in `hepta/hia_v9_aarch64.py` revalidates
immutable primitive Core, rejects simultaneous native owner selections
and admits only the listed unsigned scalar, borrowed-buffer, control-flow
and internal call operations. It reuses the existing A64 encoder, private
function ABI, guards, ELF writer and no-replace publisher. Public functions
require explicit borrowed exports. On Android the interface excludes
JNI and activity callback names. The existing general AArch64 v1–v8
entrypoint still rejects both v9 programs, which the driver checks before
each emission.

Word loads and stores compare the full unsigned offset to the length
before subtraction. A second guard requires at least eight remaining
bytes. Only then does the compiler derive the address and emit one
unaligned-capable A64 LDR or STR for ordinary memory. Big-endian words
use REV. Existing byte operations keep their original checks. Live,
correctly sized allocations and exclusive writable ranges remain caller
obligations.

The 79,672-byte planner ELF object contains 78,156 bytes of HIA machine
code, with 29 little-endian word loads and 27 stores. The separate
[word exercise](word.hepta) contributes 1,428 code bytes. Clang compiles
the C observer and the existing observation assembly. The HIA functions
come entirely from direct encoding. The pinned linker binds the two
objects and the observer as a freestanding executable. An independent
check resolves all 20 CALL26 displacements and compares every final
instruction byte. Each process confirms private, readable, executable
and nonwritable mappings and sends back the full 79,584 linked HIA bytes
before and after its calls. The host compares both readbacks with the
reconstructed text. Observer entry checks cover SP alignment, SP
restoration, x18 preservation and the x19 through x29 integer sentinels.

The opt-in API takes an exact target, an admitted program and a new
output filename.

```python
from hepta.hia_v9_aarch64 import ANDROID, emit_v9_object, publish_v9_object

options = dict(program=verified, target=ANDROID,
               foreign_buffer_exports=(("f0", 1048576),))
image = emit_v9_object(**options)
receipt = publish_v9_object(image, output=path, **options)
```

The object API also accepts the existing Linux AArch64 target. The
two ELF encodings were compared for the word exercise. Native hardware
execution in this receipt covers Android only.

## Controls and scope

Each fresh process exercises 64 unaligned input/output offset combinations
using both byte orders and exact end-of-range accesses. Eight controls
exercise ABI extent, null, address wrap and alias rejection, empty input,
and undersized output or workspace. The 62 real requests are followed
by seven chains reaching 256 functions, a multi-cycle graph and eight
refusals. Each response checks full status and return words, unchanged
input and guard bytes around both writable ranges. The host compares
all published bytes with the separately hashed x86 executable. All
real outputs must also match the
[published x86 records](../hia_native_partition/records.json).

Six independent fault processes cover unsigned maximum offsets, short
loads and short stores. The freestanding abort binding exits 87 only
when it observes the expected earlier mark and no partial output write.
This checks the generated trap path and visible write order. A libc
signal delivery test is outside the scope of this binding.

The experiment uses the repository's pinned tools, a unique pre-observed
ADB transport, boot and build binding, shell-v2 exit status, a temporary
private device directory and verified removal. Neither installation nor
a device setting change is needed. The test directly checks native graph
proposals. Python still handles admission, tool orchestration and reference
comparison. The planner accepts the previously selected source corpus.
It supplies no new authority to admit arbitrary assembly. The evidence
covers an explicit hosted object producer and a freestanding process.
Full self-hosting, app delivery and general compiler refinement remain
separate qualifications.

## Replay

The offline audit checks the archived receipt, all 62 reference digests,
framing, ABI observations and code inventory. The optional `--root`
argument also reconstructs the exact historical input requests.

```sh
python3 -IB experiments/hia_v9_arm64/audit.py
python3 -IB experiments/hia_v9_arm64/test_evidence.py
python3 -B -m unittest discover -s tests -p test_hia_v9_aarch64.py -v
```

For physical replay use the compiler implementation at
[c462f37](https://github.com/TrillionniumFoundation/Hepta/commit/c462f377d6c8da77b61e2f1ede73a70ddd1b59a4)
with this profile and both experiment directories added. Keep a separate
clean checkout of that commit for `ROOT`. Use the x86-64 executable
from [planner qualification](../hia_native_partition/README.md) and a
current pre-observed tool/device manifest accepted by
`tools/qualify_hia_android_arm64_scalar.py`. Keep that manifest private.
On the x86-64 Linux host, select a new external output directory.

```sh
python3 -IB experiments/hia_v9_arm64/audit.py --root "$ROOT"
python3 -IB experiments/hia_v9_arm64/qualify.py --root "$ROOT" \
    --reference "$X86_PLANNER" --manifest "$TOOL_DEVICE_MANIFEST" --output "$FRESH"
```

The driver rechecks the historical implementation files against the
Git archive and repeats x86 generation, A64 emission and linkage after
device execution. A fresh receipt has distinct observed timings. The
archived receipt contains digests, statuses and timings. Device identifiers,
source payloads and executable files are excluded.
