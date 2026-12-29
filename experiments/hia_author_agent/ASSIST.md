# Opt-in diagnostic help for the authoring bridge

Use the isolated checkout and G3 directory from [README.md](README.md).
Keep `author.hepta` and `bridge.py` beside `spelling.hepta`, `assist.py`
and `qualify_assist.py`. The optional entry exposes the eight original
tools and two additional local operations.

```sh
python3 -IB qualify_assist.py "$ROOT" "$G3"
python3 -IB assist.py "$ROOT" "$G3" --describe
```

Start `python3 -IB assist.py "$ROOT" "$G3"` for newline-delimited JSON.
The envelope and input limits are unchanged. For an interactive example,
the following first request returns two ready-to-send opcode requests in
`result.opcode_help.examples`.

```json
{"schema":"hepta.experimental.hia.author.v1","tool":"describe","arguments":{}}
```

1. Send `opcode_help` with `source` and `source_sha256`. Read the
   original refusal under `result.diagnosis`. Its base spelling proposal,
   if present, still uses the original `repair` tool.
2. Inspect `context` for the function, block, typed arguments, outputs,
   declared effects and exact opcode bytes. Read `choices` and `blocked`
   together. The latter preserves the first subsequent refusal of each
   inadmissible spelling. A known opcode can instead return its versioned
   catalog definition or earliest available schema.
3. Determine the intended behavior before requesting a change. Send
   `opcode_repair` with the original `source`, original `source_sha256`
   and one complete `choice` copied from `choices`. Names alone are
   insufficient. The tool reconstructs the options, rechecks the selected
   source, and returns new text plus exact old and new ranges. A changed
   comment or catalog identity invalidates a choice. There is no automatic
   selection or publication.

Both discovery examples use the incomplete spelling `int.add(x,one)`
with an unsigned byte. Without `trap` in the function effects, a checked
addition requires more than a token replacement. A wrapping result may also
be the wrong behavior. With the effect declared, both completions can type
check. For input 255, `int.add.wrap` returns zero and `int.add.checked`
traps on overflow. The qualification driver checks these outcomes on fixed
fixtures using the existing HIA interpreter. The interactive bridge never
runs a submitted program.

## Scope of matching

The structural Core location and the exact parser instruction must agree.
No diagnostic message is parsed to find a replacement. The current
`opcode_catalog` supplies names, signatures, effects and trap metadata
for the declared Core version. For an unknown opcode, the HIA matcher
recognizes a dotted extension, one substitution, an adjacent transposition
or one missing or extra byte. The bridge limits dotted completions to one
suffix on an already qualified operation and skips a set larger than eight.
The catalog restricts the candidates. HIA performs the byte replacement
and the existing whole-program checker decides admission. A known operation
with the wrong types or a later minimum schema receives guidance without
an attempted opcode substitution.

The regression compares the native matcher with a separate Python
definition over 6,400 bounded pairs. It checks effect and type refusals,
unchanged comments and CRLF, Unicode column units, altered choices, a
separate verified edit after repair, and exact cold stdio replay. It
establishes no equivalence for a repaired program and makes no MCP,
Worker or installed configuration change.
