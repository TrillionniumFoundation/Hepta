# Edit selected instructions and retain source comments

[local_edit.py](local_edit.py) projects the existing Core batch editor's
verified result onto v1 or v2 source. A request names the function,
block and one output of each instruction. It replaces complete `op`,
`args` or `attrs` fields. No inferred conversions, cleanup or program
execution are involved. The edit may change behavior.

## Try three changes

Use Linux x86-64 and the pinned ordinary FRAMES executable `F` from
[the order study](ORDER_COVERAGE.md). `ROOT` contains the Python
package from [586d7e1](https://github.com/TrillionniumFoundation/Hepta/tree/586d7e1678220e7e73c0de4fb0be21a01cb29757).
Choose a fresh private `LOCAL` directory and run from this directory.

```bash
set -euo pipefail
bash local_edit.sh "$F" "$LOCAL"
args=("$ROOT" "$LOCAL/local_edit")
python3 -IB local_edit.py "${args[@]}" local-example.edits.json \
    --source-sha256 6542123ab2151dbdb4d8211efb00505236eb9270cde43741c919ff27a038c99e \
    < local-example.hia.inc | cmp - local-example.json
```

The [input](local-example.hia.inc) has an abbreviated entry, a short
constant, a short call, unusual spacing and comments. These are the
three affected lines after the [batch](local-example.edits.json).

```text
  one:u32 = const 19     # 初始值
  total:u32  =  int.sub.wrap( y , one )  # x, one
  result:u32 = call carry(y,total)  # carry
```

The [preview](local-example.json) lists five changed tokens in source
order. `site` is the zero-based request index. The same result name in
`carry` is untouched. The comment `# x, one` was deliberately retained.
A reviewer should check whether retained comments still describe the
new behavior.

For another module, pass an array of one to sixteen requests. For
example, this changes the constant alone.

```json
[
  {
    "function": "mix",
    "block": "start",
    "output": "one",
    "changes": {"attrs": {"value": 19}}
  }
]
```

Supply `--source-sha256` to bind the CLI preview to an earlier
snapshot. If omitted, the CLI uses the exact input read from stdin.
Only instructions with a named result can be selected. Two names from
the same multi-result instruction still identify one site. A no-op
request or a repeated instruction rejects the entire batch.

## How the preview is checked

1. The host admits the original and obtains its source map. It calls
   `prepare_batch` and `apply_batch` once for the requested batch.
   The existing edit-query budgets and whole-program checks apply.
   Intermediate changes have no separate admission.
2. For matching operand counts and attribute keys, the projection
   edits only changed opcodes, argument spellings and attribute values.
   An escaped attribute key retains its spelling. When the shape
   changes, the assignment's right-hand side can be rewritten in
   explicit syntax. The result declarations, line prefix, comments,
   blank lines, CRLF or LF and final newline status remain intact.
3. [local_edit.hepta](local_edit.hepta) checks the old text of each
   original byte span and copies the unchanged gaps and replacements.
   Its private packet contains the source length and bytes, then
   records of offset, old length, new length, old bytes and new bytes.
   Integer words are little-endian u64. Each packet and result fits
   in 1 MiB, including metadata. The host independently reconstructs
   all output bytes.
4. The native editor also runs in reverse with offsets in the new text.
   All original bytes must return exactly. A fresh assembly of the
   candidate must match the intended canonical Core byte for byte and
   retain the original assembly version. The output is a reviewable
   preview. This verifies the requested change without proving
   behavioral equivalence.

## Diagnose version and binding mistakes

```bash
sed '1s/hia-asm.v2/hia-asm.v1/' local-example.hia.inc |
    python3 -IB local_diagnose.py "$ROOT" --limit 4
```

[local_diagnose.py](local_diagnose.py) retains the complete original
`diagnose_assembly` result. Read `original.accepted` first. An invalid
input can carry additional notes about incompatible v2 spellings,
duplicate names, mismatched entry parameters, unknown loan origins
or unavailable operands. An instruction can have more than one
offending operand. The supplemental pass uses syntax locations only
when it can reconstruct the syntax tree. It grants no Core admission.

A v1 marker on an otherwise valid v2 program can produce a checked
single-token proposal. The proposed header change must pass full
admission, including any SSA and ownership checks. An independent
name error suppresses the proposal. The original diagnostic remains
unchanged. Byte offsets are zero-based and half-open. Lines and
Unicode character columns start at one. For another page use
`--offset` with `next_offset` and the same input.

## Replay the checks

```bash
python3 -IB qualify_local_edit.py "${args[@]}" | cmp - local-controls.json
python3 -IB local_edit_corpus.py "${args[@]}" --jobs 2 | cmp - local-edit-586d7e1.json
python3 -IB local_surface.py "$ROOT" "$F" "$LOCAL/local_edit" | cmp - local-surface-586d7e1.json
```

If the frozen assembly tree is separate from `ROOT`, add
`--inputs "$INPUTS"` to the last two commands. The default matrix
directory is the sibling `hia_agent_audit`.

- [Controls](local-controls.json) cover 19 previews, nine refused
  batches, 12 diagnostic cases and five valid-source checks. They
  exercise Core v6 through v9, both spellings, comments, escaped JSON,
  duplicate and nonlocal names, a borrowed return and a two-result call.
- [The v2 pass](local-edit-586d7e1.json) considers up to the first
  eight integer or Boolean constants per source and takes the first
  admitted edit. It finds one in 69 of 72 files. The injected v1
  header mistake has a checked correction in all 72.
- [The second pass](local-surface-586d7e1.json) applies and reverses
  all 72 header edits in HIA. It swaps operands in the three remaining
  files, which have no constants. Each changed v2 program agrees with
  its independently edited v1 rendering in Core. Each original and
  changed order for these three files also yields identical output
  across v1, v2 and canonical Core on ordinary FRAMES. All three
  changes alter the product bytes. No product is loaded or timed.
