# Combined current consumer and source repairs

Date: 2026-12-10 (America/New_York).

The source-only checks in this directory use local commit
`99c05b6bfdcca8d4fe99a77e991285911cb5cbd3`, tree
`e766e86a9ead06a4c77af10ae9acaaac48059ffe`. Its implementation and frozen relation
are published with the same tree before this supplemental evidence is appended.
The bound source predecessor is the public commit
`d73524217e4d6eaaaa38e8ed8a0510582a96b400`, tree
`fc65c7a8fb691ba90f17b97b1338d3e26831d344`.

## Actual result

The consumer successor and the earlier Context, diagnostic-generator and Agent
schema repairs now coexist in one checked source snapshot. Both selected test
groups passed without skipped cases or process creation:

| Group | Actual tests | unittest time | Scope |
| --- | ---: | ---: | --- |
| Current consumers | 3 passed | 125.139 s | Complete historical package inverse, current source/discovery observation and retained native HOLD |
| Context and generated sources | 9 passed | 15.691 s | Three Context/discovery checks, four schema-source checks and two diagnostic-generator checks |

The Context tests that previously stopped in class initialization because of a
missing retired resource now execute and pass in this combined source. The
earlier failure remains preserved in the source-repair evidence. These two
groups contain 12 selected tests in this combined run; they overlap earlier
reported test groups and must not be added to those as distinct coverage.

The runner prohibited subprocess/exec/spawn/fork throughout imports and test
execution. It checked 24 relevant source and contract files before and after.
Both reports record complete execution, unchanged files, zero failures/errors,
zero skips and no blocked process events. This was reference-interpreter and
source observation work, not a rebuilt native Worker or installed execution.

## Complete observation domains

| Domain | Count |
| --- | ---: |
| Retained hosted construction inventory after retirement | 4,828 |
| Explicit new construction/audit support files | 6 |
| Declared hosted construction inventory | 4,834 |
| Additional actual physical inputs read by the complete observer | 1,074 |
| Complete current physical capture union | 5,908 |
| Separate native source authority | 1,878 |
| Separate retired historical payloads | 58 |

`consumer-tests.json` contains every additional physical path, length and SHA-256.
The historical logical payloads do not reappear as physical source files and do
not count toward 5,908. The archive verifies 72 surviving source byte relations,
three consumer byte relations and 83 source-base additions. Exactly 54 retained
native inputs now have changed bytes: the original 48 plus five schema modules
and the Context consumer. No one domain substitutes for another.

An independent read-only review checked all complete relations and 776 protected
historical fixture, compressed receipt and contract files (89,804,938 bytes).
It did not run the product reader or native code. Its scope and observations are
recorded in `independent-review.json`.

## Regeneration and publication boundary

The default author check passed after committing the component and selected the
bound public predecessor rather than the new HEAD. The compressed history is
2,457,774 bytes with SHA-256
`72d4bd8394d441f873df23358c67219de60e1746d26c94eef88f77e08469c5d2`.
The profile SHA-256 is
`165e10be4cab57f1d2247b82535dc07c3f659180b73dc9665ca557044cf461d3`.
The default check never re-freezes a source base or grants qualification.

These evidence files are appended after the tested implementation snapshot.
The 24 observed code/contract files were rechecked unchanged before collection.
The implementation's public commit and this evidence commit are distinct; a
later native production must bind its own actual frozen source HEAD and receipts.

## Remaining native production gate

The status remains `HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT`. The actual reader still
refuses native-production requests. No historical profile, support contract,
production receipt, native authority or qualification flag was rewritten to
turn source success into product acceptance.

`native-production-prerequisites/` records the formal prepare entry, original
seven roots and manifest, their complete verified bytes and original deadlines.
Those files are prerequisite observations; they do not claim the roots were
executed or a fresh contract was produced. A true admitted native producer must
still emit the new contract, followed by the original production, cold,
installation and Worker gates.

`SHA256SUMS` binds all evidence files except itself. The complete compressed
historical relation is retained in the committed test fixture, not duplicated
in this evidence directory.
