# Exact wave16 source / wheel migration boundary

This is an evidence-only static audit of the #2030 tree
`735f113561967e118d7a9e8814a820f70c38bee0`, source-identical to
#2029. It does not replace the older historical inventory or claim
a native delivery result.

- 10,517 tracked leaves by Git tree metadata; 3,443 Python paths,
  90 Rust paths, 873 .hepta paths. The contents of all tracked paths
  outside the defined source subset are not read for this audit.
- All 391 Python package modules (104,443 physical lines) and 873
  .hepta paths verified against exact Git blob IDs and independently
  serialized SHA-256. 754 .hepta sources have the assembly header;
  119 other .hepta sources are counted without inferring semantics.
- Actual #2029 wheel SHA-256
  `68f1c8b456ffee72e812417e1c0baa2bb802aaa0bd3ca32a440b717b74822263`:
  619 CRC-valid members, 394 Python package members, of which all
  391 source package modules are byte-identical and three are
  byte-identical copies of named repository tools. Every one of
  173 packaged .hepta members is independently mapped to identical
  retained source bytes. The real console script is still
  `hia = hepta.cli:hia_main`.
- Static direct imports, reverse edges, named HIA source/selection
  literals and top-level public definitions are retained per module.
  Dynamic, external, platform-selected and hosted/reference edges
  are not proved closed. File counts do not measure functional
  native coverage; no code can be deleted based on these counts.

## Actual gate boundary and remaining work

The current exact source and same installed wheel passed source,
author-refresh and explicitly selected grammar/cache/keyword/flat
checks in #2029. #2030 preserved two original cold attempts:
one exhausted storage, the other completed 36/38 original phase
reports and 4,980 checks but exceeded the unmodified 180-second
qualification limit. The missing phases are the two keyword
phases; earlier #2017 classic admission is historical only.
The names authoring optimization separately failed its preregistered
timing rule (#2031). Neither negative changes the original gate.

P0: reproduce original classic AND keyword whole-cold admission at
the exact current source identity with unchanged limits and checks.
P0: expand separately qualified HIA author decisions and pure
transport operations into the same explicitly selected package;
require source, isolated actual installed wheel, exact reference,
malformed input and raw byte checks before promotion.
P0: establish whole native delivery, bootstrap, platform and
dynamic caller closure before retiring the original hosted modules.
The wheel still contains Python and its Python entry point, so
the full HIA-only target, old-stack removal and branch consolidation
remain unqualified. No runtime/default/registration edits or
deployment are part of this evidence-only change.
