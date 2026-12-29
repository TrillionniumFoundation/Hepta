# One HIA row program, two HIA-generated Linux executables

[The earlier execution test](RUN_PRODUCTS.md) uses two public hosted
object emitters for Linux and a separate HIA-generated A64 arithmetic
leaf. This experiment has a different entry point. It adapts each fixed
scalar source to a private HIA three-buffer program. The same v2 text
then drives both the HIA x86-64 and HIA AArch64 compilers. Each compiler
writes its own Linux executable, including the caller.

## Reproduce

Use ROOT at `a3b05d17d91020620cb13b0b07c62a414d56752e`, WORD at this
directory and the previous Python environment with Z3 4.15.4. The proof
command runs without QEMU, executable output or an earlier binary seed.
The second route additionally requires a Linux x86-64 test host and
QEMU AArch64 user mode 10.2.1. Run without HEPTA selectors in a private
scratch directory.

```sh
python3 -IB "$WORD/run_rows.py" --hepta "$ROOT" --prove-only > rows-proof.json
```

For the combined route, first complete the [text bootstrap](COLD_WORD.md)
in NEW. Reuse that directory if available. The combined driver rechecks
the proofs before any generated code runs.

```sh
python3 -IB "$WORD/run_rows.py" --hepta "$ROOT" --text-only "$NEW" > rows-execution.json
```

## What changes from the original scalar ABI

[The v2 source](word_rows.hepta) is executable HIA for gray8. Its
`f0(readbuf,mutbuf,mutbuf) -> u32` accepts 1 to 1,024 complete rows.
Each argument occupies eight little-endian bytes and must already be
within its unsigned type. All lanes of a given input program have the
same width. The fixed inputs have one, three or six arguments, so row
strides are 8, 24 or 48. The program returns one little-endian u64 per
row, with the returned byte count as its status. Empty input, incomplete
rows, excessive row count, insufficient output space and an out-of-range
lane produce status 4294967295. All rows are scanned before any output
store. The third buffer is unused.

The [driver](run_rows.py) uses the original word admission rules. It
specializes two constants in f0 and regenerates f1 from each verified
scalar Core. This is a hosted source adaptation step. Each resulting
v2 program must match the predicted source digest. The bridge can be
reviewed as a small set of arithmetic changes.

| Source operation | Adaptation | Checks in the 43 fixed programs |
| --- | --- | --- |
| Narrow unsigned checked division | Zero-extend both inputs to u64, divide, truncate the quotient to its declared width | 5 rewrites, positive constant divisors and bounded quotients |
| Checked narrowing | Use a wrapping cast only after the original unsigned upper-bound calculation proves the destination range | 3 rewrites, two gray8 variants and channel |
| Bitwise complement | XOR with the all-ones mask of the source type | 1 rewrite in invert |

Loads, input checks and zero extension of results are part of the new
row ABI. In particular, the two six-argument fixtures no longer exercise
Windows stack slots. The single-row meaning remains comparable to the
earlier tests.

## What the solver checks

For each program, the actual numbered HIA functions are re-parsed. The
original scalar semantics come from the existing unsigned evaluator in
[check.py](check.py). A separate evaluator reads f1 at its declared
bit widths. The query asks whether any typed input or permitted starting
offset can produce different results, trigger a modeled trap or cause a
load to miss its expected eight-byte lane. The f1 model assumes a complete
row in a valid read-only buffer, with each lane already zero-extended.
Every query must be unsatisfiable. Unknown and timeout fail the run.

Three separate integer queries check arithmetic consequences of f0's
preconditions and loop invariants, one for each stride. They cover scan
and output offsets, request size and return length. The formulas assume
the stated preconditions and induction hypotheses. They do not derive
the complete control-flow semantics of f0. There is no proof here of an
entire executable, its compiler, memory mapping or host runtime.

The 43rd program changes the rounding constant to 32639. Its f1 must
agree with that altered scalar program. An additional satisfiable query
must distinguish it from the original at 32640, returning 0 instead of 1.
The proof report includes the source and adapted Core hashes, each changed
operation with its bounds, and SMT query identities.

## What executes

The test verifies all 73 retained products. The HIA normalizer emits
compact v1 for the HIA x86-64 compiler. The HIA indenter converts the
same compact program to numbered v1 for the cold ARM64 compiler. The
host compares this source to the verified representation, independently
checks the A64 packet, code, object and complete executable, and requires
the x86-64 image to match its predetermined complete digest.

[The identities](rows_expected.json) were calculated in advance by
evaluating the existing HIA tools with a separate V8 implementation.
Every request and expected response is bound alongside its source and
executable identities. The identities alone cannot demonstrate execution.
Only the combined mode launches the resulting products. Neither a C
compiler nor an external linker supplies the executable bytes.

* Native Linux x86-64 runs 43 fresh executable images through 330
  processes. Rejections require exit 2 with empty stdout and stderr.
  Recovery is observed on fresh invocations.
* Linux AArch64 user emulation runs 43 fresh images through 373
  arithmetic requests. The caller sends complete output and work regions.
  The observer checks canaries, the unused suffix, unchanged output on
  refusal and a valid repeat within the same guest process.
* Each side checks 201 malformed requests and the 1,024-row upper
  boundary. AArch64 additionally gets 43 requests with one byte too
  little output space. The x86-64 stdin adapter has fixed output capacity.
* The 1,931 positive returns hash to
  `8a1ee86bcbe7b8fd56cf0a26ad2eecf4b9b0b666ecd2e68419190eacffdfdab3`.
  Appending the counterexample result gives
  `c09f7b36c8a8dafab125a87935423d81b0379f49c8cd0e39fba7a9cb275dc726`.
  These exclude boundary repeats, refusal cases and recovery calls.
  [Independent formulas](check_returns.mjs) predict both results.

This protocol does not qualify a general Linux scalar ABI, a mobile OS
loader, an installed release or deployment. The checks compare behavior
and byte identities. They make no relative performance claim.
