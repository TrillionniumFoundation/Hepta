# NDU root decision as an explicit HIA operator

This example compiles `root_action(draw:u32, threshold:u32) -> u8` through the
ordinary HIA assembly/Core, verification, encoding, evaluation and adoption
route. It returns WAIT (1) for unsigned `draw < threshold`, otherwise SUBMIT_0
(4). The caller supplies the draw and approved control parameter.

The independently qualified threshold is **427465620**. Its exact probability
under a uniform u32 word is `106866405/1073741824`. The two fixed archived laws
admit precisely the u32 thresholds from 0 through this value; K+1 violates both
risk budgets. See the
[source-bound mathematical result](https://github.com/TrillionniumFoundation/hepta-private-ci/tree/d1f864c698762f3e12fe99342609dc7a3e77a804/research/wsp_continuation_20261225_3b67/root_coin_math).
`MATH_BINDING.json` binds the original result and full rational evidence bytes.

## Observed native qualification

The isolated run used byte-identical dependencies recorded in `SOURCE_PINS.json`,
including the published owned-lease implementation. All 20 explicit native
boundary calls passed, covering K-1, K, K+1, 2^31 boundaries and 2^32-1 for K=0
and the approved K. Restoring the control argument 0 → K → 0 at draw=0 returned
4 → 1 → 4. Slot rollback retained the same operator image; a stale epoch request
was rejected. Active leases were zero at completion. Elapsed time was 19.321884
seconds. `SUMMARY.json` records the measured cases and limits.

The separate constant-K variants intentionally change behavior. Ordinary
equivalence evaluation returned `incorrect`; adoption rejected them with
`E_HIA_EVALUATION_REQUIRED`. Policy improvement therefore belongs in a separate
quality-approved parameter transaction, not in an equivalence-preserving code
optimization claim.

To repeat the disposable native qualification, run `qualify.py --source-root`
with the pinned Hepta checkout and `--output` with a new output directory.
`generate.py` recreates the modules from the authorized private source policy;
the checked-in modules are sufficient to run qualification directly.

Current programs use `root_coin.hepta`, `root_coin.core.hepta`,
`baseline_k0.core.hepta` and `constant_k32.core.hepta`. Their source bytes are
unchanged. The frozen `PARAMETERS.json` retains its original logical names and
hashes; both current qualification drivers project exactly those four registered
names to the canonical paths and still verify every original byte count and
SHA-256. New reports include the logical-to-physical source map. The generator
emits canonical names directly in newly generated parameter manifests.

The qualification summaries above remain historical observations. To reproduce
their exact driver and filenames, obtain this example's frozen files from Hepta
`efc25976cddc127aca6ec763aea404a723adc7e1`. Current drivers produce new results
bound to the current source and installation; previous PASS records do not
qualify the migrated tree.

## Integration contract

The caller must bind the policy, K, deterministic continuation, legal actions,
root identity and generation together. A draw must be uniform and conditionally
independent of the future environment, sampled once at the episode root, and
persisted with the invocation identity before execution. Persist the decision
before advancing the environment; an uncertain operation must never resample.

This example does not implement the random source, durable episode coordinator,
atomic policy/parameter publication, or full resident quality gate. The root
coin is a new control scalar, not an edit to the original 159 deterministic
weights. Source NDU calls exclude the physical cost of RNG, persistence and the
gate. The qualification is neither an exhaustive u32 test nor a production
deployment. Private run logs and native binary hashes are retained separately;
no production checkpoint, service or order is changed by this example.
