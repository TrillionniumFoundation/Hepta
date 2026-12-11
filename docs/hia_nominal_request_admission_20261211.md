# Native nominal request-header admission

This component migrates the complete 64-byte standalone nominal transport
header predicate into the existing HIA constructor owner. Its integration base
is `c70e5347166f335a788db850d70ea0006101bdb6`. The six affected native
endpoints remain existing roles; no runtime component or compiler bound is
added.

## Behavior and scope

The migrated interval begins after the original `read_exact` captures the
header and ends before the original payload allocation. HIA now owns:

- Selection of the original `HIACSX01` and `HIACBX01` header forms.
- The normal role-zero rule and handoff roles 1 through 9.
- The original handoff-role write, before the following reserved-word checks.
- Reserved words at offsets 40, 48, and 56, and the profile range at offset 16.
- The original inclusive 8 MiB raw-length limit at offset 24.

The adapter supplies private 16-byte `HIANHA01` metadata and the existing
8-byte handoff-role field. The HIA result selects the same malformed,
too-large, or accepted continuation. The accepted continuation still places
the declared raw extent in `r15`.

Every source byte outside the complete header predicate is unchanged. All
system calls remain at their original source positions and in their original
order. The original owner entry and all 75 original function bodies are kept,
with only the original entry renamed behind the private metadata guard.
Ordinary owner workspaces continue to enter that complete retained body.

The `HIA_NOMINAL_BUILD` variant excludes this standalone header path. Its
complete assembled object remains byte-for-byte identical. Its source digest
still changes, so the corresponding source-bound template and role-15 binding
are refreshed together.

## Complete source bindings

| Endpoint | Bytes | SHA256 |
| --- | ---: | --- |
| Constructor owner | 163,888 | `20a218785ae804cb4d26d3ebf8df8fbfe7df22f365690bdd83a4aaf2cc07cfec` |
| Constructor adapter source | 47,323 | `8c38c9daec75431643aa4eb014e98376f5bbc7b4dcee570b854da0c2bc4aad8c` |
| Standalone template head | 241,261 | `323bf51c003dc51019ce0bdbef92b080d743e74c30c6934e6d86b20f7ee1a015` |
| Standalone template tail | 246,942 | `88549cec8864a041fe86442d47ba4558111a050f984ea4edb7dfa4ae0bc81043` |
| Embedded Core template | 188,840 | `ab62999c36d81e74d8e0ffd1070e7da605148975a844f91d7cf16ddd22473ec4` |
| Existing Core link policy | 375,715 | `e0c6809a50e731fc26a174bb60aa97f8d78fffcc0120b64deddcb331ee3288d4` |

The link-policy change is confined to the existing eight complete source/object
digest words in `pin_3`. Its role-15 condition, source-kind branches, full
digest comparisons, and all other policy bodies remain unchanged. The embedded
object digest is unchanged; its four source digest words reflect the actual
new adapter source.

All six complete predecessors are retained in
`tests/fixtures/hia_nominal_request_admission_predecessor.json.gz`, with
independent byte lengths and full digests checked before transformation.
The author provides exact complete inverses and a strict reader that composes
without rereading unrelated physical endpoints.

## Source controls

Eight actual source controls passed in 83.654 seconds. They cover complete
generation and inverses, all original owner function bodies, the complete
unchanged adapter remainder and system calls, byte-identical embedded objects,
independent old/new template regeneration, the narrowly bounded digest-word
refresh, original compiler limits, and file identity during fixture-only
reader composition.

The five HIA production modules remain within the original limits:

| Module | Functions | Blocks | Operations | Maximum blocks in one function |
| --- | ---: | ---: | ---: | ---: |
| Constructor owner | 77 | 629 | 2,800 | 57 |
| Standalone head | 21 | 39 | 5,259 | 5 |
| Standalone tail | 23 | 41 | 5,542 | 5 |
| Embedded Core template | 33 | 54 | 4,016 | 6 |
| Core link policy | 39 | 760 | 7,977 | 115 |

The retained ceilings are 128 functions, 1,536 blocks, 8,192 operations, and
256 blocks per function. No ceiling was changed.

## Actual native controls

The final report records 11 actual compilations using the retained native
compiler, 646,696 bytes with SHA256
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.
Each of the five production modules was compiled twice, with byte-identical
results. One additional ordinary caller compiled the complete link-policy
environment to exercise its existing role-15 predicate.

| Native product | Bytes | SHA256 |
| --- | ---: | --- |
| Constructor owner | 234,494 | `51c8c368aae6f791e600a638be6f8aedc4960aa23e29a241e7e74982e4eb6eac` |
| Standalone head | 240,130 | `3c894dea43e55bd5b9d4bb665718581330107dd223581831475f63f2fb7bfb4b` |
| Standalone tail | 264,333 | `dc395360d182a56224154980e86cad37d477fb03f520f00d945403fb2c508d31` |
| Embedded Core template | 158,152 | `027ec58a913a69d5f48f03ddbb09dcf7d80edc8fe7c6b158ce55bfd579ddd490` |
| Core link policy | 324,164 | `0363ee7c6cf9eff5396625b0555375f6d64323068f160a52b8d6026ca85c5614` |

The 245 positive observations consist of:

- 80 direct valid HIA header decisions, covering all ten normal/handoff roles,
  both profiles, and raw extents 0, 1, 17, and the inclusive 8 MiB boundary.
- 160 paired original/current complete-header executions, using the original
  exact I/O functions and preserving all observed callee-saved registers,
  the complete captured header, and the resulting handoff role.
- Three actual native template emissions, checked against complete independently
  assembled object records, including source and object digests.
- Two actual current source/object digest admissions through the unchanged
  role-15 predicate, with every supplied buffer unchanged.

The executable header controls stop immediately before payload allocation.
Other constructor images are explicit uncalled stubs. This verifies the full
header boundary and its actual ABI; it does not claim complete constructor
execution for the declared payloads. The report records both executable-control
identities and this scope.

An initial support caller assumed a conventional `f0` entry in the link policy.
That policy actually uses `core_edit_link`. The caller was corrected to retain
the complete original function environment under its real names. All production
module compilations had already succeeded; no production source or compiler
limit changed for this support correction.

## Reproduction and evidence

From the exact component checkout:

```sh
PYTHONPATH=. python -m unittest discover -s tests -p test_hia_nominal_request_admission.py -v
PYTHONPATH=. python -m tools.qualify_hia_nominal_request_admission --compiler /absolute/current-B3.image.bin --output /absolute/fresh/native-header-evidence
```

The evidence directory includes the complete native report and the eight-test
source log. The native report pins every current physical endpoint, the
complete predecessor fixture, the actual author and qualifier, the source test,
and the compiler. It checks that all captured source and compiler contents and
file identities remain unchanged.

Complete nominal semantics, whole native release qualification, and installed
worker qualification remain false. Final source/product composition and the
remaining nominal command and continuation decisions remain separate work.
