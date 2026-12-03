# Bounded compiler line discovery: isolated candidate

This candidate starts from `6cd7e2d241c5a99c9829954d615a26b2ad27ec42`.
It is not activated in the common package and does not close the original
180-second cold campaign. The complete original compiler author, source,
historical tests, fixtures, and limits remain unchanged.

`discover_blocks` scans complete eight-byte words only inside the source
extent. A Boolean zero-byte predicate detects a newline after XOR with the
repeated newline byte. A possible newline ends the word scan; the complete
original byte loop then locates the first actual newline. Short tails use the
same byte loop. The detector is not used as an exact per-byte position mask.

Within this one function, constants 0, 1, and 8 and the immutable source length
are bound once. The unused initial assignment to `scan` is removed; every
original outer-loop body assigns it before any read. The complete inverse
restores the original expanded Python AST and all 474,960 original HIA bytes.
The other 126 lowered HIA functions are unchanged.

## Original bounds and retained failed attempt

The first straightforward word-loop prefix produced 8,215 instructions. The
actual original native compiler rejected it with error 54 at the unchanged
8,192-instruction limit. That failed observation remains retained separately.
The candidate in this directory uses 8,189 instructions, 1,505 blocks, 127
functions, at most 15 block parameters, and at most 904 function values. The
original bounds remain 8,192 instructions, 1,536 blocks, 128 functions, 16 block
parameters, and 2,048 function values.

## Observations before this commit

The seven source tests passed, including 3,736 original/candidate HIA VM scan
cases and an exact finite-state check covering all `2**64` input words. The
latter enumerates all 256 byte values at each position over all reachable
borrow/seen-zero/detected states. There are 5,376 state transitions; merging
identical states preserves every fact that can affect a subsequent byte.

Eleven native construction/cross-compilation calls passed. The original and
candidate reproduce the complete original compiler, reproduce the complete
candidate compiler, and preserve the original wrapper-mutation fixed point.
239 distinct original naming/refusal and scan-boundary source inputs produced
956 actual native calls across both original and mutated wrappers. Every pair
matched the full output buffer and full workspace, including all observed
refusal codes. These are finite component observations.

The separate native input builder also passed: all four fixed original native
seed programs performed assembly, projection, backend emission, packing and
observer emission. Its B0 then performed three native self compilations with
complete B1/B2/B3 equality and the original `acb6478d...` B3 image. The emitted
observer equals all 1,107 original observer bytes. This construction has its
own original 180+3 process budget and is not the sixty-phase cold campaign.

The local 64-call timing experiment retained all four ABBA blocks for each of
four cells. Median native speedups were 1.04347 and 1.03975 for the original
wrapper on normal and fully renamed selfhost input; the mutated wrapper gave
1.02601 and 1.06150. A 1.36391 individual ratio is retained in the raw values;
no fastest trial was selected. The local executor's previously observed
ptrace denial was not retried or bypassed. The sixteen independent RX mapping
controls of a full 80-call comparison remain pending. These measurements do
not qualify that full protocol or imply any whole-cold speedup.

## Reproduction and next diagnostic

The dedicated workflow freezes its exact commit, runs the source tests, builds
the original compiler from the four unchanged native seeds, and reruns all
956 comparisons. It then derives the 127 original compiler function ranges
from the actual complete compilation workspace and attempts six bounded IP
observations of the original B3. No candidate timing is mixed into that
diagnostic.

For the diagnostic, the unchanged observer's successful `mprotect` transition
must be observed. Every compiler byte is compared in the actual anonymous RX
mapping before execution and again at the exit event. All observer ELF bytes
are also compared before and after. Source, output and workspace match the
complete original observation; only the eight-byte elapsed-time field differs.
RIP samples and bounded RBP caller chains retain raw offsets as well as names.

The six-call diagnostic is bounded by 120+3 seconds; each target retains
10 CPU seconds, 256 MiB address space, 8 MiB stack and a 20-second wall bound.
The original observer sets its own 16 MiB file limit. Separate stdout/stderr
memfds have an immutable 8 MiB extent, so the capture cannot grow beyond that
bound. This preserves the original physical observer instead of modifying its
entry code to fit a different component's limits.

The next decision depends on actual instruction/caller distributions and the
original whole-cold gate. This source remains an isolated candidate.
