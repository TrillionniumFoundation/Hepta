# Calls into the 61 additional Linux x86-64 objects

[The replay](check.py) exercised every recorded export through the real
SysV entry of its previously emitted object. The inputs come from source
tree `13127fddfeb53bae9c595f2df8f5b1cc92237fd9` and the fixed
[product ledger](../hia_x64_additional/products.json). The ledger SHA-256 is
`f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1`.
The 61 source paths produced 58 distinct object digests. The 93
path-and-export pairs contain 66 distinct names.

| Inputs | Paths | Exports | Native calls | Returns | Expected traps |
|---|---:|---:|---:|---:|---:|
| Assembly v2 | 5 | 5 | 58 | 58 | 0 |
| Primitive JSON | 51 | 82 | 749 | 692 | 57 |
| Composite JSON | 5 | 6 | 48 | 48 | 0 |
| Total | 61 | 93 | 855 | 798 | 57 |

[The observations](result.json) include source, original Core, target
Core, object and shared image identities. For each export they also
contain the signature, outcome counts, example calls and a digest of
the ordered calls. The digest consumes one key-sorted compact JSON
record plus LF per observation. It covers arguments, the VM reference,
the native observation and the relevant buffer lengths and hashes.
Two runs agreed on every linked image and call transcript.

## What the comparison means

[Input validation](inputs.py) checks the exact receipt, complete object
set and each source and object digest before linking any image. Filenames
use SHA-256 of the UTF-8 repository path followed by `.o`. Each product
is staged from the checked bytes and separately linked using GNU ld with
undefined symbols forbidden, immediate binding and non-executable stack.
The only recorded imports are `calloc` and `free`. The complete object
and linked image inventories are checked again after the run.

For assembly the reference uses `assemble_program` on the original
bytes. JSON sources go through `verify_program`, including independent
elaboration of the five composite programs. The driver verifies the
target Core identity after applying the ledger's schema selection. For
22 changed Core digests it repeats all 271 affected scalar cases on
the target Core and compares the outcomes to the original. Native calls
always target the supplied object. No reference backend emits a substitute.

The [case matrix](cases.py) includes both Boolean values, zero-argument
calls, wrapping and checked arithmetic, signed and unsigned ranges, CFGs,
copies, overlap, allocation, chain and loan operations. It exercises all
five legacy exports on 38 cases, including 14 calls to
`legacy_checksum_chunk`. Scalar inputs go through `execute_program`.
The native result is compared as a full 64-bit word. All but one export
have at least one normal return. The zero-argument `chain_empty_head`
always attempts to borrow from an empty chain.

For the 70 `update_byte` and 35 `read_byte` invocations, the public
scalar interpreter does not accept externally supplied capabilities.
The repository's `hia_agent_buffers.reference_observation` uses the
same Core VM with independent live roots. A separate byte model checks
the reference result and complete buffer digest. The native child gets
a different mapping with 64-byte canaries on both sides. The parent
compares every byte and both canaries even after a trap. Lengths cover
0 through 1 MiB at eight selected sizes. Indices include the end and
the largest unsigned 64-bit value.

Each call uses a fresh child with core dumps disabled, a two-second CPU
limit, five-second alarm, 8 MiB stack and 384 MiB address-space limit.
The child checks the library hash, resolves its exact export and sends
a marker immediately before entering the call. All 57 interpreter traps
corresponded to SIGILL after the marker. The VM classified 49 bounds,
seven user and one overflow trap. A signal cannot establish which native
instruction or reason caused it. Other signals, timeouts, loader errors,
reference budget exhaustion and unexpected returns fail the comparison.

This checks bounded behavior under the listed inputs and host conditions.
It does not prove correctness for other inputs, identify memory leaks
inside the native implementation or qualify production execution.
The isolated child is only for these pinned, trusted programs.

## Replay

Use Linux x86-64 with the trusted original source checkout `ROOT`,
the additional build's `objects` directory `OBJECTS` and the frozen
ledger [products.json](../hia_x64_additional/products.json) as `LEDGER`. Python 3.12, Debian GNU ld 2.44 and glibc 2.41 were
used. Run without native selection, preload or loader overrides.
Set `PYTHON` to the desired interpreter in the verification environment.

~~~sh
set -eu
d=experiments/hia_additional_calls
base=$(mktemp -d)
export TMPDIR="$base"
"$PYTHON" -IB "$d/controls.py" "$ROOT" "$LEDGER" "$OBJECTS"
"$PYTHON" -IB "$d/check.py" "$ROOT" "$LEDGER" "$OBJECTS" > "$base/replayed.json"
cmp "$base/replayed.json" "$d/result.json"
~~~

[The six controls](controls.py) edit private copies of the receipt,
source or object inventory. They require refusal before linking for a
changed ledger, changed source, equal-size object change, truncation,
wrong filename and extra object. The modified copies are never executed.
