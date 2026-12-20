# HCSN native phase-cache and boundary exponential subset v1

Status: SOURCE_ONLY. This delivery constructs HIA text and checks JavaScript
syntax and a local HIA source graph. It executes no HIA instruction, Python
reference, VM, native compiler, model, optimizer, external job or provider call.
The existing five-mode projection, State kernel, HF10 readout, compiler,
schema defaults and numerical gates are unchanged.

## Fixed source boundary

The integration base is public Hepta
21c0ee046bbad0644045cd7c2e2bf02499709567, tree
eed03a6ce5c6d7023493c6ae877849e0269ab878. Its original B1-B10 generation
has a separate actual receipt; that receipt does not qualify this addition.
The whole-model definition is the unchanged 18,313-byte hcsn_qvi.rs,
Git2494aed61430e9b3b712dd669d8b1e8de253cc67, SHA256
dd67a32894130ac8ea3eac4e6252ba662015fcd0bce209b972b763ed056fed28.
The private-ci main update to dd25ea... reported by root did not change that
Neuron/State/NDU domain; this proof binds the exact file, not a commit message.

The prior scalar source is expm1_negative2_v1.hepta, 5,971 bytes,
Gitc48ade85672565a442f2d22fa72d78f8f09e8841, SHA256
21dda80454d5d5f2b8eed41361e2b10d0374fddf1f6b3cc5f0ed7cf987a16dda.
Its two private functions are copied with function-identifier renames only.
Its finite domain [-2,0], tiny branch, coefficient words, separate RNE
operation order, projection and bound 2^-46 remain unchanged. The scalar's
historical 39-call comparison source is preserved, not relabeled as run.

The unchanged State f_le and full f_validate bodies are copied verbatim.
A boundary-only check does not replace the original 400-word finite,
boundary, nonnegativity and unit-mass checks.

## What this addition computes

Operation 1 creates the 92-word cache once: k, call_scale, call[40],
psi[40], waiting[8], delta, missing. No learned parameter or model state
is accepted by this operation.

Operation 2 accepts the full current State400 plus the k word from that
cache. It recomputes only the fixed kappa word and requires exact word
equality. It emits eight arguments, eight hits and eight expm1 values.
It does not rebuild the 92-word cache per step.

The new program uses existing explicit v11 finite add/mul/div/sqrt,
bitcasts, integer/boolean operations, borrowed memory and ordinary private
calls. Negation is sign-bit XOR. No transcendental opcode, callback,
foreign libm, FMA or host numerical result is installed.

The exact-real functions are the original Rust expressions. The floating
algorithm is a separately declared profile: all exp values in this small
domain are RN64(1 + the unchanged expm1 profile). This shares one scalar
evaluation at each common argument. It is not a claim that Rust's independent
exp and exp_m1 calls return these same words.

The cache uses 50 scalar evaluations: scale 1, paired call/psi 40,
waiting 8, paired delta/missing 1. Operation 2 uses 8. These are internal
HIA function calls, not 50 or 8 native child processes. Recomputing k once
per boundary frame is explicit; it adds one sqrt and fixed arithmetic.

## Why every argument remains in the original scalar domain

All constants below mean the original stored binary64 words. The kappa
radicand is exactly 5/16. Its square root lies strictly between 143/256
and 9/16, with margins far larger than half an ulp. RNE sqrt preserves
those inequalities. Subtracting 1/2 is exact by Sterbenz, and multiplying
by 16 (division by 1/16) is exact. Hence both exact-real k and computed
k_hat satisfy 15/16 < k,k_hat < 1.

For j=0..39, (j+1/2) is represented exactly. It is formed from 1/2 by
unit additions, which are exact for these 40 values. y is then ONE
rounded multiplication by the original SPACING word. This is the original
(j+1/2)*SPACING order, not a recurrent y += SPACING approximation.
It satisfies 0 < y < 2.

For waiting, the original left-associated argument
(-R*(j+1/2))*DT is preserved. For delta/missing it is (-R)*TAU.
The boundary helper enforces the original tolerated interval, which gives
0 < RESET-b < 3/4. Therefore -k*2, -k*y, each waiting argument,
-R*TAU and -k*(RESET-b) all lie strictly inside [-2,0].

