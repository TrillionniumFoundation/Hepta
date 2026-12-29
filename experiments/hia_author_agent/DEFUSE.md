# Trace a typed HIA definition and its uses before renaming

Start with the [declaration list](BINDINGS.md), select a function and
a value, then query their physical occurrences in the original text.
The same two names work with the [rename editor](RENAME_DIRECT.md).
The native command itself runs without Python. A separate Python
comparison walks admitted Core and checks every field of its answer.

## Build and try it

From this directory use a Linux x86-64 machine and the trusted `ROOT`,
`F`, `EDITOR` and `BINDINGS` paths from the two builds above. `BINDINGS`
means the `bindings` executable. Choose a fresh private directory `OUT`.

```bash
set -euo pipefail
bash defuse.sh "$ROOT" "$F" "$EDITOR" "$BINDINGS" "$OUT"
{ printf 'uses usages source\n'; cat "$OUT/defuse.hepta"; } | "$OUT/defuse"
```

The build queries a parameter of the generated HIA tool, renames it,
queries again and compares the inverse edit with the original source.
Compiling the renamed tool produces the same 330,349-byte executable.
For the query above the answer contains three rows. A subset of columns
is shown here.

| Kind | Site | Type | Block | Opcode | Line | Token bytes |
| --- | --- | --- | --- | --- | ---: | --- |
| def | formal | readbuf | begin | fn | 6 | [278, 284) |
| use | arg | readbuf | begin | buffer.len | 9 | [435, 441) |
| use | then | readbuf | begin | branch | 11 | [506, 512) |

Supply one ASCII line `uses FUNCTION NAME` terminated by LF and then the
exact UTF-8 bytes of an already admitted primitive v1 or v2 module.
Read TSV on standard output. A missing binding or syntax refusal yields
exit status 2 and no partial table. This command reads its input and
never compiles or runs the supplied module.

## Read the table

* `kind` is `def` for the single logical definition, `echo` for its
  repeated explicit entry spelling, `use` for an operand or `loan` for
  a named returned-loan contract. The short entry `(*)` has no physical
  name. A null contract has no binding.
* `site` distinguishes `formal`, `block`, `result`, `arg`, `return`, `jump`,
  `then`, `else`, `cond` and `origin`. Repeated operands on the same
  instruction and arguments on different branch arms remain separate.
  Labels, target blocks, callee names and comments never select a value.
* `function` and `name` identify the binding. `type` comes from its explicit
  declaration. `block` is the containing block, or the declared entry block
  for the signature and its return contract. `opcode` is the instruction
  mnemonic, terminator, `fn` or `block`.
* `op` is the zero-based ordinary instruction index within its block,
  with `-` elsewhere. `item` is the zero-based parameter, output, operand,
  return value, edge argument or contract slot. A condition uses zero.
* `line` starts at one. `start` and `end` are zero-based half-open bytes
  of the exact token in the module, excluding the query line. An escaped
  contract string retains its physical escape sequence without quotes.
  `line_start` and `line_end` include indentation and comments and exclude
  CRLF or LF. Use the original source for byte recovery.

## How the check works

[defuse.sh](defuse.sh) combines the existing pinned HIA parser, its
128-byte position writer, selected helpers from the two earlier tools
and [defuse.hia.inc](defuse.hia.inc). It adds a source argument at the 20
position callbacks and substitutes empty JSON sinks. Only matching value
definitions, operands and named loan origins enter the record area.
The generated tool has a 1 MiB input limit including the query, space for
7,680 matched positions, and a separate 1 MiB output buffer. Each row
requires at least 768 bytes remaining before emission. Reaching the
budget refuses the complete query.

Use hosted admission before interpreting results. The standalone syntax
pass cannot establish unique functions, valid operands, types or effects.
[defuse.py](defuse.py) visits each role in admitted Core, joins it to
the hosted source map by structural path, accounts for virtual entry
parameters, and compares with every native row in order. A separate
check replaces precisely those spans and compares all resulting bytes
with the direct editor. A JSON escape can become ordinary ASCII after
renaming. The checks cover source editing and leave machine behavior
and resource-safety claims outside their scope.

## Replay

Keep the 329 Python files under `hepta/` and input corpus at revision
`586d7e1678220e7e73c0de4fb0be21a01cb29757`. `SOURCE_586` is that tree.
The reference matrices default to `../hia_agent_audit`. Pass
`--references DIRECTORY` if those files live elsewhere.

```bash
python3 -IB qualify_defuse.py "$ROOT" "$EDITOR" "$BINDINGS" "$OUT/defuse" |
    cmp - defuse-controls.json
python3 -IB defuse_corpus.py "$ROOT" "$EDITOR" "$BINDINGS" "$OUT/defuse" \
    --inputs "$SOURCE_586" --jobs 3 --crosscheck | cmp - defuse-586d7e1.json
```

The [controls](defuse-controls.json) check 166 queries and 82 edits across
nine v2 and canonical v1 pairs plus the self-query before and after editing.
They cover v6 through v9 Core, same names in different scopes, a callee
sharing a name with a value and a label, two results, unused names,
repeated operands, branches, jumps, escaped loan origins, comments and
CRLF. All ten site kinds occur. Eight native refusals and three hosted
rejections are checked separately.

The [corpus receipt](defuse-586d7e1.json) covers 483 v1 and 72 v2 texts,
excluding the 56 JSON programs. It selects the first formal, first
operation result and first distinct non-entry block parameter where
available. This is a sample of bindings across all 555 assembly texts.

| Check | Count |
| --- | ---: |
| Formal queries | 555 |
| Operation-result queries | 555 |
| Non-entry block-parameter queries | 531 |
| Definitions | 1,641 |
| Explicit entry repetitions | 483 |
| Operand references | 2,776 |
| Tables equal to the hosted Core walk | 1,641 |
| Edits identical to direct rename | 1,641 |

The two Linux x86-64 hosts agreed on the ordered Core digest
`50ba4038cb3cefc1d35354c731b78f63cd7e571d3ae60f62f73dd32fe830cc23`.
Omitting `--crosscheck` skips hosted admission for this frozen corpus
and leaves the Core digest null. Both runs check the input identities
and the exact replacement bytes. Neither executes the edited corpus.
