# Guarded self-host compiler state reads

This is an isolated candidate rooted at the unchanged compiler in
`698bd5f47f69db2d588ca278a97a461fb1d14a62`. It changes only `state_get32`.
The original full compiler, author, tests, fixtures, limits and release inputs
remain byte-exact. Nothing here adopts the candidate for whole cold builds.

## Actual reason for the change

The original compiler's six actual dynamic-RX observations in run
`47183590090`, job `144529286768`, used the full original compiler and observer
bytes on an AMD EPYC 7763 runner. Of 2,872 instruction-pointer samples,
`next_token` was the leaf in 563, `state_get32` in 324, `keyword` in 292 and
`discover_blocks` in 222. These paused observations locate code; they are not
performance measurements. The complete original archive is artifact
`15764876161`, 30,479,051 bytes, SHA-256
`f2e104b8882db5ec1a93c20262f8784ce8debe11dd9a26b80421e94210c6c4f2`.

## Complete behavior and bounds

If eight bytes remain, the helper reads one checked little-endian word and
keeps its low 32 bits. Otherwise it reads exactly the original four positions
in the original order. The fallback uses four loop iterations; its shift
counts are exactly 0, 8, 16 and 24. It performs no writes and retains the
original first out-of-range byte trap. It handles short buffers and arbitrary
u64 indices; it does not rely on narrowing the helper's invocation domain.

An expanded original fallback plus a fast prefix was actually rejected at
8,199 operations, above the original 8,192 limit. The compact fallback yields
8,185 operations, 1,507 blocks, 127 functions, at most 14 block parameters and
904 values in one function. The original limits remain 8,192 / 1,536 / 128 /
16 / 2,048. The full inverse recovers every original HIA byte; the other 126
lowered functions remain unchanged.

The candidate HIA is 475,156 bytes, SHA-256
`18fac1326b86fc5817d8beb36b1c2f4e25588237344732417bdecc7d2cb8118b`.
Its actual native image is 642,046 bytes, SHA-256
`d8280daf9a85d5e714e4eb733d72d8589cf8edce4e352db0f71df06dc929569a`.

## Completed local component controls

Seven source and VM controls passed in 22.645 seconds. Five actual cross
builds reproduced both full original and candidate images, including a
nonzero initial workspace. The original and modified wrapper families then
passed all 964 actual compiler calls over 241 distinct source inputs: every
one of the retained 239 sources plus the candidate and its wrapper mutation.
The complete source, output and workspace bytes were compared, excluding only
the original observer's eight-byte elapsed-clock field. All 14 original
returned error codes remained present. This component used 69.407589536
seconds of its fixed 120-second work budget, followed by 0.001653045 seconds
of the original three-second cleanup budget, with ECHILD and no remaining
direct children.

The native byte/bounds matrix separately passed 4,695 pairs, or 9,390 actual
helper invocations: 4,348 returning pairs and 347 bounds-trap pairs. Its work
time was 10.518149487 seconds under 120+3. The initial observer source used a
u64 entry result; the original compiler correctly refused that input with
error 5 before any candidate helper was executed. That failure is retained.
Correcting the observer's entry to the required original u32 ABI left both
helper bodies and all 4,695 inputs unchanged. No returned workspace is
claimed after an aborting native trap.

## Remaining exact component gate

The workflow independently reconstructs the original compiler and observer
from all four fixed native seed roots. The comparison first reads every raw
differential pair. Sixteen separate ptrace controls then bracket 64 ordinary
calls in four rotated ABBA blocks for each of four cases: original and
modified compiler wrappers, each consuming the original self-host source and
the original fully renamed self-host source. Every compiler byte and every
observer byte must match the actual RX mappings both before execution and at
the exit event. No target registers or memory are written by that observer.

The primary measurement is the original observer's actual compiler elapsed
nanoseconds. Complete ordinary observer-execution wall intervals are also
retained. All four ratios, medians and geometric means are reported; no
selected fastest trial or timing-based rerun is permitted. Ptrace intervals
are excluded from timing ratios but included, with all reads and checks, in
the fixed owner's 180+3 component budget. The original whole-cold budget remains
180+3, and its full source/phase/archive/readback requirements remain pending.

Local ptrace capability is not presumed. The sixteen loaded candidate-image
controls, timings, and whole-cold qualification are separate claims; they
remain pending until their own actual terminal evidence is read completely.

## Retained first CI caller refusal

Run `47200568083`, job `144590721754`, on an AMD EPYC 9V74 runner passed
the source gates, original four-root construction, all 964 compiler calls and
all 9,390 boundary calls. The new ABBA caller requested a 240-second budget
from the original process owner, whose unchanged maximum is 180 seconds.
The owner correctly refused that request before launching any ABBA worker,
so that run contains no timing trial or candidate RX success. Its complete
artifact is `15773376036`, 30,272,222 bytes, SHA-256
`6562f9f445d0d9eeffa5f00a4933931005783da889180c823ebcf8130957ccc8`.

The corrected caller tightens its whole work budget to 180+3, including all
prechecks, complete raw reading and every one of the same sixteen mapped and
sixty-four ordinary calls. It leaves the original owner, all per-call limits,
the candidate and every native input unchanged. This stricter caller budget
is not an increase to either the original owner or the cold campaign.