The copied scalar function independently rechecks its domain. Neither an
invalid State nor arbitrary raw learned weights can expand this domain.

On [-2,0], exp(x) >= exp(-2) > 1/8. Thus adding 1 to expm1 does not
destroy a tiny positive exponential in this module. This argument does
NOT apply to exp(-abs(raw)) for arbitrary finite raw. That remaining
all-finite domain must not be implemented by this bounded helper.

## Conditional finite-RNE and error contract

Assume the declared original IEEE finite semantics: separate binary64 RNE
operations, gradual underflow, no contraction/FMA, and the original div/sqrt
semantics. Native qualification is still required to establish that an
actual image implements those operations. Put u=2^-53.

The copied scalar proof supplies absolute error less than 128u for real
expm1 at the exact rounded argument. Real exp and expm1 have derivative
at most 1 on [-2,0]. The new 1+scalar operation contributes at most u;
the resulting exponential lies in [0,1].

The exact-real comparison interprets the original stored constants as
real values and evaluates the original formulas without operation rounding.
It does not silently substitute k_hat for true k. The independent reference
encloses sqrt(5/16) on a 2^-256 rational grid with exact squared-endpoint
checks, then uses alternating Taylor bounds and exact directed interval arithmetic.
After each interval operation and restoration, endpoints are rounded outward
to a fixed 2^-256 grid and verified by exact cross multiplication. This
prevents repeated denominator growth without changing the word oracle.
The Taylor endpoint sums themselves use at most33 terms before that rounding.

Here are deliberately conservative absolute-error bounds, in units of u.
They include rounding of arguments, coefficients and the original stored
constant operations, but not subsequent State/drive feedback:

| Quantity | Sufficient bound |
|---|---:|
| k_hat versus exact-real k | 16 |
| rounded y versus exact (j+1/2)*SPACING | 2 |
| rounded k*y or boundary exponent argument versus exact-real argument | 40 |
| scalar expm1 value versus exact-real expm1 of the corresponding argument | 168 |
| exponential reconstructed by 1+expm1 | 169 |
| Q/(R*k) | 40 |
| t+expm1(-t), 0<t<2 | 212 |
| unnormalized call numerator or call_scale | 768 |
| normalized call entry | 4096 |
| psi=e*(2-e) | 512 |

For k, the sqrt relative error is at most u; scaling gives a bound below
9u, so 16u is safe. For y and t, all magnitudes are below 2 and the
k/y perturbation terms plus one final multiply round are below 40u.
The scalar bound and the Lipschitz inequality then give 168u; adding 1
gives 169u. The reciprocal-factor sensitivity obeys
2|delta k|/(k*k_hat) with k,k_hat>15/16, plus one division round,
which is less than 40u.

For t in (0,2), t+exp(-t)-1 is positive and below 2. Its smallest
sample t exceeds 1/64, and t+exp(-t)-1 >= t^2/6, leaving a strict
positive margin against the stated rounding error. The factor is below 3.
Consequently numerator and scale errors are below 768u. The exact
call_scale is greater than 4-32/15=28/15; computed scale remains greater
than 3/2. The exact numerator is below 6. Division sensitivity is bounded by
768u/(3/2) + 6*768u/(3/2)^2, plus a division round below 4u.
This is below 4096u. The psi Lipschitz factor is at most 2 on [0,1];
its two rounded operations fit below 512u. Waiting and delta/missing
use arguments of magnitude below 1/16 and fit below 169u.

Thus every cache word has absolute real-formula error less than 8192u=2^-40.
For a fixed admitted boundary word, the argument error is below 16u:
the gap is below 3/4 and k error is below 16u. Its expm1/hit error is
below 256u=2^-45. Operation 2's 24 words obey that latter bound.

These are new COMPONENT conclusions obtained from the unchanged scalar
2^-46 bound. They do not relax or replace the original whole-model golden
tolerances. Cancellation in drive/reset_value, long sequence feedback,
softplus, state errors, classifier margins, and native floating behavior
still require the original full comparisons.

