# Cold qualification of the BSWAP candidate set

On [59c2515](https://github.com/TrillionniumFoundation/Hepta/commit/59c251565f04a7d4ad579485ca6c15f2afb0cd8e),
the original eleven cold checks finished in 144.159 seconds against the
180-second deadline. The reviewed compiler executable was reconstructed
from the flat image before this new cold run. Each of the 54 fresh
ordinary builds matched its selected v3 counterpart, including every byte
of each candidate image and runtime manifest. The [matrix](matrix.json)
records 486 native commands. The host verified and published the output
in private directories. No production service changed.

The [171 tests](tests.json) comprise 91 regressions and the 80 tests
shared by both [encoder routes](encoder.json). The two sets of 80 test
IDs are identical. Each route observed 94,877 native encoding operations
with no retained encoding entries. The dedicated cold selection also
passed loaded and fresh Worker release checks for repeated and depth-four
scalar calls. The shared route used the explicit development selector.

The [consumer trial](consumers.json) accepted all roles, executed the linked
program with exit 37 and refused a malformed link with exit 2. The command
[boundary checks](bounds.json) cover 108 successes and 275 silent refusals.
[Fault controls](controls.json) cover 34 further refusal cases.

Run `python3 -IB experiments/hia_native_candidates/59c2515/check.py`
from a checkout containing these observations. To reproduce a fresh
selection use the [parent procedure](../README.md). Run-specific cold,
time and builder digests vary. The evidence excludes production
activation, Rust MCP qualification and arbitrary program equivalence.
