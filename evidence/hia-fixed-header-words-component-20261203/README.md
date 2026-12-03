# Fixed private-header component: independent readback

The measurement source is commit `e116e3da5724337059570c87d28496baf4a9fe8f`, tree `f4bff933876cb7ce91008cb74eb29338f6a3b748`, on the guarded-put parent `acec5a247b5e0cf67fe1a7cdc62b0ee357eacdbc`. The exact candidate and its plan were published before the native trial.

The successful trial executed both fresh B0 → B1 → B2 chains, twelve separately registered nonzero-workspace calls, and all 64 original timed rows in eight ABBA blocks. Each arm compiled the same two complete 475,265-byte sources and produced the same expected 642,294-byte complete images for each input. No timed row was removed, retried, or replaced.

## Actual component observations

| Input | Baseline mean native ns | Candidate mean native ns | Candidate / baseline | Lower mean native time |
| --- | ---: | ---: | ---: | ---: |
| Baseline compiler source | 304,584,856.0625 | 290,940,787.375 | 0.9552043760 | 4.4795624% |
| Candidate compiler source | 306,984,341.625 | 291,192,547.1875 | 0.9485583064 | 5.1441694% |

Each cell uses sixteen observations. The JSON contains every one of the 64 original native, child-wall and complete-call-wall measurements, complete receipt hashes, all twelve workspace controls, both preparation records, all eight paired block means per input, and recomputed aggregates. The candidate mean is lower in each of the sixteen input/block comparisons; no claim of statistical significance is made.

The measurement driver took 31.234800243 seconds in total, including 22.172440102 seconds for the 64 timed calls. The complete observer took 31.359709848 seconds. Seed preparation cost 2.590653127 seconds for the baseline and 2.297391879 seconds for the candidate. Authoring/model costs were not measured and are not recorded as zero. No deployment or model-based optimization occurred in this trial.

## Independent byte verification

`read_component.py` uses only the Python standard library. It neither imports Hepta nor executes native binaries, subprocesses, or the benchmark driver. Its actual successful readback:

- Rehashed all 8,589 physical tracked source files, checked their original regular-file modes and single-link identity, rebuilt the Git tree, and matched the exact measured tree.
- Required byte-identical full source inventories before and after the original trial.
- Verified the published frozen plan and unchanged original child/observer/driver bytes.
- Read every input, request, original stdout, empty stderr, full 1 MiB output, emitted image and receipt for all 80 native calls.
- Required every complete emitted image and every untouched output-tail byte to match.
- Kept all original 10 CPU-second, 256 MiB address-space, 8 MiB stack, 1 MiB workspace/output, 20-second parent observation and 240+3-second outer limits.
- Reconstructed the complete ABBA order, rejected extra or missing timed/control files, and recomputed the published numbers independently.

The reader ignores absolute paths embedded in request and receipt metadata. Only explicit evidence-relative files and the supplied source checkout are opened. The complete native evidence remains retained at the original execution location; no compiled artifact archive, machine identifier, host path or environment was published here.

To read an available copy of the retained original evidence, supply the complete successful-trial directory (containing `SOURCE-BEFORE.json`, `SOURCE-AFTER.json`, `TERMINAL.json` and `observations/`) and a clean physical checkout of the measured commit:

```sh
python -I -S -B read_component.py --evidence TRIAL_DIRECTORY --source MEASURED_SOURCE_CHECKOUT --output NEW_RESULT.json
```

The result JSON is 48,565 bytes, SHA-256 `88ba7c3aafcb073338a68096eea7e37747b32c642adce951acd296dc7ddf05ca`. The reader is 19,680 bytes, SHA-256 `02e5bac91aa3e42b815d0bc399b281189019a0141baae5fb44004efa621ee169`.

## Preserved unsuccessful setup attempts and remaining gates

The first attempt timed out while obtaining the exact Git object. A second attempt refused an incorrect reconstructed commit object. Both stopped before any native measurement call. The actual Git commit object was subsequently fetched and verified, and the successful trial used that exact clean HEAD. These setup failures are retained; they are not silently substituted performance runs.

This is one component trial. It does not establish a whole-cold speedup, a release qualification, or completion of the original 180+3-second cold gate. The original two strict release-source checks remain HOLD pending ordinary native source authoring. The first normal authoring run in [#1084](https://github.com/TrillionniumFoundation/Hepta/pull/1084) completed all 53 native preseed calls and then correctly refused the NDU construction contract's old compiler-source pin. That source/constructor relationship still needs a complete native derivation; no source check was relaxed for this result.
