# Current borrowed source domain

The explicit `current-main-borrowed-source14.v1` profile restores a required
current source observation alongside the complete retained main comparison.
It operates on the actual current compiler, including its fixed-width word
load. The original test files, original fixture builders, historical 29-test
domain and original nine native selectors remain unchanged.

## Actual source difference

At integration base `f69351ca7a70c66a45ea0253571adbeb34afb895`, loading the two
original borrowed source classes plans 14 methods but executes none: both
`setUpClass` methods reject the changed complete compiler source. That is an
identity refusal, not evidence that the current semantics passed or failed.

| Domain | Complete compiler source | Core schema |
| --- | --- | --- |
| Retained dafd | 466,227 bytes; SHA-256 `afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76` | v8 |
| Current | 475,486 bytes; SHA-256 `0970f0d5fecf96f0e8fd206ff269202705760fcd8a484cde2776527b19435df2` | v9 |

The retained compiler is Git blob
`87bcf08aeec70fb62379ad18ec1e7d7169167685` in
`dafd797f12c3175241d5977166a243db51b2cea7`. Current execution does not require
that historical tree to be substituted for the physical current checkout.

The new fixture captures the entire current source and checks the complete
bytes of each selected function. It preserves every selected body and
declaration, including the actual `buffer.load.u64.le` in `f37`.

| Current function | Blocks | Operations | Memory operations |
| --- | ---: | ---: | --- |
| `f36` | 1 | 53 | Eight ordered byte stores |
| `f37` | 1 | 2 | One fixed-width little-endian u64 load |
| `f35` | 3 | 11 | Calls the selected current `f38` and `f39` |
| `f38` | 1 | 25 | Four ordered byte stores |
| `f39` | 1 | 27 | Four ordered byte loads |

The current write fixture adds only the declared two-call `roundtrip` body.
The current CFG fixture adds no HIA bodies. Both preserve private Core
definitions and express inter-module imports and exports in the workspace
format. Their provenance identifies the current source domain, complete
compiler pin, complete function text and hashes, workspace hash, and any new
body. A fixture records intent; it grants no memory or execution authority.

## Fourteen current controls

Eight original method objects are inherited unchanged and execute against the
newly captured current bodies or their original independent reference controls.
Six methods adapt only declared source-shape expectations, explicit current
source admission, or current fixture provenance. Each adapted whole method has
a checked AST forward relation and inverse to its complete original method.
The original files are pinned in full; assertions outside those declared
relations cannot silently disappear.

The methods retain the original semantic checks: every u64 bit position,
little-endian and unaligned roundtrips, exact first-fault write prefixes,
nonwrapping refusal at high offsets, cast/shift trap order, readonly views,
effects, explicit authority before graph or image entry, actual CFG branch
selection, scalar edge reordering, current fixture body provenance, and
isolated CLI help loading. Reference VM step, memory and call limits are
unchanged. Four additional admission controls exercise invalid selections,
changed complete source and loaded declarations, legacy profile refusal, and
the actual current fixture roundtrip.

The current source validator accepts only private Core v9 with one first
mutable resource, scalar slots, effect mask 14, one block for write source or
at most three topologically ordered CFG blocks. The selected word load must
retain the sole resource, usize index, u64 result and empty attributes. This
validator does not dispatch to a native graph, object owner or target entry.

## Required execution and evidence

The source workflow runs the four admission controls and then all fourteen
current methods in a fresh isolated Python child. The bounded process owner
retains its 180-second work and 3-second cleanup limits. A successful report
requires identical planned, started and completed IDs, exactly 14 executed
tests, no failures, errors, skips or expected-failure anomalies, an actual
terminal process receipt, and confirmed descendant cleanup.

Before the child starts, the qualifier captures the current production and
checker Python sources, complete retained test modules, current control module
and complete current HIA compiler. Every imported project source must belong
to that initial capture and retain its pin. The complete capture is checked
again after execution. Evidence includes the process receipt, exact method
relation, original 29-test inventory, separate pending nine-native-test
inventory, physical input pins and stdout/stderr.

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_current_borrowed_source.CurrentBorrowedSourceAdmissionTests
python -B tools/qualify_hia_current_borrowed_source.py \
  --source-profile current-main-borrowed-source14.v1 \
  --output /tmp/hia-current-borrowed-source
```

The output directory must be new. The complete test module also runs the
14 current controls and four admission controls together. The development
observation on CPython 3.12.16 passed all 18 controls, and the isolated owned
14-method execution separately passed with confirmed cleanup. These are
current reference/source observations.

## Native boundary still required

The legacy borrowed v2/v3 native profiles still reject Core v9. The write
fixture additionally needs native support for its actual fixed-width
`buffer.load.u64.le`; changing an old source pin or expanding a byte-load
assertion cannot supply that support. No body is translated back to the old
compiler for this source pass.

Completing current native borrowed qualification requires explicit current v9
native owners, fresh complete-source cold construction for the exact current
compiler, and all nine native controls under their original two-second target
owner and twenty-second compiler-child bounds. The original selectors remain
in the workflow. They are listed as pending and never counted as executed by
this source qualifier.

Historical qualification transfer, native borrowed execution, whole cold,
installed product, whole native delivery and old-stack retirement remain false.
