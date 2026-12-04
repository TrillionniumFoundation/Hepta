# Sealed archive forward-read candidate

## Reviewable source

Base: Hepta F22 `11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9`, tree
`59f4552d0794d6c2a206624d8858bc62b90de410`. Fresh F22 trees confirm the
original archive and every selected helper are the same bytes used by the
candidate controls. The new test path is absent from F22.

The product-source overlay has four paths:

| Path | Before | After |
| --- | --- | --- |
| tools/generate_hia_cold_master_archive.py | 21211 B / 991a617a949744a648a3f1def9033f0aaf2f55ea | 22506 B / fc7dc6a44062715d68fad6de38d9f5b36d5459c3 |
| tests/test_hia_cold_archive_forward_read.py | absent | 25147 B / 7fc1d624bce23926f120f78fd0956351b38963e2 |
| tools/hia_native_cold_prepare.py | 12785 B / b60ffc8c6825687fa4bc96a1fdc24b5fde5c9f5c | 13788 B / 7dda23ae8fcf0b851824c547a359d4e3db29d2c9 |
| tests/test_hia_cold_codec_loops.py | 3941 B / 3d67cee897aeacb7dcc0f90d3f570ff6f84dd83d | 3951 B / 84a3e5d7cb41a148acfea934e9b39aa6168ed949 |

The complete source files are under `before/` and `candidate/`. The complete
four-path forward patch is in `evidence/full-forward.patch`; `git apply --reverse`
on a separate copy actually completed with status 0 and recovered every original
file byte and removed the new test. Both source inventories are in SOURCE_REPORT.
No frozen product, native example, source contract, default branch, installed
image or production ref has been modified by this source packet.

## What changes

Three forward journal transfers in scan phases 501 and 502 now request their
bytes through a private fixed-size window. The window contains physical bytes
from the archive's original sealed journal memfd. A miss invalidates the old
window before invoking the unchanged complete-transfer helper. Only phase 511,
reached after that helper finishes the entire fill, publishes its valid length.
The copy state machine handles a request spanning multiple fills without
returning to its original continuation early.

The old header checks, all mode/length/EOF checks, every `unpack_chunk` call,
every `journal_bytes` call, all per-chunk original deadline checks, and phases
505/506/507 for physical back-reference reads remain in place. The proposed
change stores bytes only; no decoder result, hash comparison, node conclusion
or qualification result is cached.

The third overlay repairs an observed artifact-retention gap in the original
native prepare producer. After the original after-source-pins file is written,
it preserves both original generated development-plan JSON files under
`development-plans/`, using create-only writes. Each whole original must match
the same run's captured pin, its complete saved bytes must read back unchanged,
and its source must still contain those bytes. The report records each completed
copy before proceeding. The original final success transition is unchanged, so
a failed second copy preserves partial evidence without marking the run passed.
No historic D21 JSON identity or content is substituted.

The complete F22 native authority and support contract are retained. Their exact
1897-path equality was checked against the contract's 1896 source entries plus
the contract itself. `tools/hia_native_cold_prepare.py` is absent from both native
sets. Removing its two inserted AST statements exactly restores the original
producer AST. The archive controls below do not claim execution of this third
overlay; that requires the next actual original native-prepare invocation and
complete artifact readback. The historical D21 missing originals remain open.

## Actual original authoring failure and profile repair

The first approved original authoring run, 47286672385 / job 144884888651,
failed after both archive source generations completed. Its 20 new controls all
passed; the existing codec suite passed two controls and errored in
`test_all_four_native_sources_are_reproducible`. That test selected
`bulk_document` for archive source that already used `word_store` in exact F22.
The original F22 archive author itself selects `bulk_word_document`. The old
test therefore raised `KeyError: 'word_store'` before its first full-source
comparison. The original failed outcome, complete ZIP, all 24 members, all owner
receipts, complete job log and root review are retained. The whole ZIP digest and
all member CRC/SHA values were independently checked; the complete 8597-entry
before inventory reconstructs the exact F22 Git tree.

The fourth overlay changes only two references in the existing codec test to
the original archive author's explicit `bulk_word_document` profile. Reversing
those replacements restores the whole original file. All four complete source
byte comparisons and both other original methods remain intact. The original
BulkBuilder and BulkWordBuilder implementations are unchanged. The independent
static profile review is retained as exact blob
`37502fac5983297d0f37f2b734874fcb1702d380`; it does not claim an independent
execution or a review of machine addresses.

Actual isolated controls, each under the original 60-second owner and 3-second
cleanup, are retained whole under `archive-codec-profile-fix-v1/`:

| Control | Actual outcome |
| --- | --- |
| Exact F22 original codec three methods | Two pass, one same `word_store` error; 2.324 s |
| Exact F22 with only the two profile references repaired | All original three pass; 4.952 s |
| Archive candidate plus all four overlays | All 23 source controls pass; 14.712 s |

All three owners completed cleanup with ECHILD, reaped leaders and empty final
children. The first two controls used the exact 348-file Python/source fixture.
The archive author's additional original syscall `.S` and packer files were then
materialized, making the original fixture 350 files. An initial local author
attempt with the `.S` absent failed inside `as`; that actual fixture failure is
retained. With both exact inputs present, the unchanged author completed. Its
205820-byte archive output matches the first CI generation's recorded SHA, and
the complete packer bytes remain equal to F22. This isolated source fixture is
not a complete Git checkout or a native qualification result.