The reference returns exact rational lower/upper values and error upper
bounds for all 92 or 24 outputs. Its checks compare every emitted word to
the integer-RNE oracle, and every original scalar evaluation to the old
independent real expm1 certificate. No measured native result is claimed.

## Exact ABI and publication

Header: four u64 little-endian words:
magic ASCII HCNP011 followed by NUL, operation 1 or 2, version 1, reserved 0.

| Operation | Input | Output | Scratch |
|---|---:|---:|---:|
| 1 phase_cache | 32 | 736 | 736 |
| 2 boundary_pairs | 3240 | 192 | 192 |

Mode 1 output offsets:
k 0, call_scale 8, call[40] 16, psi[40] 336, waiting[8] 656,
delta 720, missing 728. It is the exact 736-byte region expected at
offset 4600 of the existing 5592-byte projection frame.

Mode 2 input: State400 at offset32, canonical native cache k at offset3232.
Output: arguments[8] at0, hit[8] at64, expm1[8] at128.
The old projection accepts hit at5464 and expm1 at5528; its independently
computed argument output must equal the native pair's argument bytes.

Return 1: exact extent refusal. Return 2: header/operation refusal.
Returns 3/4: unchanged State boundary/state refusal.
Return 10: computed cache scale not positive or supplied cache k not canonical.
A checked finite/overflow/domain trap retains the original trap behavior.
All output bytes are staged in scratch and copied only on complete success.
Scratch changes are not claimed absent on failure. Original borrowed ABI
ownership, liveness and mutable disjointness checks remain responsible for
their usual guarantees.

The byte adapter takes State only from the exact submitted boundary frame,
and requires its k to match the cache output. It leaves all 166 parameter
words, input5 and hosted gain words unchanged. It does not authenticate
call receipts or claim that arbitrary bytes are genuine native outputs.

## Remaining exact closure

Still hosted: sixteen strictly-positive softplus gains, eight initial
sigmoids and eight per-step drive sigmoids. Those require all-finite
exp(-abs(raw)) and log1p([0,1]) with explicit underflow/NonpositiveGain
semantics. This delivery does not evaluate them or waive their rejection.

The original State/HF10 arithmetic and five-mode frame interface are
unchanged. Complete sequence orchestration must still bind the model,
one sequence, each successful native State/phase/projection/readout call,
all intermediate state words, source/image/profile identities, failure
semantics, original budgets and final receipt. No paired producer,
NDU acceptance, deployed Agent capability or trading action follows from
these component sources.

Call and Risk are the two internal phase-observation channels, in that
order. They are not ACT/ESCALATE choices, Call/Put classifier labels,
a belief posterior, a continuation-Q table or an NDU utility recursion.
RESET is the model's spatial reset constant and delayed FIFO deposition;
it does not authorize an external control Reset operation.

## Actual source checks and original next execution entry

The constructed HIA has 8 functions,55 blocks,485 operations,
maximum154 SSA names/function and maximum7 block parameters. These are
textual counts, not a passed original author capacity or native build.
The new JS constructor, byte adapter and local checker pass parse-only.
The local spelling/graph checker is explicitly not Core admission.

Prepared tests use the ORIGINAL assembler and borrowed VM fixture:
python -B tools/run_hia_unittest_gate.py tests.test_hia_hcsn_phase_fields

Ten methods cover all cache words, independent real/scalar certificates,
three full-State boundary sets including original tolerance endpoints,
the original projection frame/order, canonical k rejection, full State
rejection, nonfinite traps, exact extents, headers and v10 rejection.

A separate additive comparison entry uses the unchanged v11 require_build,
compile_stage and native.invoke:
python -B -m tools.qualify_hia_hcsn_phase_fields
  --compiler-build <actual accepted v11 build.json>
  --output <fresh independent observation directory>

Complete success requires one compile and27 image calls: cache1,
boundary3,k-refusal5,state-refusal3,nonfinite3,extent8,header4.
Full original streams/requests/receipts and before/after source/build custody
are retained. No new outer owner or resource allocation is supplied here;
the original caller owns bounded execution. No old native case is removed,
no existing call is replaced, and no workflow/ref is changed by this package.
