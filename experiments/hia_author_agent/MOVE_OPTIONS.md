# List the legal positions before choosing an instruction move

The [same-block preview](HOIST.md) answers one three-name request at a
time. The HIA program here scans a complete assembly text once and
reports an interval for every physical result. An agent can inspect
the alternatives before proposing a specific order.

## Run

Use the trusted Linux x86-64 build in [HOIST.md](HOIST.md). Choose a
fresh `MOVES` directory.

```bash
set -euo pipefail
bash moves.sh "$F" "$HOIST" "$MOVES"
python3 -IB moves.py "$ROOT" "$MOVES/moves" --function mix --value independent \
    <hoist-example.hia.inc | cmp - moves-example.json
python3 -IB moves.py "$ROOT" "$MOVES/moves" --all <hoist-example.hia.inc
```

The [example](moves-example.json) reports two earlier destinations
for `independent`. It can move before `sum` or before `doubled`.
`doubled` cannot move earlier because it reads `sum`. Run `moves.py`
without filters for only the movable results. Use `--all` to inspect
the full table, or pass `--function` and `--value` together to expand
one interval into destination names. Feed one choice back to the
checked preview, for example with the following command.

```bash
python3 -IB hoist.py "$ROOT" "$HOIST/hoist" mix independent doubled <hoist-example.hia.inc
```

The example changes the source text in the response only. A position
is an option under a local scalar rule. The list has no cost estimates
or performance ranking.

## Why a single interval is enough

The same opcode, physical line and grouping rules as [HOIST.md](HOIST.md)
apply. Moving a result earlier crosses a contiguous suffix of the
instructions already encountered in the block. The suffix can contain
only allowed scalar instructions. It must end before crossing the first
definition used by the moving instruction, looking backward. This leaves
the latest legal destination immediately before its preceding operation
and the earliest legal one at the later of two boundaries.

* The start of its contiguous run of eligible instructions.
* The position immediately after the latest argument definition.

The [native code](moves.hia.inc) consumes the resolver's direct operand
links, recording the output slot after each prior definition. It computes
the lower bound directly. The [hosted check](moves.py) walks backward in
the admitted Core until the first crossed definition that supplies an
operand. The complete result tables must agree byte for byte. No movement
occurs during this query.

`prior` counts earlier operations in the contiguous run. `count` counts
the destinations that remain after accounting for dependencies.
`blocked_by` is the crossed input that limits the run, when present.
With a positive count, `first` through `last` are inclusive zero-based
op indices. `earliest` and `latest` name their results.
`allowed` describes the instruction itself. It can be true while
`count` is zero.

## Native wire

On admitted assembly the native input is `moves` followed by LF and the
complete module. Its output starts with `HIAMOV1` and LF. One
little-endian 64-bit word follows per instruction result in source order,
including every output of a multi-result instruction. The format is
bounded by the inherited 61,438 position budget. The packet shares
the 1 MiB, 16,384-line and 63 return slot limits with the preview tool.

| Bits | Meaning |
| --- | --- |
| 0–19 | Start of the result name in the original source in UTF-8 bytes |
| 20–29 | Result name byte length |
| 30–45 | Number of earlier legal destinations |
| 46–61 | Number of earlier operations in the contiguous run |
| 62 | Allowed scalar instruction |
| 63 | Reserved zero |

For a count `d` at result record `i`, the target records are
`i - d` through `i - 1`. This works because every operation inside
an eligible run has exactly one result. A noneligible operation with
zero physical results still separates runs by its source line.

## Checks

```bash
python3 -IB qualify_moves.py "$ROOT" "$MOVES/moves" "$HOIST/hoist" | cmp - moves-controls.json
python3 -IB moves_corpus.py "$ROOT" "$MOVES/moves" --jobs 3 | cmp - moves-586d7e1.json
```

The [controls](moves-controls.json) cover 28 cases including empty,
multi-result, cross-block, comment, CRLF, blank-line and effect
examples. For 480 ordered pairs the driver also asked the actual native
editor. The 374 listed pairs produced checked previews. All 106 unlisted
pairs were refused. The native query on its own assembly produced
3,821 result records and 2,443 destinations.

The [frozen corpus](moves-586d7e1.json) contains 483 v1 and 72 v2
assembly texts. The run compared all 1,175,063 output records,
then expanded and checked the names, scope and order of all 801,920
destinations across 166,037 movable results. There were 157,157
movable constants and 8,880 other movable results. The longest
interval had 840 destinations. The [earlier preview study](hoist-586d7e1.json)
checked one actual source permutation per eligible module. The new
study checks the full set of options. No corpus program was executed.
