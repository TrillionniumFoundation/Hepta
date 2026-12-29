# Agent-proposed topological orders

The caller supplies the complete list of zero-based instruction ordinals. This editor never
searches for an order. An agent can trade off stack use, object length, and workload-specific
measurements. It can retain the old object when every candidate loses.

## Reproduce

Run from a Hepta checkout with the FRAMES Linux x86-64 compiler in F. Its expected SHA-256
is `358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db`.

```bash
set -euo pipefail
L=examples/hia_selfhost_capacity/live
python3 -IB "$L/schedule_runs.py" "$F" | cmp - "$L/schedule_runs.json"
T=$(mktemp -d)
python3 -IB - "$L" "$T" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from schedule_runs import reductions,encode
core,ids=reductions("u8",256)
d=Path(sys.argv[2])
(d/"input").write_bytes(core)
(d/"order").write_bytes(encode(ids))
PY
for format in receipt core object; do
    python3 -IB "$L/schedule.py" "$F" --max-stack 0 --order "$T/order" --format "$format" <"$T/input" >"$T/$format"
done
sha256sum "$T/object"
```

The example yields `b1d7bb57cb0bddd41c69c07355d1a9966c8ae9dbb85eaf359d3bc9852538f0aa`.
The CLI never links or calls the returned object. The fixed test driver links with GNU ld
and checks the mapped code before and after executing each pair of objects.

## What is checked

The hosted driver admits one pure v8 SSA block, one result and one through six arguments of
the same unsigned type. Allowed operations are total modular add, subtract, multiply and
bitwise AND, OR, XOR. The 1–8192 operations, return, ABI and names must be retained.
The ordered Core and eight bytes for the count plus eight per ordinal must fit in 1 MiB.

1. HIA parses the original ordered Core and indexes each operation's two prior definitions.
   The editor receives only the count, order and admitted source. It checks the count,
   bounds, uniqueness and availability of both operands. Only a complete permutation
   returns bytes. Its direct input assumes the admitted Core shape.
2. The hosted check builds an independent ordering by names, compares all bytes and
   verifies the resulting Core. A second graph pass renumbers definitions by ordinal.
   Formal parameters keep negative IDs. Inductively, both operands of the next instruction
   have the same bit-vector value as the corresponding old operands. Executing the same
   total operation in the same operand order preserves that value. The mapped return ID
   proves the claim for the exported result under this scalar model.
3. The direct HIA emitter constructs the new ELF. The hosted machine checker decodes it
   against the new trace and checks the requested stack bound. The receipt binds the
   source, schedule, candidate and object. This is a structural check with trusted
   components. It does not prove arbitrary memory accesses or the full ISA.

## Results

[Identical receipts](schedule_runs.json) on Intel Xeon and AMD Ryzen include 184 proposed
orders, 2,944 machine calls and 2,944 interpreter calls per host. No timing is inferred.

| Plan family | Orders | Smaller / same / larger text | Total text bytes before → after | Cases removing all spills |
|---|---:|---:|---:|---:|
| Interleave independent leaves and reductions | 44 | 28 / 16 / 0 | 38,907 → 19,791 | 28 |
| Reverse the same edits | 44 | 0 / 16 / 28 | 19,791 → 38,907 | 0 |
| Seeded legal orders in mixed DAGs | 96 | 52 / 8 / 36 | 84,660 → 82,484 | 0 |

For the 511-operation u8 example above, register demand falls from 257 to 4,
stack from 2,000 bytes to zero and text from 4,894 to 2,387 bytes. Reversal restores
the original bytes. The control set includes duplicate, wrong-length, out-of-range
and forward-reference schedules, reordered subtraction operands, altered operators
and returns, checked arithmetic and insufficient stack budgets.

## Full operation count

Run `python3 -IB "$L/schedule_limit.py" "$F" | cmp - "$L/schedule_limit.json"` for the
8,192-operation u64 reduction. On both hosts the 831,688-byte schedule packet moved 8,188
definitions. The original demand, stack and text were 4,097, 32,720 bytes and 77,769
bytes. The new values were 4, zero bytes and 36,862 bytes. The Xeon run used a compiler
rebuilt from the text seed. Both programs returned the same values for eight input
pairs under both machine execution and interpretation. Four invalid native order
packets returned no output. Hosted admission rejected 8,193 operations.
