# Native record owner on four CPython versions

This change qualifies the existing `VerifiedProgram` record owner on actual
CPython 3.11, 3.12, 3.13 and 3.14 runtimes. It does not activate a distribution,
replace the retained verifier/decoder/runtime providers, or qualify whole-native
delivery or full cold reconstruction. The explicit host-binding distribution is
a separate integration step. The default command wheel and original reference
source remain unchanged.

## Runtime semantics, observed before compilation

The builder inspects the actual generated dataclass metadata without calling its
generated method bodies. The existing HIA wire policy numbers `12` and `14`
remain semantic profiles with exactly their original ABI admission rules. The
carrier supplies the observed profile; it does not choose the record control
flow. The same process records the real `_DataclassParams` constructor shape,
public replacement protocol, frozen-slot closure owner, and generator primitive
behavior. The compiled extension exposes its captured profile for build readback.

Maintenance releases can change behavior within a minor version. An actual
3.13.5 observation retained the iterator after closing an unstarted generator;
3.13.18 released it. The builder therefore observes this lifetime directly. It
also observes the deprecated three-argument `throw` warning. CPython 3.11 uses
the original normalized type/value/traceback C APIs to preserve the same raised
exception instance across HIA effect boundaries.

Two additional generator decisions are authored in HIA under `HIAVGQ01`:

| Profile | First resume | StopIteration thrown before first resume |
|---|---|---|
| 1 | Consume the supplied iterator | Re-raise the supplied exception |
| 2 | Obtain the iterator again, then consume it | Re-raise the supplied exception |
| 3 | Consume the supplied iterator | Raise RuntimeError with the supplied cause/context |

The new owner shares the original report operation tables and adds only the
entry transitions. Its independent ABI gate checks all three profiles, each
effect failure, finite iteration/yield paths, throw states, cross-wire state
refusals, literals, and request/output/workspace canaries. The original P/H/S/R/X
ABI gates, including their refusal of wire values 11 and 13, are unchanged.

## Actual local results

All four runtimes completed the same 14 commands and 12 gate reports:

| Runtime | Record profile | Generator profile | Report pairs + coupled | Replacement pairs | Public pairs / original tests in each lane |
|---|---:|---:|---:|---:|---:|
| CPython 3.11.18 | 12 | 3 | 312 + 24 | 182 | 15 / 21 |
| CPython 3.12.14 | 12 | 1 | 312 + 24 | 182 | 15 / 21 |
| CPython 3.13.18 | 14 | 2 | 319 + 24 | 198 | 17 / 21 |
| CPython 3.14.10 | 14 | 1 | 312 + 24 | 198 | 17 / 21 |

Each run also retained the original 1,268 record pairs, 512 record ABI calls,
10 private controls, payload/state gates, report ABI and replacement ABI gates.
The new generator gate executed 6,572 native calls across 144 paths, 12 throw
paths, 624 effect fault controls, and 62 refusals. Each native lane executed zero
old record bodies. The original public test file was unchanged.

The four builds produced the same 350,331-byte HIA image:
`a515d58cd53ce956837b9706160d3c4b8951746dcef16290ad758731a1b54c02`.
Its checked-in HIA source is 352,678 bytes:
`7d736f21fb2feb8256deb3fbe0f0adf737dddef6783ba1b722d474267fc2c1d3`.
The local compiler is the existing pinned 641,344-byte B3,
`acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
These local runs reused that compiler; the expanded CI matrix separately rebuilds
B1/B2/B3 through the same existing B0 boundary and byte pins.

The full reports, all 29 source inputs, actual Python binaries and headers,
dataclass source, C compiler, observed profiles, compiled extensions, native
compile receipts and logs are retained in
`docs/evidence/native_record/four-runtime-cpython{311,312,313,314}-components.json.gz`.
`four-runtime-local-results.json` records each archive identity and source map.
At this commit the new four-version CI is configured but has not yet executed;
these are local results, not a claim about a later CI run.

## Retained failures and measurement isolation

The first 3.11 and 3.13 runs failed the original report comparisons at the two
generator differences above. A first source construction duplicated too many
tables for the original B3's 1,536-block limit. It was replaced by shared HIA
tables; no compiler or qualification budget was enlarged. These attempts are
retained in `four-runtime-development-failures.json.gz`.

CPython 3.11 also exposed a measurement boundary issue: an earlier reference
generator in an exception/namespace cycle could be finalized during an allocation
in a later native observation. Its finalization entered the old generator code
and correctly tripped the zero-old-body counter even though the two observations
were equal. The runner now retires the completed reference namespace and collects
its cycles before enabling the native-lane profiler. The differential assertions,
zero-old-body assertion, fault enumeration and native-lane observation are intact.
No production generator garbage collection is disabled.
