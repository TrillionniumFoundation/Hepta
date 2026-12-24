# Finite, costed same-Core machine-plan experiment

Run on an actual Linux x86-64 development host with the repository's usual HIA Worker dependencies, Python, GNU ld and jsonschema:

    python experiments/hia_machine_plan_macro_lifecycle/run.py /tmp/hia-plan-experiment-new

The output directory must not already exist. The experiment uses the real
`HIAAgentService`, current tool schemas and public tool client (no stubbed
compiler, proof, native runner, clock, workload, or NDU provider). It persists
full requests/responses, proof assumptions, measurements, and exact ELF files
to the output directory, then deletes the isolated Worker state. It refuses a
dirty tracked checkout, binds the script, checkout, and discovered installation
identities, and preserves the observed failure record if the admitted workload
fails. No external model, service endpoint, slot adoption, or deployed rollback
is called.

The frozen Core is a small wrapping u8 function with sixteen redundant zero
additions. Each v5 plan lowers exactly that same Core. The fixed plan uses
default stack locations; the two explicit alternatives assign legal leaf
registers or callee-saved registers and choose bounded immediate encodings.
All must pass real subject-bound lowering verification, emission and encoding
reverification, plus the independent exhaustive 256-input return-value oracle
on the original reference VM and actual emitted shared object. Native
measurement repeats each input 16 times with two warmups. The intentionally
overlapping x/increment assignment and an exact wrong-plan receipt substitution
must both fail; the invalid plan is declared optimistically cost-free yet kept
outside the utility input. These checks are finite and conditional, not a
theorem of universal native refinement.

For each frozen horizon (1, 64, 4096 complete workload batches), use the real
ordinary finite whole-budget controller. Costs are measured proof, emit,
encoding, evaluation and a **local** incumbent re-emission/reverification
rehearsal, plus measured per-batch native call latency times horizon and a
declared 100 ns/ELF-byte time-equivalent size price. Repeating the transition
for a prospective fresh reproduction is a forecast; retaining the incumbent
starts with the already-qualified artifact. The measured max-minus-min fixed
batch latency is a conservative alternative uncertainty term, not a calibrated
confidence interval. Initial search, failed controls and controller costs are
retained as observed sunk costs. Both the real ordinary and real native macro
API receive identical state; the latter must explicitly BLOCK without the
original source-bound bridge. Native NDU is not substituted or evaluated.
The selected high-horizon plan is exercised again against the fixed plan; the
whole-horizon forecast is not falsely reported as measured elapsed benefit.

An initial local run on #1390 (`1df0c41da797a47f6c62732482bec9052414620f`) selected
fixed at all horizons. The three actual ELF files were 13,720 bytes each;
their .text section sizes were 726, 532, and 560 bytes (separate observation,
not substituted for the ELF-byte objective). Candidate native batch sums
were 2.315, 2.330, and 6.070 ms respectively; the measured baseline drift was
4.794 ms and fresh alternative proof/build/evaluation/restore forecasts were
8.490 and 9.025 seconds. Fixed-vs-fixed follow-up had 2.702/3.254 ms batch sums,
showing timing noise directly. All four evaluations completed the exact
256-input domain (+16 measured native repeats per arm), and both invalid plan
controls refused. Native bridge absence was reported. Timing numbers are one
historical local sample, not stable constants, a production benchmark, or a
claim that NDU beats deterministic scalar ranking.

This composition is a reproducible bounded negative-result experiment toward
macro plan scheduling. It does not prove NDU advantage, learned agent behavior,
global compiler optimization, cross-architecture dominance, native self-host
closure, or production admission. A genuine source-bound NDU bridge and
independent repeated measurement across broader workloads remain required.

`local-observation.json` contains the sanitized repeat of the experiment with
explicit non-overlapping lifecycle wall-cost accounting. All three ELF hashes
matched the initial run exactly; the repeated latency samples changed, as
expected, and all three horizons again retained fixed. This repeat preserved
92 real tool requests/responses and 32,768 measured native calls in the full
local record. The source-bound language registry, 2,103-file self-host support
contract, 16-group caller inventory loader, and 51 existing macro policy tests
also passed without modifying the installed compiler or its source support
identities. The sanitized JSON binds the complete local files by SHA-256
without republishing ephemeral artifact URIs or host paths.
