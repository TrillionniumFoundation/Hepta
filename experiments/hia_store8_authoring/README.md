# Writing consecutive byte stores

Three HIA instruction encoders repeat the same pair of operations for each
output byte. This experiment lets an author write the destination and
starting offset once. Each offset keeps its own explicit SSA name.

```text
  @store8 out[1:usize,3] first=a,second=b,last=a
```

The [example](example.txt) returns the last offset. Expansion produces these
ordinary [v2 assembly](../../docs/HIA_AGENT_ASSEMBLY.md) instructions.

```text
  first:usize = const 1
  _ = buffer.store(out,first,a)
  second:usize = const 2
  _ = buffer.store(out,second,b)
  last:usize = const 3
  _ = buffer.store(out,last,a)
```

The writes execute individually in source order. With a three-byte buffer,
offsets 1 and 2 are written before offset 3 traps. The expansion never
inserts a capacity test or merges bytes into a word. The existing Core
checker validates operand types, effects, ownership and SSA scope.

## Trying it

Use Python 3.11 or newer from the checkout root. The first three commands
show the item map, expanded v2 and canonical v1.

```sh
d=experiments/hia_store8_authoring
python -I -B "$d/store8.py" "$d/example.txt"
python -I -B "$d/store8.py" "$d/example.txt" --emit v2
python -I -B "$d/store8.py" "$d/example.txt" --emit v1
python -I -B "$d/test_store8.py" -v
python -I -B "$d/test_store8.py" --measure | cmp - "$d/sizes.json"
```

For a real encoder, compare the candidate with a separately pinned source.

```sh
set -eu
d=experiments/hia_store8_authoring
src=examples/hia_bootstrap/pair_select8.hepta
work=$(mktemp -d)
python -I -B "$d/test_store8.py" --draft "$src" > "$work/draft.txt"
python -I -B "$d/store8.py" "$work/draft.txt" --reference "$src" --emit v1 > "$work/canonical.txt"
cmp "$src" "$work/canonical.txt"
```

Use a trusted checkout and regular local files. The authoring header
`hia-store8.v1` must start the first line, followed by a space, Core schema
and module as in v2. Only this standalone Python tool reads that header.
The public parser, native frontend and Agent import formats are unchanged.

## What is checked

Each directive occupies one line. Write an explicit unsigned decimal
`usize` base and decimal count from 1 through 256, with no leading zeroes.
The count must match the comma-separated list of `offset=value` items.
Use ASCII identifiers without spaces inside brackets or the list.
Leading indentation and a trailing hash comment are allowed. The last
offset must fit in 64 bits. Input and expanded assembly obey the existing
byte and line limits.

The tool validates expanded v2 and rendered v1 through the existing parser
and compares canonical Core bytes. With `--reference` it also checks the
reference's complete Core bytes before printing anything to stdout.
Without a reference the report leaves `reference_core_equal` null.
A valid change of offset or byte order changes program meaning and can
pass ordinary type checking. Supply an independent reference when
transcribing existing code.

Each reported item maps the zero-based, half-open UTF-8 byte range of
`offset=value` to both instructions' structural Core paths and one-based
expanded and canonical lines. Errors located on generated lines identify
the originating item. Other parser diagnostics retain their expanded
source context. This is a partial map for author review.

## Measured scope

The [replay](test_store8.py) starts with the three source hashes recorded
in [sizes.json](sizes.json). Its ordinary v2 comparison already uses
entry parameter copying and short constants. The experimental drafts
group up to eight stores per line. In each case expansion must reproduce
the entire ordinary v2 text, the pinned canonical v1 text and the Core
bytes exactly.

| Encoder | Stores | Ordinary v2 bytes | Draft bytes | Ordinary v2 lines | Draft lines |
| --- | ---: | ---: | ---: | ---: | ---: |
| x86-64 short | 8 | 2576 | 2244 | 82 | 67 |
| AArch64 | 12 | 2750 | 2259 | 89 | 67 |
| x86-64 original | 32 | 4187 | 2808 | 140 | 80 |

The tests also inspect six VM executions of the example, including partial
writes before traps. They check altered order, malformed lists, limits,
missing effects, bad operand types and source spans across CRLF and UTF-8.
The measurements concern authoring size on these examples. Agent error
rates, generated code performance and native parser support remain open.
