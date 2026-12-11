# Native nominal command dispatch

This successor is based on
`ebbadd59cd456fc2ed17933ddb49ac706551237b`. It moves the complete seven-command
standalone dispatch into the existing HIA constructor owner, removes the
unreferenced assembly comparator and seven duplicate command literals, and
regenerates all affected source-bound object records and digest bindings.

## Implemented behavior

The original adapter still checks its 1-to-2 argument bound before accessing
argv, and still performs the original signal operation before dispatch. After
that operation it captures at most 25 command bytes, stopping at the first NUL.
This capture is a bounded mechanical copy. HIA owns the exact command matching,
argument-count decision, and selection of the existing handlers or packet path.

The seven recognized modes remain:

| Mode | Existing handler |
| --- | --- |
| `hia-publish-program` | `stdin_publish` |
| `hia-render-assembly` | `stdin_render` |
| `hia-report-input-refusal` | `stdin_input_refusal` |
| `hia-verify-core-json` | `stdin_verify` |
| `hia-inspect-core-json` | `stdin_inspect` |
| `hia-normalize-core` | `stdin_normalize` |
| `hia-admit-agent-json` | `stdin_agent_admit` |

The first three matches retain their position before the original
single-argument restriction for the remaining modes. The handlers retain their
original argument checks: publication and input-refusal reporting require a
second argument; rendering supports either one or two. Every handler body,
subsequent request-header admission, and system call remains unchanged.

The HIA decision checks the complete command spelling including its terminating
NUL. An unknown mode with one argument continues to the existing packet-input
path. A longer string sharing a recognized prefix therefore keeps the original
fallback behavior. The adapter passes private 24-byte `HIANCM01` metadata;
the prior 16-byte header-admission metadata remains a separate exact branch.

All 77 predecessor owner function bodies remain complete, including the prior
header policy. The original entry is renamed behind the new guarded entry.
The new command predicates are read-only.

## Cleanup and complete bindings

The removed `argument_equal` helper had exactly the seven removed dispatch
calls. Its local loop and refusal labels and all seven unused assembly command
literals are absent from the successor. Source controls compare the entire
remaining adapter source byte-for-byte after accounting for these complete
regions.

Removing unused code and literals also changes the embedded Core object's
actual bytes. The embedded template is regenerated from those bytes. The
existing role-15 link predicate receives the actual new complete source and
object digests; its role checks, source-kind decisions, digest comparisons, and
all other functions are unchanged.

| Current native endpoint | Bytes | SHA256 |
| --- | ---: | --- |
| Constructor owner | 222,289 | `ba472d16807ece02bb5d65276871326cf9b31006c1dee4bc01ab33fe3cdd1030` |
| Adapter source | 46,893 | `ab9977c4f1e3e00a8ec6fb8a0cbe6f7e52939359b20069cac4451da2fe3e7c33` |
| Standalone template head | 240,674 | `29c1d90a3d785ec7986fc9c3b5283e7a299dee3c3a0dd0cdb201e4cf77128458` |
| Standalone template tail | 238,468 | `ebb78d68f24f96c1153b7fbfc1348e4b14994c50c78b2458fa51df8ee6e04ca9` |
| Embedded Core template | 185,076 | `7002020033dd62d15f095cdd55d9376550949c72a15480c839c8e4a65a9fd4d7` |
| Core link policy | 375,715 | `713a53302794f7be63d2a141061d3542d2b6b2f95ac80b06073ad9726946a949` |

The owner has 86 functions, 960 blocks, and 3,956 operations, with at most 57
blocks in any function. Template operation counts are 5,248 for the head, 5,354
for the tail, and 3,941 for the embedded Core template. The link policy remains
at 7,977 operations. The original 128-function, 1,536-block, 8,192-operation,
and 256-block-per-function limits remain unchanged. No native role is added.

## Actual native qualification

Five production modules were each compiled twice using the retained
646,696-byte compiler
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.
Each pair is byte-identical. One independent caller of the complete existing
link-policy environment brings the total to 11 actual native compilations.

| Product | Bytes | SHA256 |
| --- | ---: | --- |
| Constructor owner | 287,752 | `6e579a88d6c1bc917c1ac01d9a3a3d57efe54627acb04aa4fa323dbda657dfe5` |
| Standalone head | 239,946 | `1e940e86ab19382a8e70c60b7e56935ee1290db4a58c574aedf702c3eb167927` |
| Standalone tail | 255,855 | `54a2595ece820a942fb00cbc4c1869fe6e04c14a6383cab27674d3e139cced9e` |
| Embedded Core template | 155,231 | `d62ce8970e78345cecd75a12e6ade4e066648bf67e4bae2499cbc51a0a826056` |
| Core link policy | 324,164 | `11fe75a8b12fa5ce8414383c193dfab10ea3b74833f88daee84dd4989d0db340` |

The report contains 57 positive observations:

- 12 direct HIA command decisions across all recognized modes, the valid
  rendering argument forms, and ordinary packet fallback names.
- 24 original/current executions beginning at the real standalone entry,
  performing its real signal operation, and executing the original handler
  argument capture before stopping at the payload boundary.
- Eight direct prior-header decisions and eight complete prior-header ABI
  executions using the newly compiled current owner.
- Three real native object-template emissions.
- Two current complete source/object digest admissions through role 15.

The command controls check complete argv contents, the selected handler,
callee-saved values, the publication-path identity, refusal-context fields,
stdio mode, handoff role, and request tag. They stop before payload allocation
or the packet read. Other constructor images are explicit uncalled stubs.
These are complete command-boundary observations, not whole constructor runs.

The header compatibility controls cover the ordinary role and upper handoff
role, both profiles, and the empty and inclusive maximum raw extents. They
exercise the retained header predicate with the current owner, so the previous
native report is not substituted for current compatibility.

## Current and retained source controls

Eight current source controls independently read the physical six endpoints.
They cover exact generation and inverses, complete retained owner functions,
all adapter bytes outside the three declared regions, all original system
calls and handlers, independent template regeneration, exact digest-word
refresh, read-only command decisions, unchanged compiler limits, and complete
reader composition without physical predecessor endpoints.

The original eight request-header source tests are also preserved byte-for-byte.
The explicit scope runner derives their complete six historical endpoints
through the current reader, stages a separate root, and executes the unchanged
original test file there. Its report separates eight current tests from eight
retained tests and checks complete physical-source identity throughout.
Historical source tests are not counted as current-product qualification.

Run the declared two-scope source qualification:

```sh
PYTHONPATH=. python -m tools.qualify_hia_nominal_source_scopes --output /absolute/fresh/nominal-source-evidence
```

Run the current native component:

```sh
PYTHONPATH=. python -m tools.qualify_hia_nominal_command_dispatch --compiler /absolute/current-B3.image.bin --output /absolute/fresh/nominal-command-evidence
```

The final integrated selector should invoke the explicit source-scope runner
for these two source generations. Directly running the legacy header assertions
against the later physical command source is not their declared scope.

The evidence directory contains the complete native and source-scope reports
and both test logs. Complete nominal semantics, whole native release
qualification, and installed-worker qualification remain false. Remaining
continuation policy and full source/product composition are separate gates.
