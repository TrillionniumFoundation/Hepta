# Cross-building the two HIA tools

Run the following commands in the same isolated checkout described in
[WORD_INPUT.md](WORD_INPUT.md).

```sh
python3 -IB cross_tools.py --hepta "$ROOT"
python3 -IB android_tools.py --hepta "$ROOT" --compiler "$X" --prove
```

## Original sources

The first check builds the **tools themselves** for Linux AArch64 using
the hosted reference API. The parser exports f0. The emitter additionally
exports scalar helper f5 under the default scalar visibility rules. This
is a reason to avoid integrating these objects as-is into a larger image.
The narrower Android v9 profile omits checked division. Its refusal of the
original emitter remains an explicit regression check.

## Optional source composition

The second check keeps both hosted producers unchanged. It assembles a
separate HIA source in memory using seven exact, single-occurrence edits
to the pinned emitter and appends the function in `word_quotient.hepta`.
The additional buffer argument makes f5 internal. The four divisions used
for range analysis and decimal archive sizes now call f25, which has the
same internal visibility. The added argument is never accessed by either
helper. No instruction selector for the scalar leaf has changed.

The script requires the new HIA text and the x86-64 executable to match
their own pins. It replays 294 results and 265 refusals against the original
traces on x86-64. It separately re-emits each tool twice for the explicit
borrowed-byte Linux and Android targets and requires identical ELF files
for each pair. Only f0 may be public. The ABI uses three borrowed buffers
and one u32 result, with a maximum extent of 32,768 bytes per buffer. Imports
are limited to abort and memset. The test does not link or run AArch64 code.

## Quotient invariant

The zero-divisor branch traps. For a positive divisor D, after k numerator
bits the prefix P equals Q times D plus R. Both Q and R are below 2 to the
power k, and R is nonnegative and less than D. At k zero all three are
zero. Each step reads one more bit b and forms T equal to twice R plus b.
The next quotient bit is one exactly when T is at least D. This bit is
appended to Q, and D is subtracted from T only for that case. Consequently
the new prefix is twice P plus b and the bounds hold for k plus one. The
counter decreases from 64 to zero. At the last step P is the entire input
and R is still strictly below D, so Q is its integer quotient.

With the solver option, `word_quotient.py` rechecks the actual helper's Core
control flow and interprets the step symbolically. Its obligations cover
the entry trap, safe shifts, prefix bit selection, the exact widened step
and both arithmetic induction cases. The arithmetic argument and fixed-case
replays do not prove the semantics of the whole compiler, machine lowering,
host ABI or loaders.

## Recorded checks

The [direct hosted attempt](cross.json) includes the original Android refusal.
After explicit substitution, the [X](android-X.json) and [FRAMES](android-FRAMES.json)
reports agree except for the bootstrap compiler identifier. All six
solver checks completed. Each Linux x86-64 replay compared 294 outputs and
265 refusals. The ARM64 objects were generated with the hosted API here.
These runs supply no device execution result.
