# Replaying the fixed source inventory

Use a tracked-clean Git worktree of Hepta
`a3b05d17d91020620cb13b0b07c62a414d56752e`. Keep this experiment in a
separate directory. Its inputs are `bridge.py`, `author.hepta`,
`corpus.py` and `positions.hepta`. Use the Python and G3 prerequisites in
[README.md](README.md). Start in the experiment directory.

```sh
python3 -IB corpus.py "$ROOT" "$G3" --probe
python3 -IB corpus.py "$ROOT" "$G3" --jobs 3 --progress > corpus-result.json
```

The first command checks the controls and the smallest file of each input
kind. A successful probe reports `passed: true` and `complete: false`. Only
the full command can report `complete: true`. One worker is the default.
Choose 1 to 4 according to available CPU and memory. The large modules
require repeated full admission and parser maps. Progress goes to stderr.
The tool writes no files itself, makes no network requests, and does not
run an input module.

## Corpus boundary

The commit tree is `bb5b434cd1817d7d25714a6a6258b008261e67be`.
The ordered `git ls-files -z -- '*.hepta'` inventory must match its
regular blobs exactly. Each record contributes the UTF-8 path, NUL,
lowercase Git object ID, NUL, ASCII decimal size and LF to SHA-256.
The expected inventory digest is
`2e680f4aff2bfbe3bcc8be08c98d7744e2b524d19e035e640b4bc38778b3e3ed`.
Each consumed byte string must reproduce the Git blob identity. Git status,
tree and index membership are checked before and after the run.

| Surface | Files | Admission and conversion |
| --- | ---: | --- |
| hia-asm.v1 | 478 | v1 to compact v2 and back to original bytes |
| hia-asm.v2 | 49 | v2 to canonical v1 and back to original bytes |
| JSON | 56 | Existing standalone program verification only |

The inventory contains 66,470,999 input bytes in total. A left-trimmed
opening brace selects JSON for this snapshot. Otherwise classification uses
the first token. Compatibility controls are separate from these counts.
They use the official opcode catalog example for each Core schema from v6
through v9, check both surface directions without a Core version change,
and require rejection of v2 shorthand declared as v1, an unknown v3
surface and a v10 Core. Those three refusals are in that order per schema.

## What the three independent checks mean

1. The snapshot's `experiments/hia_agent_audit/authoring.py` produces
   canonical v1 and its Python compact v2 view. The native `author.hepta`
   rendering must agree byte for byte. The original and opposite spelling
   must both reassemble to identical canonical Core bytes. The historical
   `ordered_sha256` construction is retained for comparison on a successful
   run. It combines each path and Core digest, followed for assembly by
   the explicit and compact text digests. It is snapshot-specific.
2. The existing parser maps and normalization helpers check semantic
   paths, expansion origins and coverage against the admitted Core. For
   each spelling `positions.hepta` independently scans every start and end
   in order, preserving duplicate endpoints. It checks offsets, LF lines
   and Unicode code-point columns. The checker receives bounded valid
   UTF-8, an eight-byte little-endian byte count before the text and sorted
   triples of little-endian u64 values after the text. It refuses a split
   scalar, reversed order, invalid coordinate, partial record or missing
   end-of-file marker. The marker is excluded from `exact_endpoints`.
   The two spellings can have different offsets.
3. The v2 comment scan reuses the parser's quote and escape rules.
   Native readback must match the exact original comment span and text.
   Canonical v1 cannot carry v2 comments. An independent inverse record
   retains original text and is verified through the bridge's actual
   `restore` call, which reruns the forward conversion. Recovered UTF-8
   must equal the original in full, including comments, indentation, CRLF
   and final newline state. Comments count only on success. Two synthetic
   comments, a quoted hash and eight position refusals are separate controls.

The report records source and target node counts, comment bytes, surface
sizes, Core schemas, restoration counts and a deterministic trace digest over
the per-file checks. Recorded failures identify public repository paths
and stages and cause a nonzero exit. These checks concern representation
and static admission only. They do not test native execution, semantic
equivalence of an intentional edit or any deployment decision.

## Observed on Linux x86-64

[All 583 files](corpus-result.json) passed. The 478 v1 and 49 v2 assembly
files had 30,740,714 source and target endpoints. The 527 round trips
restored 65,626,986 bytes, including 11 comments occupying 796 bytes.
The other 56 inputs are JSON. The sums across the two assembly groups
are 66,419,968 bytes in v1 and 56,165,924 in compact v2. These totals
measure representation size only. Full restoration also needs the
original material retained by the receipt.

See the [version matrix](VERSIONS.md) before choosing an assembler for
an older program. In particular, four v1 source files use primitive Core
v6. Successful restoration alone does not qualify those inputs for G3.
