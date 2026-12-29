# Preview a same-block instruction move

Choose one later instruction by its SSA result and place it immediately
before an earlier one in the same block. The native HIA program takes
only the three names and the original assembly. It resolves symbols,
checks the entire crossed interval and returns a candidate as text.
A [separate checker](hoist.py) reconstructs the requested order directly
from admitted Core. This experiment makes no scheduling decision for
the agent and never writes the source file.

## Try a move

Start with the Linux x86-64 setup in [SLICE.md](SLICE.md). `F` is the
pinned FRAMES compiler, `SLICE` contains the trusted `slice.hepta` build,
and `ROOT` is the Hepta checkout at `586d7e1`. Pick a fresh private
directory `HOIST` and run these commands here.

```bash
set -euo pipefail
bash hoist.sh "$F" "$SLICE" "$HOIST"
python3 -IB hoist.py "$ROOT" "$HOIST/hoist" mix independent sum \
    <hoist-example.hia.inc | cmp - hoist-example.json
```

In the [input](hoist-example.hia.inc), `sum` uses `x,y` and `doubled`
uses `sum` twice. `independent` needs only `x,y`. In the
[preview](hoist-example.json), `independent` moves from op 2 to op 0,
before both additions. `doubled` stays after `sum`. Asking for
`mix doubled sum` instead would place a use before its definition and
returns `input_not_available`.

The native command alone expects admitted input. Its wire format is
`hoist FUNCTION MOVING BEFORE` followed by LF and one complete v1 or
v2 module. For example, this prints the candidate without a JSON report.

```bash
{ printf 'hoist mix independent sum\n'; cat hoist-example.hia.inc; } |
    env -i PATH= "$HOIST/hoist"
```

Use the checked CLI above for authoring. A native refusal exits with
status 2 and no candidate. The HIA syntax reader and resolver do not
replace whole-program admission.

## What is checked

1. Both names denote primary instruction results in the same function
   and block. The moving instruction starts strictly later than the anchor.
2. The entire inclusive interval consists of single-result scalar
   instructions from the set below. A call, checked arithmetic, cast,
   memory or ownership operation, or any other opcode stops the move.
   The checker additionally consults the pinned opcode catalog for
   effects, guards, traps and resource transitions.
3. All input definitions of the moving instruction precede the anchor.
   The [native implementation](hoist.hia.inc) checks resolved position
   pointers. The hosted rule independently checks typed SSA names and
   the set of crossed definitions.
4. Each physical instruction group contains its inline comment, original
   indentation, LF or CRLF, and consecutive preceding `#` lines indented
   with ASCII spaces or tabs. A blank line separates groups and blocks
   a move across it. An instruction with zero outputs cannot disappear
   between two groups. The result must equal exactly one rotation of
   the original bytes, with an exact inverse.
5. The checker moves one `ops` entry in the original Core, verifies the
   resulting whole program and compares its canonical bytes with the
   newly assembled candidate. It reverses that permutation on the
   reassembly, verifies again and checks equality with the original Core.

| Class | Allowed operations |
| --- | --- |
| Literals and selection | `const`, `select` |
| Modular arithmetic | `int.add.wrap`, `int.sub.wrap`, `int.mul.wrap` |
| Bits | `bit.and`, `bit.or`, `bit.xor`, `bit.not` |
| Comparisons | `compare.eq`, `compare.ne`, `compare.lt`, `compare.le`, `compare.gt`, `compare.ge` |
| Booleans | `bool.not`, `bool.and`, `bool.or` |

For admitted SSA, an earlier instruction cannot read the later result.
Every input the later result reads remains defined at the insertion
point. For the allowed total scalar operations, swapping past each of
the intervening instructions preserves the computed values. All other
instructions retain their relative order. The check concerns one
local permutation. It does not certify execution traces, timing, a target
backend, or the correctness of the verifier itself.

The report uses zero-based op indices and half-open UTF-8 byte ranges.
`original_lines` is inclusive, one-based and includes attached comments.
`interval_sha256` commits to the original ordered tuples of op index,
result name, opcode and group byte endpoints. The command and module
share a 1 MiB and 16,384-line budget. The inherited resolver admits
at most 61,438 retained positions and 63 return slots.

## Replay the checks

```bash
python3 -IB qualify_hoist.py "$ROOT" "$HOIST/hoist" | cmp - hoist-controls.json
python3 -IB hoist_products.py "$ROOT" "$F" "$HOIST/hoist" | cmp - hoist-products.json
python3 -IB hoist_corpus.py "$ROOT" "$HOIST/hoist" --jobs 3 | cmp - hoist-586d7e1.json
```

The [controls](hoist-controls.json) include 69 accepted and 68 refused
moves. On a fixed eight-instruction graph the driver checks all 28
earlier destinations in both spellings. Nine moves are admissible.
Three other well-typed Core programs also fail the requested-order
comparison. The native program can preview a change to its own HIA
source. The build checks that candidate's exact bytes.

The [product comparison](hoist-products.json) uses two fixed exported
fixtures and Core v6 through v9. All 84 programs produced byte-identical
x86-64 ELF objects through v1, v2 and canonical Core input, for 252
compiler invocations. In the 76 reordered variants the `.text` bytes
changed in 72. Four shrank by seven bytes, 68 kept their original size
and four grew by seven bytes. The v9 `mix` example went from 216 to
209 bytes. No object was loaded or executed. These counts do not
measure runtime performance.

The [corpus check](hoist-586d7e1.json) covers 483 v1 and 72 v2
assembly texts. The 56 JSON documents in the same inventory have no
assembly spelling to move. On each block the hosted sweep keeps the
start of the current eligible run. The earliest legal destination is the
later of that start and one past the latest operand definition. Every
intervening destination is also legal under the rule.

The hosted count was 801,920 destinations for 166,037 movable results
in 542 modules. For each eligible module the test selected one longest
move, preferring a nonconstant on ties. All 542 native previews matched
the exact source rotation and independent Core checks. Together they
crossed 9,750 instructions, with 840 in the longest move. Of these
previews 501 moved constants. In 541 modules the driver also selected
one actual dependency violation and checked that both implementations
refused it. Thirteen modules had no eligible move. The larger count
reflects host-enumerated opportunities. Each eligible module contributed
one native preview.
