# From one HIA source bundle to seven executable tools

The [source builder](material.hia.inc) and the [combined entry](set.hia.inc)
are both HIA v1. They remove the need for the host to select declarations,
rename the startup routine, edit the smaller emitter, or splice together an
individual request. The combined entry takes a text bundle on standard input
and returns Linux x86-64 machine code in a single process. No Python, LLVM,
system assembler, linker or source file write is used by that process.

The build still needs a first seed. See the [source-only bootstrap](README.md)
for the mawk interpretation route. The shell packages source fragments,
checks identities and starts tools. These experiments do not change the
default compiler.

## Build and verify

Use the project root on Linux x86-64. S points to the standalone build
from [build.sh](build.sh), T is an existing private scratch directory with
executable permission and two unused child names.

```bash
set -euo pipefail
D=examples/hia_selfhost_capacity/standalone
env -i /bin/bash "$D/material.sh" "$PWD" "$S/seed" "$T/material" | cmp - "$D/material.log"
env -i /bin/bash "$D/set.sh" "$T/material" "$T/combined" | cmp - "$D/set.log"
python3 -IB "$D/set_check.py" "$T/material" "$T/combined" | cmp - "$D/set-check.json"
```

[material.sh](material.sh) builds the source builder with the seed, then
uses the builder to reproduce seven sources. The seed assembles all seven.
The new dual tool rebuilds the source builder and the new source builder
repeats all seven selections. The dual tool assembles each second source and
the script compares the two generations. The second bootstrap must equal
the original seed. See the [build output](material.log).

[set.sh](set.sh) builds the combined program once by inserting the entry
and source builder in front of the explicit full compiler. Its 965-function
source occupies 3,336,510 bytes. The seed emits a 4,240,471-byte executable.
The program recompiles itself from raw v1, then emits all seven images
directly from the bundle. The script compares every byte with the first
generation of the separate path. See the [combined output](set.log).

## Use a recipe

The wire format consists of eight ASCII bytes `HIASET01`, one binary
selector byte, and the same 3,917,988-byte bundle for all seven builds.
The bundle consists of twenty nonempty NUL-terminated source fields. The
first sixteen are the fragments in the fixed order specified in
[material.sh](material.sh). Next come the full entry, canonical entry,
the original JSON canonicalizer and the short bootstrap source. For a
different request without the eight-byte prefix, the combined program
uses the original [full entry](PROFILE.md) directly.

| Selector | Output | Purpose |
|---:|---|---|
| 0 | compiler | Ordinary dispatch and startup |
| 1 | wide | Wide startup in the large emitter |
| 2 | full | Direct large emitter |
| 3 | both | Wide startup under both emitters |
| 4 | reader | HIA source to ordered Core JSON |
| 5 | canonical | Sort the supported compact JSON |
| 6 | bootstrap | Original rendered v1 assembler |

For example, write a fresh copy of the dual image.

```bash
{ printf 'HIASET01\003'; cat "$T/material/bundle"; } |
    env -i PATH= "$T/combined/set" > "$T/dual-image"
cmp "$T/material/first/both" "$T/dual-image"
```

The combined entry first builds the selected source into the supplied
output buffer. It copies exactly that length into a fresh buffer, ends
both loans and clears the used output interval and the 168-byte index.
The original full frontend then checks and translates the selected source.
The temporary owner is dropped on both the success and allocation-refusal
paths. The bundle extractor is specialized to these rendered sources.
For example, it expects f107 immediately before f108 and removes the
known module prefix in the wide startup body. The scripts pin all original
inputs. This is a trusted local build format, not a general package manager.

## Cross-checks

[set_check.py](set_check.py) submits nine actual groups to the unchanged
public assembly and Core checks. It compares the recomposed program with
the HIA reader and canonicalizer run on the complete text, then feeds
the 8,173,386 reassembled bytes to the combined tool. Its own executable
must be reproduced exactly. The [record](set-check.json) also covers four
framing refusals through each entry. Two equal-length edits add a function
returning 41 or 42 to the reader. The text, Core and images must differ
between edits. Both edited builds must match the separate seed pathway.
Neither edited product runs.

The original Ryzen verification stopped after the first generation
when its temporary quota was exhausted. The second dual source was
truncated at 1,310,720 bytes. Following deduplication of identical scratch
copies, an independent fresh run produced the same complete logs as Xeon.
Only complete runs count here. This test checks reconstruction and the
described inputs. It does not prove general machine-code semantics.
