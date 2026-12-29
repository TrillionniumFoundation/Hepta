# Reversible HIA v2 spelling previews

[compact_v2.hia.inc](compact_v2.hia.inc) implements a native line scanner
and source writer. Its input contract is **one already admitted primitive
v1 or v2 source**. It emits a proposed v2 spelling without an external
assembler, JSON document or Python formatter. Use [compact_v2.py](compact_v2.py)
for checked previews. Raw operator output alone cannot establish validity.

| Original spelling | Proposed spelling | Conditions |
| --- | --- | --- |
| `hia-asm.v1` | `hia-asm.v2` | Preserve the Core schema and module name |
| `block start(x:u8,y:u8)` | `block start(*)` | Match the explicitly named entry, including a later entry block, and a nonempty repeated list |
| `const() {"value":5}` | `const 5` | A compact JSON member with one admitted scalar atom |
| `call( x,y ) {"function":"plus"}` | `call plus( x,y )` | Compact JSON and an unescaped identifier. Keep the argument spelling |

The scanner carries the entry name across blocks, distinguishes assignment
lines from declarations and preserves suffixes and comments. Existing
short forms, zero-parameter empty lists, other blocks, effects, loan
origins and irregular JSON spellings outside this subset stay explicit
or unchanged. The output has at most as many bytes as the input. No new
syntax, implicit operation or optimizer is involved.

The Python check admits the original first. A separate host projection
uses the v1/v2 grammar and compares the proposed edit ranges and every
intervening byte. It admits the proposed program independently, requires
the complete canonical Core bytes to match and calls the HIA operator
again to check idempotence. The recorded inverse consists of ordered
`[start, end, original_text]` entries. Offsets are half-open UTF-8 byte
ranges in the proposed text. Recovery checks both source digests and
repeats the complete forward projection, including the inverse records.
Keep that receipt for restoration. No command applies an edit to a file.

## Reproduce

Use a trusted Linux x86-64 host, the ordinary reviewed FRAMES executable
`F` with SHA-256 `358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db`,
a fresh directory name `OUT` and the [586d7e1 Hepta checkout](https://github.com/TrillionniumFoundation/Hepta/tree/586d7e1678220e7e73c0de4fb0be21a01cb29757)
as `ROOT`. Run from this author directory with `HEPTA_*` overrides unset.

```bash
set -euo pipefail
bash compact_v2.sh "$F" "$OUT"
C="$OUT/compact_v2"
python3 -IB compact_v2.py "$ROOT" "$C" <compact-example.hia.inc |
    cmp - compact-example.json
python3 -IB compact_v2.py "$ROOT" "$C" --restore <compact-example.json |
    cmp - compact-example.hia.inc
python3 -IB qualify_compact.py "$ROOT" "$C" "$F" | cmp - compact-controls.json
python3 -IB compact_v2_corpus.py "$ROOT" "$C" "$F" --jobs 4 |
    cmp - compact-v2-586d7e1.json
```

The build checks the compiler, source components, assembled operator and
its fixed point on its own source. The corpus command reads the pinned
`../hia_agent_audit` inventory. If the frozen text and Python roots are
separate, add `--inputs "$INPUTS"`. The command accepts `--references`
for a separate copy of the audit inventory.

[The 42 controls](compact-controls.json) include all four Core versions,
both spellings, LF and CRLF, optional final LF, a noninitial entry,
multiple results, a loan, boolean and signed literals, escaped names,
comments and branch targets. The controls include 33 direct pairs with
byte-identical original and revised products and ten refused requests.

## Results and route restrictions

[The frozen replay](compact-v2-586d7e1.json) covers all 555 assembly texts
at the pinned revision. It excludes the 56 JSON inputs. Both machines
produced the same receipt. For all 555 sources, Core was identical,
the exact inverse succeeded and a second pass made no change.

| Measure | All Core-checked proposals | Keep every original product route |
| --- | ---: | ---: |
| Changed sources | 485 | 482 |
| Source bytes from 66,478,109 | 56,994,198 | 57,112,660 |
| Saved source bytes | 9,483,911 | 9,365,449 |
| Header edits | 483 | 480 |
| Entry lists | 13,026 | 12,830 |
| Constants | 471,040 | 463,654 |
| Calls | 235,100 | 233,388 |
| Total edits | 719,649 | 710,352 |

The six existing HBR1 `F` and `O` requests for `mcp_input_diagnostic`,
`mcp_sdk_request` and `mcp_service_setup` decline v2 with status 2.
The route-preserving decision keeps those three original sources.
The remaining 558 v2 products and the six retained v1 products match
their pinned reference digests. All 20 original raw refusals persist.
No adapter was added. Compiler work totals 590 calls plus 1,110 invocations
of the native source operator. These results measure source size. They
do not measure runtime speed or prove backend equivalence. No submitted
product was loaded, executed or written.
