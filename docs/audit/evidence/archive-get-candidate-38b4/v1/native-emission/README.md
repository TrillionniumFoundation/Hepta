# Actual HIA emission for archive get inlining

The original archive and reviewed candidate passed the actual native HIA assembly, seed projector and cold bulk-word backend. All 6 calls returned zero with no stderr or timeout. Both native-produced Core byte strings equal the previously admitted portable canonical Core. The emitted archive code was not executed.

The three compiler images are exact original members of run 49641799235 / artifact 16929791598. This uses the recorded seed cold bulk-word profile; it does not qualify the current recursive Core module ABI.

| Property | Original | Candidate |
|---|---:|---:|
| HIA bytes | 217398 | 229271 |
| Canonical Core bytes | 541736 | 569308 |
| Flat machine-code bytes | 138523 | 141840 |
| Core calls | 762 | 459 |
| Core word loads | 26 | 329 |

The payload grows by 3317 bytes (2.39%), despite removal of 303 get-wrapper calls. Word-load bounds checks remain at the rewritten occurrences. This proves actual construction, not faster execution or arbitrary depleted-budget equivalence.

The whole source-build observation took 3.348156702 seconds. Each call retained a fixed 60-second limit with 3+3-second cleanup. All root processes were reaped and their process groups were absent at the observed boundary. historical_descendant_inventory_complete remains false. The three images, two HIA texts and two canonical Core files retained identical bytes and physical identities.

No emitted archive code, installed entry, Worker, VM, external service or new installed-entry fixture was invoked. The candidate stays separate from the final package and still needs actual archive semantic comparisons and workload measurements before adoption.

observe.py and RESULT.json preserve the complete observation. calls/ contains all 18 original streams. images/ and inputs/ retain the corresponding exact bytes. ROOT_DATA_READBACK.json independently checks all retained correspondence and exact Core bytes without replaying compilation.
