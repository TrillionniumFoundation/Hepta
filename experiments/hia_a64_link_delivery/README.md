# From device-built encoders to scalar execution on Android ARM64

One physical API 36 session compiled and delivered the four original
[encoder programs](../hia_a64_tool_delivery/README.md), consumed their
eleven object files on the same phone and ran all **868 original scalar
cases** twice. The audited and plain commands returned identical bytes
and exit 0 for every batch. The host sent source and test data. It
supplied no ELF file, precompiled observer, target function body or
linked executable.

| Workload | Programs | Cases per pass |
| --- | ---: | ---: |
| Add, multiply and subtract over every u8 input | 3 | 768 |
| Same three results at u32 and u64 boundaries | 6 | 90 |
| Six u64 arguments | 1 | 9 |
| No arguments and a 64-bit constant | 1 | 1 |

## Linking and observations

The [plan](link_plan.py) adds one operation after each successful
object-container command. It strips the eight-byte length field and
keeps the actual ELF64 ET_REL result. Each object digest must match
the previously verified encoder corpus before linking.

The phone compiler builds a HIA caller and a [specialized HIA linker](author_link.py)
from source. The caller contains a single direct call to a reserved
476-byte final function. The linker checks the full caller and object
hashes, ELF header, section bounds, executable text and empty relocation
section. It emits six argument loads followed by the original scalar
function bytes, then zero-fills the unused area. This format only
accepts the eleven approved relocation-free function bodies. It keeps
the caller's existing entry point, code extent and memory permissions.
It does not implement general ELF symbol resolution or arbitrary
relocations.

HIA's internal calling convention passes the address of six 16-byte
argument cells in x0. The public integer functions expect x0 through
x5. The bridge loads the low 64 bits of each cell in reverse order,
preserving the base register until the final load. An initial device
trial without this bridge stopped at a checksum check with status
211. That check did not identify the exact event. Both binding
recheck and cleanup succeeded. The final run checks the call site
and original argument loads and assigns separate failure codes to
each observation.

Every linked executable is checked against an independent complete
image before the phone launches it. Each invocation reads up to 256
six-word rows and returns eight bytes per result. The [physical record](result/phone/results.json)
binds the complete resident function text, the direct byte-count
return, the audited command output and the plain command output.
Short input, an unknown object identifier, swapped objects, a damaged
caller, a truncated object and a partial argument row were refused.

The [Linux comparison](link_linux.py) replays the producer queue and
reconstructs the full physical byte streams. A native HIA linker on
Linux x86-64 independently reproduces all eleven ARM64 images. Separate
native HIA integer comparators are generated from the original verified
Core operations. They consume the same six-word rows. Their complete
output vectors must match the actual phone files. The [offline oracle](vectors.py)
also evaluates the integer expressions independently. Invalid inputs
used the platform-specific error exits 75 on Android and 2 on Linux
with empty stdout in both cases.

The [trace](result/phone/trace.json) counted one Python entry, 60 Git
reads and 71 ADB calls. The 96 suite inputs totaled 1,167,170 bytes.
The boot and workload streams reconstructed to 2,948,143 and
70,941,370 bytes. The binding was rechecked and the private phone
tree removed.
This scope covers finite shell execution with a reviewed catalog.
It makes no claim of system installation, application packaging, a
general linker, iOS execution or process-independent crash durability.

## Reproduction

Run the offline checks from this directory. The tests reject 250
mutations of the retained evidence.

```sh
python3 -ISB check_link.py
python3 -ISB test_link.py
```

Use the [producer trial's isolated export](../hia_a64_tool_delivery/README.md#replay)
and variables on Linux x86-64. The replay needs no connected device.

```bash
set -euo pipefail
umask 077
cp -R "$PROJECT/experiments/hia_a64_link_delivery" "$S/experiments/"
cd "$S/experiments/hia_a64_link_delivery"
python3 -IB replay_link.py "$ROOT" "$M3"
```

For a new physical session provide the private reviewed seed, the
authorized phone's current boot manifest and fresh output paths.

```bash
python3 -IB trace_link.py --root "$ROOT" --manifest "$MANIFEST" --output "$OUT/link-phone"
python3 -IB link_linux.py --root "$ROOT" --compiler "$M3" --phone "$OUT/seed" --device "$OUT/link-phone" --out "$OUT/link-linux"
```
