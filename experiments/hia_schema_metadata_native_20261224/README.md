# Explicit HIA-native schema compatibility metadata (no routing authority)

This separate experimental component implements the exact closed metadata
selectors of the original `hepta/hia_schema.py` (SHA256
`5fcd97ac08de8ab618f047a47388e15c543c0ec7ac109cb9666eedae670e067d`).
It is not a verifier, service, CLI, installed program or safety receipt.
The original Python module and its callers are unchanged.

The wire accepts the exact ASCII spelling as length plus three little-endian
u64 words, zero-filled to 24 bytes; equality is on **all four full-width**
words. No normalization, shorthand, truncation or noncanonical padding
acceptance. Exact primitive v1–v9 map to experimental codes 1–9; composite
v1–v4 map to 10–13. Exact feature names map to codes 1–8 in the original
feature order. Zero is distinctly unknown, never admission authority.
Profiles return byte length, word count and complete little-endian words
with zero padding. Composite mapping is 10→6, 11→7, 12→7, 13→8.
Primitive v2 remains primitive, not the legacy composite spelling adapter.
The current original canonical/latest primitive codes are pinned in
metadata, not new selection authority. The original table of nominal
operations, legacy conversion adapter, full schema_registry and opcode
catalog logic are not replaced here.

Nine pure HIA v8 scalar exports implement name/feature exact lookup,
kind/mapping, feature support by codes and directly from two packed names,
and profile text queries. The independent proof admits the actual Core
and checks every instruction of the closed tables: exact unique tuple
equality conjunction, exact result literal and previous default-zero
accumulator. This proves every unlisted u64 tuple produces zero at the
source level, including malformed length/padding and high-bit variations;
the raw feature query's three-call composition is checked independently.
Seven independently Core-admitted source mutations refuse, including
unknown-sentinel change, high padding acceptance, altered mapping,
predicate, profile length/word and miswired input call. Optimized Python
refuses before work. This is not a proof of all-input machine ISA refinement.

## Original bridge semantics and actual native observations

The original Python `profile_for_schema` raises KeyError on unknown schema;
a proposed bridge must translate code zero to that exception, not an empty
profile. `composite_core_schema` raises KeyError for primitive or unknown;
code zero maps to that error. `supports_feature` returns False for unknown
or composite, True only for its exact original primitive feature table; the
native raw query returns numeric zero/one. The proposed bridge semantics
are declared and checked against the original behavior, not installed.

On exact #1547 commit `602a667de5125103ae3155b8437ac2fd89a03887`, tree
`962612386ae81e0de91d56c3e659bf860b413adc`, the genuine original
`admit_cold_build` accepted the prior observed matching cold PASS and
B3 b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96.
A later matching-source cold repeat failed, retained separately. This is a
finite external-input qualification against that prior admitted B3, not a
new or stable cold qualification of the experiment branch.

Actual B3 emits the same 26,896-byte ELF object twice, small-capacity
output refuses transactionally. GNU ld links original object bytes only,
no imports, relocations or initializer. All 25,902 object text bytes match
linked text and actual loaded sealed RX before/after; unrelated sealed
inode refuses. The isolated observer verified 11,580 actual native calls,
including all 104 exact schema/feature combinations, 3,328 schema and
2,048 feature single-bit changes across all four u64 input words and their
raw feature calls, actual malformed and unknown names, invalid codes and
high indices, exact 656 profile bytes in 87 padded words, zero padding
and all mappings. Of the single-bit changes, 26 schema changes formed
another legal exact name; none of the feature changes did. Such cases use
the original semantic oracle, not a blanket refusal assumption.
Original separate 180+3 owner and 20+3 loaded observer both completed
successfully with process cleanup.

Reproduce `author.py --source-root <exact-parent> --check`,
`check_shape.py <exact-parent>`, and `test_shape_controls.py <exact-parent>`.
Run `qualify.py build --source-root <exact-parent> --compiler <exact B3>
--cold <prior exact PASS> --repeat-failed-cold <matching failed repeat>
--output <new directory>` under the original 180+3 owner.
The actual source proof, object/link/RX digests, observations and explicit
non-authorizing scope are retained in `evidence/observed-schema-metadata.json`.
No default route, service or installed selection is changed.
