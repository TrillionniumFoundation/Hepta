# Canonical cursor candidate: functional comparison passes, timing is mixed

This separate candidate is based on Hepta
`352d4edc034859c31fc18eb33c47b36e7d79ee65`, tree
`6af70ab8737fd0326fb34ca4b0a5728c84902939`.
The observed native construction and complete-output comparisons pass.
**A stable performance improvement has not been established, so this change
is not selected as a default optimization.** No authority, default frontend,
cold recipe, driver, admission limit or qualification budget is changed.

## Actual original path and the one-function change

The original cold bundle selects role 53, `qualification_assembly`. That
image combines nine frontends compiled by the `cold-bulk-word` backend. Its
canonical-JSON module is the existing guarded-word
`examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta`.
The existing guarded getter/store profile is already present in the original
image; it is not a new result here.

The candidate changes only `append_byte`, function `f1`, among 22 functions.
When the workspace contains at least 64 bytes, it reads the fixed cursor at
offset 56 directly, writes the requested output byte, and then writes the
updated cursor directly. The order remains significant when output and
workspace views overlap. The complete original function remains the fallback
for a short workspace. All other 21 function documents remain unchanged.

`tools/hia_json_cursor_access.py` authenticates the complete 113,768-byte
parent source, checks the complete original helper, and requires an exact
inverse from the generated candidate back to the whole parent document.
The separate 114,569-byte HIA source lives under
`examples/hia_bootstrap/seed_front_cursor/`.

The motivating original calls are `reference-capacity` nodes 148 and 199
from run `49869637611`. They consumed 910,057 and 910,063 input bytes and
returned 1,940,300 and 1,940,301 bytes. Their original leaf CPU observations
sum to 840 ticks. The complete original 501-record journal was decoded and
checked before extracting the exact input/output pairs. These are two
different inputs from one closely related capacity workload family.

The source writes each canonical output byte through this helper, which
makes the fixed cursor access a concrete candidate for reducing repeated
calls. No function-level native CPU profile was collected, and the whole
840 ticks are not attributed to this helper.

## Semantic controls and retained setup failures

Three hosted tests passed. They cover 1,000 finite length/cursor/output-boundary
cases and 1,728 overlapping-view cases, comparing complete backing memory and
the return or trap result. They also check the complete parent inverse and
the single-function difference. These finite primitive models are not a
formal proof or native coverage of every failing input.

```sh
python -m unittest discover -s tests -p test_hia_json_cursor_access.py -v -f
```

Two initial hosted imports failed before any native execution or experiment
directory creation because this CPython `fcntl` module lacks the sealing
constant names. The correction uses Linux UAPI values 1033, 1034 and 15,
already used by the fixed repository observers. All four seals and exact
seal readback remain required. Both failures are retained; they are not
presented as successful trials.

## Original owners and actual native comparison

The single subsequent native experiment made **64 calls**: 44 construction
calls and 20 assembly executions. It used the original four native roots and
tools constructed from them. Source-to-Core conversion, projection, target
machine emission and ELF packing ran natively. Python authored the candidate,
constructed the observation requests and read their results.

Each call ran through the original 155,730-byte `hia-independent-subprocess`
image with the original 20-second child deadline, three-second termination
grace, 16 MiB stdout/stderr limits, and unchanged explicit environment and
address-space setting. Executables, stdin and requests were sealed. All
actual requests and complete 128-byte native receipts are retained locally.

The complete experiment ran under the unchanged public
`tools/hia_selfhost_process_owner.py`, with its fixed 180-second work and
three-second cleanup limits. Its actual result is `OWNED_PROCESS_COMPLETED`,
with the leader reaped, cleanup complete and final ECHILD observed. Inner
observer elapsed time was 67.976 seconds. This remains a component run;
it is not the complete cold qualification.

The 299 restored original source files match the fixed official source tree.
Four candidate source files are separately identified. Actual snapshots taken
before and after the run cover 314 source and input files; their complete
contents, file identity, mode, size, mtime and ctime match. The source-file
inventory also matches. This evidence applies to this new run and does not
supply missing original observations for an earlier experiment.

The original assembly ELF was rebuilt exactly:

| Product | Complete bytes | SHA-256 |
| --- | ---: | --- |
| Original assembly | 1,172,649 | `0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0` |
| Cursor candidate | 1,173,093 | `8a19ee2433fc3895792455bf75dd8ffc82563831f325d5a77ba9c92d78f2918a` |

Both products ran five alternating pairs for each original input. All 20
executions returned zero, captured and fsynced their complete output, and
reported their original direct child reaped. Every full stdout equals the
corresponding historical output, covering 38,806,010 observed bytes in total.
No native call was retried, trimmed or replaced after a failure.

The pure-data reader checks all 448 raw capture files, all 64 native receipts,
the complete 44-call construction data flow, both source snapshots, actual
alternating order, all 20 full-output comparisons, and every timing sample.
It performs no native execution.

## Timing: retain the disagreement between statistics

Ratios below are candidate/original; a value above one is slower. The complete
sample arrays and CPU observations are in `RESULT.json`.

| Original input | Original median | Candidate median | Ratio of medians | Total-time ratio | Median paired ratio | Faster pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| capacity-148 | 2.660575 s | 2.312082 s | 0.869016 | 0.930529 | 0.963629 | 3/5 |
| capacity-199 | 2.782811 s | 2.652656 s | 0.953229 | 1.055059 | 1.020983 | 2/5 |

The first input has a lower total time. The second has a lower ratio of
medians but a **higher** total time and median paired ratio. Its candidate
also has the larger maximum sample. Selecting only the two favorable
ratios of medians would misrepresent these observations. The CPU values
show the same disagreement: total-time ratios are approximately 0.930874
and 1.056574. These CPU measurements account for the waited native owner
and its reaped child; they are not the original leaf-only CPU ticks.

The result therefore supports a functionally preserved experimental
candidate and an inconclusive performance finding. It does not establish
a broad speedup or an improvement in complete cold-start elapsed time.
The original full cold run retains its deadline failure. Complete normal
source construction, installed entry, whole cold, delivery and other
platforms remain outside this comparison.

## Reproduction and evidence boundary

The component observer uses a source-only staging directory containing the
fixed original modules and the four identified candidate source files. Git
metadata and generated audit documents are outside that staging inventory.
Its private manifest supplies the exact original comparison inputs and full
expected outputs. The frozen source inventory rejects unrelated source
changes, and the unchanged outer owner keeps the complete experiment bounded.

This commit contains ordinary source, generated HIA, synthetic controls,
the data-reader code and a small aggregate result. It contains no original
cold artifact, raw packets, journals, requests, receipts or native streams.
Place the data reader alongside the retained component directory and local
comparison manifest to inspect those already-held observations. It is not
a mechanism for publishing or reconstructing a replacement raw bundle.