Native preseed and native prepare were skipped after the first CI source-control
failure. The corrected four-overlay request uses a distinct, untriggered v2 ref;
the original failed run is not reclassified.

## Lifetime and range audit

All intervals below are half-open. They are source-level workspace coordinates,
not a claim about newly observed machine addresses.

| Interval | Role while the window is live |
| --- | --- |
| 2288..2344 | Seven new u64 state fields: window start, valid size, destination, position, remaining size, continuation, pending fill size |
| 808..848 | Original physical-read transfer state |
| 800000..865536 | Original encoded chunk / back-reference read destination |
| 940000..1005504 | Original independent decoded-chunk buffer |
| 3342336..3866624 | Original 8192 × 64-byte boundary table |
| 3866624..3932160 | Reused original 64 KiB admission copy scratch |
| 65536..131073 | Original SHA operation byte and physical hashing buffer |
| 4160..5344 | Original SHA state |

The original archive state ends at slot 2280, before the new fields. The boundary
table ends exactly where the read window begins. Both remain below the original
4 MiB entry guard. The unchanged decoder's admitted buffers and all selected
release helpers are disjoint from the window.

Before phase 24 the same 64 KiB area is the original journal-copy scratch. That
copy must complete, the new memfd must receive and report seal mask 15, its
fstat identity/mode/uid/size must match, and its complete SHA must equal the
driver's digest. Only then phase 24 initializes window validity and enters the
journal scan. Neither the first fill nor a prior window can bypass this gate.

During phases 500..511 the scratch exclusively belongs to forward physical
reads. The unchanged transfer loop retries EINTR and continues all short reads;
zero bytes, oversized results and negative errors refuse without publishing a
partial window. Back-reference header and payload reads use the original
separate encoded buffer and continue to call physical `reading` directly.
At successful end of scan, phase 500 invalidates the window before inventory
phase 300. Subsequent archiving/sealing functions are unchanged.

The independent static lifecycle review is retained whole in
`evidence/independent-lifetime-review.json`, exact Git blob
`f9858233f55ff490aa76ea7c02b893d109e65436`. It grants only source-level lifetime
GO. It does not grant machine-code or original native acceptance.

## Actual data controls

The final 20-test source-state suite passed in **9.703 seconds**, with complete
stdout and stderr retained. It evaluates the complete old/current source text,
including the 6778-byte `SOURCE +=` section, exact original decoder and exact
selected release helpers over bounded Python data and scripted read/clock
responses. Scalar arithmetic receives uniform u64 wrapping in both versions.
This is a source-level control, not a native execution claim.

Controls cover single and many small chunks; encoded and logical headers split
across 64 KiB; maximum payloads; short reads and EINTR; premature EOF; excessive
read results; reported extent versus EOF; original per-chunk deadline; exact
back-reference physical read arguments; invalid references; failed or reordered
journal nodes; destination/file bounds; full-SHA-before-window admission;
forward misses after partial hits; zero-byte ranges; adjacent scratch sentinels;
and unchanged functions/old branch checks.

Six precise in-memory source counterexamples all produced expected assertion
failures with **zero test errors**:

1. Remove the original per-chunk deadline.
2. Publish a nonempty window before its read completes.
3. Replace the original back-reference header read with the forward window.
4. Remove the admission complete-SHA match.
5. Extend the fill one byte past the original 64 KiB scratch.
6. Return before a request spanning windows is fully copied.

Each counterexample's exact source substitution, whole source hash and original
test stream is retained. No production file was modified to run them.

Two earlier harness corrections are retained explicitly: the first model used
Python unbounded FNV multiplication and failed the same back-reference fixture
in both old and new versions; the second offset expectation omitted six bytes
already present in the previous physical window. The product implementation was
unchanged for either correction. The initial scan-only successful suite was
then expanded to include the author's full appended source; the final full
source suite and all six counterexamples passed as reported above. An initial
negative-control preimage selection was rejected as nonunique before mutation;
the final counterexample pins the complete phase-24 context.

## Next original generation and acceptance

The proposed independent authoring runner must start with a complete, clean
physical F22 checkout and verify every tracked file against its Git blob. It may
then apply only the four exact overlay files above. The original archive author
generates `cold_master_archive.hepta` and its packer twice, with exact repeated
bytes; only the archive source is expected to change. The original source/codec
controls and these new data controls run under their existing bounded owner.
The existing published seven roots, original native preseed and original native
prepare procedure then regenerate the source contract with original 180-second
requests and 3-second cleanup. All 1897 native source paths, 60 phases and 479882
nodes remain required.

The generation must retain all original owner receipts and both complete source
inventories. Expected product changes are the four overlays, the regenerated
archive source and the support contract. All other source files and native
metadata must remain byte-identical. This process authors a candidate only;
whole cold, delivery and installed-package qualifications remain false until
their complete original gates actually pass.

The patched native prepare must retain both new-run development plans with their
pins inside the preparation artifact. The author also retains the same original
post-prepare source files in its existing `development-metadata/` inventory.
These copies preserve the complete inputs consumed by later original development
acceptance; they do not change the 1897-file native authority or request budgets.

The first original authoring failure remains retained as described above. The
corrected delivery request and workflow require source review before a second
trigger. No native preseed, native prepare, whole cold or installed gate has
been completed for this archive candidate.
