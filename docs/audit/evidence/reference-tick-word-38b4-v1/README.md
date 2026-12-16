# Reference VM fixed-header tick candidate

This is a separate ordinary source candidate based on Hepta commit
`352d4edc034859c31fc18eb33c47b36e7d79ee65`, tree
`6af70ab8737fd0326fb34ca4b0a5728c84902939`.
It changes one VM function and records a bounded native component comparison.
It does not change a cold driver, an authority rule, a qualification budget,
or the result of the original failed cold run.

## Change and source identity

The actual original cold bundle already selected the guarded-word reference
VMs. Their existing `uint`, `get` and `write` optimizations are the parents of
this change, not a new result in this candidate.

Both new profiles replace only `f37`, the `tick` helper, among 86 functions.
When the workspace contains at least eight bytes and the input contains at
least sixteen bytes, the helper reads and writes the fixed counter word and
reads the fixed limit word directly. It still increments with the same u64
arithmetic, writes the counter before reading the limit, and returns the same
comparison result. The complete original helper body remains the fallback
for short buffers. All other 85 function documents are unchanged. The module
name distinguishes each candidate profile from its original parent.

`tools/hia_reference_tick_access.py` pins both complete parent sources,
checks the entire original `f37`, authors the three guarded word operations,
and requires an exact inverse back to the complete parent document. Its
checked-in HIA outputs are under `examples/hia_bootstrap/cold_reference_tick/`.

The motivating original observations reported 130,013 and 70,019 charged VM
steps on two distinct inputs. A third slow observation uses the exact same
input and output as the second; it is not counted as another workload.
The step counts establish that the accounting helper is frequently reached.
They do not establish its share of native CPU time: no function-level CPU
profile was collected.

## Hosted semantic controls

The actual old and new tick authoring bodies were compared with bounded
primitive models over 35 counter/limit pairs and 180 input/workspace length
pairs. These include u64 wrap, zero and ordinary limits, the ten-million and
thirty-million boundaries, short-buffer failures, the counter write before a
later input failure, and unchanged trailing workspace bytes. Both complete
parent inverses and the one-function-only difference were also checked.

The command below passed all three tests. The 215 finite model cases are not
a formal proof or a claim of native coverage for every failing input.

```sh
python -m unittest discover -s tests -p test_hia_reference_tick_access.py -v -f
```

## Actual native construction and full-output comparisons

The observer `tools/observe_hia_reference_tick_native.py` used the four
unchanged native roots and tools constructed from them. Source-to-Core
assembly, projection, target machine emission, kernel linking and ELF
packing all ran natively. Python authored the candidate and observed the
experiment; it did not generate target machine code.

The observer verified 284 restored original source files against the fixed
official source tree and separately recorded the five candidate source
files. This is an identified source closure, not a claim that a partial
restoration is a clean complete repository checkout.

The component observer runs from a source-only staging directory containing
the original source modules and its five candidate source files. Its
inventory rejects additional files; Git metadata and the generated audit
summaries belong outside that staging directory. It is not an entry point
for qualifying a whole repository checkout.

Both original guarded-word VM images were rebuilt exactly, matching their
complete historical 721,640-byte ELF identities. Both candidate ELF images
contain 723,558 bytes. The complete identities are in `RESULT.json`.

There were 48 construction calls and 24 VM executions, all 72 returning zero
with empty stderr, no timeout and no retry. The fixed component work limit
was 180 seconds, with a 20-second limit per native call and a three-second
cleanup allowance. Actual observer elapsed time was 51.709 seconds. These
limits did not alter a VM step budget, a cold qualification gate or a
product resource budget.

This component observer supplies its own 180/20/3-second limits; it does not
reuse the complete cold owner. The inherited development helper normally
uses 30 seconds per call and is overridden here with 20 seconds. The source
inventory was captured at the start, with no complete source snapshot at
the end. Executable bytes were compared before and after each call. The
observed run does not prove physical source immutability across the run or
complete descendant cleanup with ECHILD. Later data readback cannot supply
either missing original observation.

Every VM execution used one of the two exact original inputs and produced
the complete expected 160-byte historical output. The comparison covers
the entire output, including the original step count and resource ledger.
The original ten-million-step input budget remained unchanged. The owned
profile ran five alternating old/new pairs for each workload. The
export-30m profile ran one pair for each of these same inputs; no
thirty-million-step workload was measured. A separate data readback
verified all 216 captured input/stdout/stderr files and all 24 full-output
comparisons.

## Observed local timing

The following values are medians of five actual alternating pairs for the
owned profile, on the same host. Complete sample arrays are included in the
small result summary.

| Original workload | Original median wall time | Candidate median wall time | Wall-time change | Child CPU change |
| --- | ---: | ---: | ---: | ---: |
| 130,013 charged steps | 1.367320 s | 1.303939 s | -4.64% | -4.42% |
| 70,019 charged steps | 1.295963 s | 1.250146 s | -3.54% | -3.58% |

These are small local observations with visible sample variation. They do
not establish a stable platform-wide speedup, the CPU share of `tick`, or
an improvement in complete cold-start elapsed time. The original cold run
`49869637611` retains its recorded deadline failure. Complete normal-source
construction, installed-entry, whole-cold and delivery qualification remain
outside this component result.

## Evidence boundary

This commit contains ordinary source, generated HIA, finite synthetic
controls and this small summary. It does not contain or upload the original
cold artifact, packets, journals, raw native streams or a replacement raw
bundle. The observer accepts a separately supplied local comparison
manifest and retains complete streams locally. A failed call aborts the
experiment; it is not retried or replaced with a narrower observation.
