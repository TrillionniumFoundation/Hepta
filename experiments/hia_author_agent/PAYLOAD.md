# Measure direct output without adding an export

Use this comparison for assembly texts whose existing direct FRAMES
route accepts the bytes without an extra command or adapter. For scalar
ELF objects with explicit exports use [ORDER_COMPARE.md](ORDER_COMPARE.md).
The [input here](payload-example.hia.inc) reads a length, doubles it,
adds one, and writes the low byte. The requested order puts `pair`
before `one`. Both values are available before `total` needs them.

## Run

Start in the Linux x86-64 environment from [MOVE_OPTIONS.md](MOVE_OPTIONS.md)
with the pinned `F` and `HOIST` builds. `ROOT` contains the verified
`586d7e1` Python package. Choose a fresh `PAY` directory.

```bash
set -euo pipefail
bash order_payload.sh "$F" "$PAY"
args=("$ROOT" "$F" "$PAY/order_payload" "$HOIST/hoist")
python3 -IB payload_compare.py "${args[@]}" count pair one \
    <payload-example.hia.inc | cmp - payload-example.json
python3 -IB payload_pair.py "${args[@]}" count pair one <payload-example.hia.inc
python3 -IB qualify_payload.py "${args[@]}" | cmp - payload-controls.json
```

Both commands request an independently checked [source move](HOIST.md).
Each order is reassembled and checked against the whole expected Core
program before measuring output. The direct-output comparison does not
write, link, load or run either product.

| Command | Inputs to the ordinary backend for each order |
| --- | --- |
| `payload_compare.py` | v1, v2 and canonical Core JSON, all required to emit identical bytes |
| `payload_pair.py` | v1 and v2, required to emit identical bytes, with hosted Core validation |

Both assembly forms must describe the same verified Core, including the
exact block and instruction order. One form is the caller's exact text.
The other is rendered from Core. The two-input profile is explicit.
It records `backend_core_submitted=false`, including when the JSON packet
would be larger than the fixed 1 MiB ordinary input budget.

## What the bytes mean

The [native extractor](order_payload.hepta) consumes pinned FRAMES
products as data. It preserves unframed bytes in full. For the fixed
sectionless x86-64 Linux executable envelope it checks the program
header and extracts the part after the first 176 bytes. The hosted
checker independently reconstructs the complete expected envelope and
compares every extracted byte.

`product_bytes` includes any envelope. `payload_bytes` includes all
bytes after the envelope, possibly runtime support and data. It cannot
be interpreted as a single function's instruction count. The
[example](payload-example.json) produced two different 866-byte
executables. Each contains a 690-byte payload.

The [controls](payload-controls.json) exercise both formats, Core
v6 through v9 and v1/v2 source spellings. For 16 source cases the
two-input comparison and the three-input comparison agree on the
complete original and candidate products. The tests also check refusal
of an explicit export on this route and of an unsupported implicit
scalar entry. No product is executed and no speedup is inferred.
