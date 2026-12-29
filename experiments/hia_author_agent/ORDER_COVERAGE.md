# Assembly order coverage on the frozen text corpus

The [inventory](order-coverage-586d7e1.json) covers the 555 assembly
texts at [586d7e1](https://github.com/TrillionniumFoundation/Hepta/tree/586d7e1678220e7e73c0de4fb0be21a01cb29757).
There are 483 v1 texts and 72 v2 texts. The 56 JSON files are outside
this source-editing experiment.

| Existing route | Sources | Original products | Sources with a move | Sources without one | Compared candidate products |
| --- | ---: | ---: | ---: | ---: | ---: |
| Explicit scalar exports | 15 | 15 | 6 | 9 | 49 |
| Command prefixes or adapters | 20 | 29 | 19 | 1 | 28 |
| Direct unexported | 520 | 520 | 517 | 3 | 517 |
| Total | 555 | 564 | 542 | 13 | 594 |

The [scalar study](ORDER_COMPARE.md) compares all eligible destinations
in its small exported subset. The other two groups take one move per
eligible source, preferring the largest number of crossed instructions,
then a nonconstant result, then the first in source order. A single
move can affect multiple products when the source supports more than
one command. Every original product must match the frozen matrix.
A source without an allowed move retains its original measurement.

For each move the [native position query](MOVE_OPTIONS.md) and the
[checked edit](HOIST.md) must match the hosted interpretation of Core.
The check reassembles the proposed text, verifies the exact instruction
permutation and independently restores the old Core. None of these
measurements load or run the submitted modules or their products.

## Direct products

**The 1 MiB cutoff in the earlier comparison is a tool limit.** This
corrects the backend wording in [PAYLOAD.md](PAYLOAD.md). The ordinary
FRAMES executable can read larger canonical Core packets. Its executable
outputs can have a smaller input limit of their own.

- The [first pass](payload-586d7e1.json) covers 503 direct sources and
  500 moves under the original tool's limit. That tool stops before
  submitting a larger representation.
- The [assembly-pair check](payload-overflow-586d7e1.json) identifies
  the remaining 17 sources. It verifies both assembly forms on ordinary
  FRAMES and checks Core in the host.
- The [extended comparison](payload-extended-586d7e1.json) sends all
  three forms for those same 17 originals and 17 candidates to the
  same ordinary FRAMES executable. It compares complete output bytes
  per order. There are 102 direct compiler calls and no compiler switch.
  [payload_extended.py](payload_extended.py) keeps the old comparison
  for small packets. It allows up to 8 MiB for generated Core while
  preserving the 1 MiB assembly packet limit. A size check alone
  cannot establish acceptance for other inputs.

This accounts for 520 originals and 517 proposed orders, with three
matching ordinary inputs per order. In the 517 comparisons, 470 payloads
changed bytes. Four became 14 bytes shorter, nine became seven bytes
shorter, 496 retained their length and eight grew by seven bytes.
The measured payload includes support code and data. A smaller payload
does not establish a speedup.

## Why a second compiler can give a different answer

The [separate wide experiment](payload-wide-586d7e1.json) sends only
the large Core packets to `second/wide`. Its ordinary small-packet
control uses the original compiler. The recorded `ordinary_threshold`
is the experiment's routing rule. The [startup check](payload-startup-586d7e1.json)
then submits each of the 34 large Core packets to both compilers.

Both compilers accept all 34. The 16 unframed outputs from eight
sources are byte-identical across compilers. All 18 sectionless ELF
outputs from nine sources differ by exactly 12 bytes. The checker
matches nine instruction prefixes and their little-endian operands in
the entry code, then compares every byte, including the entire suffix
from file offset 433. No other offsets differ.

| Layout emitted on the large path | Ordinary | Wide |
| --- | ---: | ---: |
| Mapping | 3 MiB | 32 MiB |
| Input | 1 MiB | 8 MiB |
| Output | 1 MiB | 8 MiB |
| Work | 1 MiB | 16 MiB |

These are observable resource limits. The different ELF files must
remain distinct. Both compiler executables themselves use the larger
layout. The controls also exercise the original `choose_size` boundary
with compact sources. At 192 functions the two compilers and three
spellings agree. At 193 functions v1 and v2 agree within each compiler,
and the compiler outputs exhibit the same 12 differing bytes.
On this pinned revision both compact canonical packets at 193 functions
return status 2. This result is specific to these compiler identities.

## Prefixed products

The [route replay](routed-orders-586d7e1.json) covers ten borrowed
sources, two adapters, five explicit export commands and three HBR1
sources. It preserves the frozen prefix and any adapter suffix, then
repeats the raw refusal for all 39 source orders. The
[borrowed reader](order_borrowed.hepta) and hosted ELF reader must
agree on each six-section object's code. Twenty-one of 28 compared
products changed code bytes, all with unchanged code length.

There are 57 routed product orders. The three inputs agree for 45.
For the other 12, the existing HBR1 `F` and `O` commands accept the
original v1 form and reject v2 and Core with status 2, for each
original and candidate. Those refusals remain visible. The six successful
flat images match the corresponding object code sections in length and
digest.

## Reproduce

Use the Linux x86-64 setup from [ORDER_COMPARE.md](ORDER_COMPARE.md)
and [PAYLOAD.md](PAYLOAD.md), including `ROOT`, `F`, `METER`,
`PAY`, `HOIST` and `MOVES`. Set `WIDE` to the pinned FRAMES
`second/wide` executable. Choose a fresh private `BORROW` directory.
Run these commands in this directory. If the frozen text tree is
separate from `ROOT`, add `--inputs "$INPUTS"` to `common`. The
matrix files live in the sibling `hia_agent_audit` directory.

```bash
set -euo pipefail
bash order_borrowed.sh "$F" "$BORROW"
base=("$ROOT" "$F" "$PAY/order_payload" "$HOIST/hoist" "$MOVES/moves")
both=("$ROOT" "$F" "$WIDE" "$PAY/order_payload" "$HOIST/hoist" "$MOVES/moves")
common=(--jobs 2)
python3 -IB routed_orders.py "$ROOT" "$F" "$METER/order_metrics" \
    "$HOIST/hoist" "$MOVES/moves" "$PAY/order_payload" "$BORROW/order_borrowed" \
    "${common[@]}" | cmp - routed-orders-586d7e1.json
python3 -IB payload_corpus.py "${base[@]}" "${common[@]}" | cmp - payload-586d7e1.json
python3 -IB payload_overflow.py "${base[@]}" "${common[@]}" | cmp - payload-overflow-586d7e1.json
python3 -IB payload_wide.py "${both[@]}" "${common[@]}" \
    --overflow-receipt payload-overflow-586d7e1.json | cmp - payload-wide-586d7e1.json
python3 -IB payload_startup.py "${both[@]}" "${common[@]}" | cmp - payload-startup-586d7e1.json
python3 -IB qualify_extended.py "${base[@]}" "${common[@]}" | cmp - payload-extended-586d7e1.json
python3 -IB order_coverage.py | cmp - order-coverage-586d7e1.json
```

The last command checks the matrix, receipt identities, driver hashes
and disjoint counts. It reads saved evidence. Use the preceding
commands to regenerate results.

To compare a single large module, use the `function`, `moving` and
`before` fields in [the extended receipt](payload-extended-586d7e1.json).

```bash
python3 -IB payload_extended.py "$ROOT" "$F" "$PAY/order_payload" \
    "$HOIST/hoist" "$FUNCTION" "$MOVING" "$BEFORE" <"$SOURCE"
```
