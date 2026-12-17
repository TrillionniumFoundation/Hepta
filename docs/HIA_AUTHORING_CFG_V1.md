# Explicit compiler-source decision threading

`tools.thread_hia_authoring_cfg` performs a narrowly scoped, opt-in source
transformation before an HIA compiler source is built. It is available to a
human or Agent choosing a candidate explicitly; it is not an automatically
enabled optimizer for user programs.

```sh
python3 -B -m tools.thread_hia_authoring_cfg \
  --source examples/hia_bootstrap/selfhost.hepta \
  --output /tmp/hia-threaded-compiler-new
```

The output directory must be new. It contains `threaded.hepta` and a
`manifest.json` that binds input, canonical Core, output, authoring tool bytes,
operation inventory and function/interface metadata. The command reads the
input once, structurally verifies an immutable snapshot, rechecks the result,
and checks the rendered assembly by parsing it again. It leaves generator
defaults and input bytes unchanged. An incomplete storage operation produces
no success receipt.

## Rewrite and preservation conditions

An eligible non-entry block contains no operations, branches on one of its
parameters, and passes only parameters on its outgoing edges. It cannot
target itself. An unconditional incoming jump becomes the same branch after
simultaneous argument substitution. A conditional incoming edge is threaded
only when its condition is the same immutable SSA value as the target's
condition; the traversed edge then determines the target arm.

The transformation refuses other incoming edge shapes and any rewrite that
would remove structural reachability of a retained block. It preserves the
operation-bearing blocks and their exact order, arguments and attributes.
Calls, reads, stores, traps, ownership operations and allocations are not
removed, duplicated, reordered or speculated. Parallel block parameters are
substituted simultaneously. Entry blocks and explicit loop structure remain
subject to the ordinary Core verifier.

Control-flow transition counts intentionally decrease. VM step budgets are
therefore not an equivalence claim. Structural admission and the test suite
do not constitute a general formal semantic-equivalence theorem.

## Measured source capacity

For the classic compiler source in parent `9fa7785b69d82d0c6d8d6532aabf4ce456bba6b9`:

| Quantity | Original | Explicit candidate |
|---|---:|---:|
| Functions | 126 | 126 |
| Blocks | 1515 | 1420 |
| Operations | 8141 | 8141 |
| Assembly bytes | 471232 | 458835 |

The original source SHA-256 is
`aa97df7c4e635a6723ed4074f1b794ec8a2beab920754d055b8181ed94ac5b8c`;
the candidate source SHA-256 is
`873de818f6467b8da54382dd975d45bc385e6b1c086bbc2143b017491942d670`.
The unchanged 128-function, 1536-block and 8192-operation ceilings leave this
candidate only 2 functions and 51 operations of headroom. Freeing 95 blocks
does not by itself resolve whole-compiler capacity or module interoperability.

## Validation and qualification

The source suite covers simultaneous parameter permutation, incoming-edge
conditions, entry/self-loop refusal, operation-bearing branch preservation,
resource/returned-loan behavior, immutable snapshots and output-path refusal.
Its independent finite-graph comparison includes divergence and compares
observable behavior rather than VM tick counts.

```sh
python3 -B tools/run_hia_unittest_gate.py \
  tests.test_hia_authoring_cfg \
  tests.test_hia_authoring_cfg_cli \
  tests.test_hia_authoring_cfg_review
```

The manifest states `SOURCE_AUTHORING_EXPERIMENT`. It does not assert native
cold qualification, default-generator reproducibility, release selection,
deployment or whole-product qualification. Any promotion of this candidate
must retain the original cold deadline and complete the actual source,
bootstrap, mutation and integration gates for the exact candidate bytes.
