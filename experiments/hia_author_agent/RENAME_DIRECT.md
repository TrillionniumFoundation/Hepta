# Standalone HIA source rename

An agent can rename a single SSA value by sending three names and the
original assembly. The HIA editor parses the text, identifies declarations
and references, checks the destination name and emits the revised text.
The request contains no host-supplied offsets. Build it on Linux x86-64
using Bash, GNU utilities, the pinned HIA compiler and HIA text.

## Build and try it

`ROOT` contains the [pinned HIA assembly frontend](../../examples/hia_bootstrap/assembly_core_frontend.hepta).
`F` is the [FRAMES](../../examples/hia_selfhost_capacity/frames/README.md)
`second/compiler` from the [batch rename experiment](RENAME.md).
Choose a fresh private directory `NEW` and start here.

```bash
set -euo pipefail
bash rename_direct.sh "$ROOT" "$F" "$NEW"
{
    printf 'rename blend x left\n'
    cat <<'HIA'
hia-asm.v2 hepta.hia.program.v9 learn
exports(blend)
fn blend(x:u8,y:u8) -> (u8) effects() entry(start)
block start(*)
    v:u8 = int.sub.wrap(x,y)  # Keep the order of the arguments
    ret(v)
end
HIA
} | "$NEW/editor"
```

The first line must be `rename FUNCTION OLD NEW` with one ASCII space at
each separation and an LF terminator. The remaining bytes are an already
admitted v1 or v2 module. The example produces `fn blend(left:u8,y:u8)`
and `int.sub.wrap(left,y)`, with the star, comment and layout preserved.
Read the exit status. A refused request returns 2 without candidate bytes.
The editor is a syntax operation. Retain whole-program admission of the
input and output, including operand, effect, resource and loan checks.
For cyclic swaps, digest-bound JSON requests and the independent canonical
Core check, use the [batch tool](RENAME.md).

## How this command is built

[rename_direct.sh](rename_direct.sh) checks all input digests and composes
a private HIA program. It reuses the copy routine from [rename.hepta](rename.hepta)
and the grammar from the repository's assembly frontend. One parser line
sets the initial cursor just after the command. The standard UTF-8 and line
checks cover the entire packet. The [specialized HIA routines](rename_direct.hia.inc)
for f19 and f20 suppress JSON output. The f21 routine retains only definition,
use and named returned-loan records. A single 64-bit word stores the token
start and length, function name start and length, and kind. The widths
are 20, 10, 20, 8 and 4 bits respectively. The separate syntax path
produces no verified Core.

The generated file is 235,334 bytes. Its editor is a 315,080-byte
Linux x86-64 executable. The build tests it by renaming its own
`change` function's `source` formal to `original`. It verifies exact
source recovery with the inverse command and requires the compiler
to emit an identical image from the revised source. Building and using
this editor need no Python, external assembler or linker.

The command and source together must fit 1 MiB and the frontend line
limits, including the command line. The output is bounded to 1 MiB.
Of the 1 MiB scratch buffer, 65,536 bytes are reserved for the parser,
leaving room for 122,880 packed records. One function and one binding
are selected per invocation. All names use the HIA identifier rules.
Edits to escaped `return_loans` names replace the original JSON escape
with ASCII. The inverse command can preserve the Core while changing
the spelling of that token. Preserve the original bytes for recovery.

## Reproduce the checks

The separate qualification harness uses the same Python dependencies as
[the hosted tool](RENAME.md). Set `SOURCE_586` to the
[fixed checkout](https://github.com/TrillionniumFoundation/Hepta/commit/586d7e1678220e7e73c0de4fb0be21a01cb29757).
The product matrix is read from the sibling `hia_agent_audit` directory.

```bash
python3 -IB qualify_rename_direct.py "$ROOT" "$F" "$NEW" | cmp - rename-direct-controls.json
python3 -IB rename_direct_corpus.py "$ROOT" "$F" "$NEW/editor" \
    --inputs "$SOURCE_586" --jobs 3 --crosscheck | cmp - rename-direct-cross-586d7e1.json
```

[Fixed controls](rename-direct-controls.json) compared 180 changes
covering 436 original spans with the independent batch tool. All inverses
matched the original Core. Of these, 178 also reproduced every original
source byte. The other two used escaped loan names. The controls exercised
all 137 definitions in the earlier packet editor individually, 13 command
refusals and 24 subtraction object rebuilds. The editor's own source
had 27,776 parser locations, including 18,958 relevant entries.

[Full cross-check](rename-direct-cross-586d7e1.json) used one formal
from the first function with arguments in each of the 555 assembly texts.
Each invocation requested the new name `selectedArg`. All 555 changed,
matched the hosted range edit byte for byte and passed the separate
forward and inverse Core comparisons. Every native inverse restored
the original text. The 2,416 edited spans yielded 66,499,589 bytes of
candidate assembly. The same matrix requests, including explicit
projections and wrappers, matched all 564 original product digests.
Twenty raw entry refusals persisted. The program products were not
executed by the corpus test. The shorter run without `--crosscheck`
skips the independent Core and range checks and reports a comparable
`ordered_source_checks` digest.
