# Explicit compact selfhost component

This development component authors a separate compiler source from the complete
current `examples/hia_bootstrap/selfhost.hepta`. It does not replace that source,
change a default profile, raise a capacity, or reuse a cold/release qualification.

The current source has 127 functions, 1516 blocks and 8169 instructions. The
private-result candidate has 127 functions, 1497 blocks and 8058 instructions,
within the same 128 / 1536 / 8192 limits. Its rendered assembly is 463304 bytes,
SHA-256 `cfc1c3216996f55de9f8dde8718f56b0f2aa36261c8340230d61df7ad09ff022`.
The 39-block and 134-instruction headroom is an intermediate capacity gain; it
does not yet admit public borrowed-byte exports.

`tools/generate_hia_selfhost_compact.py` first verifies the actual current source,
then computes private scalar return liveness through calls and closed CFG edges.
Public `f0`, explicit exports and resource-return contracts remain roots. It
removes 89 unobserved private scalar results, 111 now-unused total scalar
operations and 19 equivalent empty terminal blocks. All calls, reads, writes,
ownership operations, checked operations and other possible traps remain in
order. The resulting Core and rendered assembly are independently verified.
The transformation does not promise identical interpreter step counts or an
unchanged ABI for private functions that were never public entry points.

Six executable controls in `tests/test_hia_selfhost_compact.py` compare public
results and resource effects, preserve transitive/loop values, preserve checked
overflow and recursive call-budget failures, and retain uncalled public exports.
They also verify that the original input document is not mutated.

Run the component controls with:

```sh
python3 -B -m unittest tests.test_hia_selfhost_compact -v
```

Run native qualification in a new explicit directory outside the source tree:

```sh
python3 -B -m tools.qualify_hia_selfhost_compact --output /absolute/new/evidence
```

The qualifier constructs a fresh hosted B0 and executes B1, B2 and B3. It requires
complete B1 = B2 = B3, including a nonzero workspace preimage. It separately
modifies code-generation source and requires M1 != M2 = M3 != B3. The new B3 must
rebuild the complete retained compiler source to the observed current 646696-byte
image `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`, then
match the current compiler's complete sample output and execute sample inputs
with output canaries. These are requirements, not claims that an unrun native
qualification passed. Every stage retains actual native receipts and checks its
source manifest again before and after execution.

The separate seed builder records direct tail self calls with zero or more
results. The original scalar-only receipt expression indexes `out[0]` and cannot
describe this candidate's zero-result calls. Its existing implementation and
historical qualification are unchanged.
