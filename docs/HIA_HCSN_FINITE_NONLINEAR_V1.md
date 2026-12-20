# HCSN finite nonlinear component v1: real bounds and word contract

## Scope and unchanged references

This is an additive, explicit `hepta.hia.program.v11` component. It has four scalar operations: exp(-abs(raw)), log1p(z) for z in [0,1], softplus(raw), and sigmoid(raw). Every raw input must be a finite binary64 word; either signed zero is retained where the operation specifies it. The borrowed entry is 40 input bytes, 8 output bytes, and 8 scratch bytes. No result is published before all header, extent, finite and domain checks succeed.

The arithmetic primitive is the repository's finite binary64 nearest-even operation with gradual underflow, separate multiply/add and no FMA. Nonfinite inputs or an overflowing primitive trap. No native libm is called by this component. The original expm1[-2,0] helpers are embedded byte-for-byte except their private function identifiers: kernel c48ade85672565a442f2d22fa72d78f8f09e8841, 5971 bytes, SHA256 21dda80454d5d5f2b8eed41361e2b10d0374fddf1f6b3cc5f0ed7cf987a16dda. Their domain, clipping, coefficients and arithmetic order are unchanged.

The exact reference primitive source at current Hepta21c is hepta/hia_f64_reference.py, Git356d1e5bb4177ecbfb8a4edbf49c3ad4db2e00aa. Its finite add/mul/div are the word oracle. The mathematical real targets are separate from that word oracle and from the original Rust std/libm results. This document does not claim full166 inference, original whole-model golden success, original Rust/libm bit equality, receipt/authority integration, native qualification, or production deployment.

Let
u = 2^-53,
nu = 2^-1075,
m = 2^-1074 = 2nu.
Here nu is the absolute half-ulp underflow term, not an optimization multiplier. For every finite non-overflowing primitive,
|RN(t)-t| <= u|t|+nu.
Equivalently its result can be written t(1+delta)+eta with |delta|<=u and |eta|<=nu. A normal exact result admits eta=0; the mixed form also covers every subnormal and zero.

## 1. Strict underflow cutoff from a rational ln2 enclosure

The exact real value exp(-a) rounds to +0 under nearest-even precisely when exp(-a)<=nu; equality is a zero/minsub midpoint whose even endpoint is zero. Its cutoff is

T = 1075 ln2.

There is no binary64 input exactly equal to T in the proven adjacent-word bracket. The defining convergent series is

ln2 = 2 sum(k>=0) 1 / ((2k+1) 3^(2k+1)).

For K=64, let L be its first64 terms. Positivity and a geometric majorant give

0 < ln2-L < 9 / (4(2K+1)3^(2K+1)) = R.

The fixed source-literal derivation uses only exact integer/rational operations. It establishes

a_minus = binary64 word0x40874910d52d3051
        < 1075L < T < 1075(L+R)
        < binary64 word0x40874910d52d3052 = a_plus.

These are adjacent positive finite words, and both strict margins exceed2^-60. Also a_plus<746, T-a_minus<ln2, and57(L+R)<40.

The complete exact numerator/denominator certificate is NONLINEAR_LITERAL_CERTIFICATE.json, Git3ab84c9750fbc45bb0186a3514abbb22974c725d, 12968 bytes, SHA256 fb3a7d4fb27a7d0e0d646163aad68defc6bb2e34d51d4c56d4e479f08a20477d. Its fixed derivation source f19e171c00e0df263ad932c5fb8e9a062ec7788b was persisted before its one source-constant construction. That construction used29295 bounded rational/integer steps, peak1076 bits, and no transcendental evaluation, HIA, VM, native or model call. It is not an observed nonlinear comparison.

## 2. exp(-abs(raw)): explicit algorithm

The finite word is converted to a nonnegative magnitude a by clearing its sign bit. For a>=a_plus, return +0 immediately. Otherwise:

1. Start t=a and k=0. While t>2, multiply t by exactly1/2 and increment k.
2. Compute em with the original expm1[-2,0] profile at -t.
3. Compute y=RN(1+em).
4. Repeat y=RN(y*y) exactly k times.
5. If this below-cut result is zero, return minsub m; otherwise return y.

All range-reduction multiplications are exact. If k>0, then1<t<=2. Since a<a_plus<746 and746/512<2, k<=9. The source also explicitly traps an impossible tenth halving. When k=0,0<=t<=2.

The zero clamp in step5 is part of this newly declared algorithm, not a claim that repeated squaring itself is correctly rounded. A generic small relative error can cross the underflow midpoint at the two closest raw words. The cutoff branch and minsub clamp make the intended zero/nonzero classification explicit and verifiable. They do not modify the old expm1 helper.

### 2.1 Base error and bounded range

The original scalar proof gives |em-expm1(-t)|<128u and em in[-1,0]. Therefore y is in[0,1], and

|y-exp(-t)| <129u.

For k>0, exp(-t)<=exp(-1)<60/163, because the first six positive terms of exp(1) sum to163/60. The exact certificate verifies

60/163+129u <369/1000 <3/8.

All subsequent true values and computed values stay in[0,3/8]. A squared value is at most9/64; its RNE perturbation remains below3/8, including gradual underflow. For k=0 no squaring is done, so the possible near-one base result never incurs an artificial factor2 amplification from a fixed nine-step scheme.

### 2.2 Uniform absolute error

If E is the current absolute discrepancy, the next squaring obeys

E_next <= (y+exp(-t*2^j)) E + u y^2 + nu
       <= (3/4)E + u/4 + nu.

The interval E<=129u is invariant under this recurrence. Thus before the zero clamp the absolute error is at most129u for every below-cut input. If a>=a_plus, the returned zero has error<nu.

For a<=a_minus the exact exp(-a)>nu. Replacing a computed zero by m=2nu cannot increase absolute error:

|m-exp(-a)| <= |0-exp(-a)| whenever exp(-a)>=nu.

Consequently the declared complete algorithm has the uniform real absolute bound

|Ehat(a)-exp(-a)| <=129u.

The range is exactly0<=Ehat<=1, with Ehat>0 below a_plus and Ehat=0 at/above a_plus. Ehat(0)=1 for both signs of zero.

### 2.3 Mixed relative/absolute error

For the base argument0<=t<=2, exp(-t)>1/8. For example e<11/4 follows from a positive Taylor tail bound and hence e^2<8. The relative base error is therefore less than1032u.

Write each square rounding as y_i=y_(i-1)^2(1+delta_i)+eta_i. Define an auxiliary q_i with the same delta_i and eta_i omitted. Both q_i and y_i remain in[0,3/8]. Their discrepancy obeys

|y_i-q_i| <= (3/4)(1+u)|y_(i-1)-q_(i-1)|+nu
          < (4/5)|y_(i-1)-q_(i-1)|+nu,

so it is less than5nu. The multiplicative expression for q_k/exp(-a) has at most512 copies of the initial relative factor and at most511 copies of square-rounding factors. Put

theta=(512*1032+511)u=528895u,
rho=theta/(1-theta).

The fixed literal certificate verifies theta<1. Bernoulli's lower product bound and the geometric upper product bound yield a relative discrepancy at most rho. Hence

|Ehat(a)-exp(-a)| <= rho exp(-a)+5nu.

The explicit zero branch satisfies this bound, and the below-cut minsub clamp cannot increase absolute error, so the same inequality covers the entire finite input domain. This is a mixed error bound, not correctly rounded exp and not a relative guarantee at zero.

## 3. log1p(z) on [0,1]

The public entry returns domain status3 for a negative nonzero finite input or z>1. Either zero is accepted; the private composable helper has the same domain and traps an illegal direct private call. Nonfinite input always traps before any output publication.

For 0<=z<=2^-54, return its original word, preserving -0. Since

0 <= z-log1p(z) < z^2/2,

this is correctly rounded for every positive binary64 z in that interval. For normal z, the lower half-gap is at least uz/2 whereas z^2/2<=uz/4. For subnormal z, z^2/2<nu. Signed zero is the separately stated IEEE convention.

For the remaining domain, define the exact real w=z/(2+z). Its exact range is0<w<=1/3. The algorithm computes separately rounded

dhat=RN(2+z),
what=RN(z/dhat),
vhat=RN(what*what).

The20 coefficients c_j=RN(1/(2j+1)), j=0..19, are independently derived by exact midpoint comparisons in the literal certificate. Set p=c_19 and, for j descending18..0, p=RN(c_j+RN(vhat*p)); return RN((2*what)*p). Multiplication by2 is exact here. There is no cancellation or overflow, and every ordinary-branch intermediate is normal.

The real series is

log1p(z)=2 atanh(w)=2 sum(j>=0) w^(2j+1)/(2j+1).

Its20-term tail at an argument w is at most

2 w^41 / (41(1-w^2)).

The rounded what obeys

|what-w| <= 2u w/(1-u) <3u w,
what <= (1/3)(1+u)/(1-u) <3/8.

On[0,3/8], the derivative of2atanh is at most128/55<3. Thus substituting what changes the real function by less than3u.

For the positive Horner polynomial at fixed what, expanding its nonnegative terms exposes at most59 rounding factors on any term: at most19 factors from vhat,19 Horner multiplications,19 Horner additions, one coefficient and one final multiplication. A conservative gamma64=64u/(1-64u)<65u therefore bounds the relative polynomial discrepancy. The exact polynomial is less than the full2atanh(3/8), which is at most(2*(3/8))/(1-(3/8)^2)=48/55<1. The literal certificate verifies the tail at3/8 is less than u/64.

Combining the input perturbation, positive polynomial rounding and tail gives a conservative uniform bound

|Lhat(z)-log1p(z)| <=128u =2^-46.

The function returns a nonnegative finite word except that input -0 returns -0. For a positive z it returns a positive word. No general correctly-rounded log1p claim is made beyond the stated tiny-input branch. Positivity follows from the positive coefficients and normal ordinary branch, not from an assumed libm result.

## 4. Softplus and sigmoid composition

### 4.1 Softplus

The mathematical target is S(x)=max(x,0)+log1p(exp(-abs(x))). The component algorithm is:

- for nonnegative x>=40, return x;
- otherwise compute e=Ehat(x), l=Lhat(e);
- return l for negative x, or RN(x+l) for nonnegative x.

Both signs of zero take the nonnegative branch and yield the same positive result. For x<40 on the positive side, e<=1 and l<1, so the last exact sum is below41 and never overflows. The negative side has no final addition.

The real log1p is1-Lipschitz on[0,1]. Thus the two component errors contribute at most129u+128u. The final normal addition contributes at most41u+nu. A uniform convenient bound is

|Shat(x)-S(x)| <=512u =2^-44.

For x>=40, the exact literal proof57ln2<40 implies exp(-x)<=exp(-40)<2^-57. The positive softplus correction is smaller than2^-57, while the upward rounding half-gap of any finite x>=40 is at least2^-48. Return x is therefore the correctly rounded real softplus on this shortcut branch, including the maximum finite input; the correction is also below the finite overflow midpoint.

### 4.2 Sigmoid

The target uses the stable original algebra:

G(x)=1/(1+exp(-abs(x))) for x>=0,
G(x)=exp(-abs(x))/(1+exp(-abs(x))) for x<0.

For nonnegative x>=40 the new component returns1. Otherwise it computes e=Ehat(x), den=RN(1+e), and then RN(1/den) or RN(e/den) according to the same sign branch. Either signed zero produces exactly1/2. Every denominator is in[1,2]; no zero division or overflow is possible.

Both exact rational maps have derivative magnitude at most1 with respect to e in[0,1]. Denominator rounding and final division add a few units u. Together with the129u exp bound, a conservative complete-domain bound is

|Ghat(x)-G(x)| <=256u =2^-45.

For x>=40, 1-G(x)<exp(-40)<2^-57<2^-54, the lower half-gap of1. Return1 is correctly rounded real sigmoid on this shortcut. This does not make the composition correctly rounded on every other input.

### 4.3 Strict NonpositiveGain semantics

The original166-parameter model checks each constructed softplus gain for finiteness and strict positivity. This scalar module does not delete or relax that check. Scalar softplus may legitimately return zero for a very negative finite raw word; the downstream original constructor must then retain NonpositiveGain.

The rational cutoff bracket gives a sharper statement about the ideal real target. Put d=T-a_minus>2^-60. Then

nu < exp(-a_minus)=nu exp(d) <2nu.

For e in that range, log1p(e)>=e-e^2/2 and e/(1+e)>=e-e^2. Since d>2^-60>4nu, both are strictly greater than nu. For a>=a_plus, both targets are less than exp(-a)<nu. Thus the two adjacent raw words also separate the zero/nonzero ideal nearest-even classes of negative softplus and negative sigmoid.

The new component matches that ideal zero/nonzero classification by construction: below a_plus, Ehat>=minsub, tiny log1p preserves it, and the negative sigmoid denominator rounds to1 in the underflow region; above the cutoff both return+0. For larger positive intermediate e the ordinary branches cannot round to zero.

This theorem is about the correctly rounded real targets' zero class. Rust std/libm is a distinct observed implementation and is not assumed correctly rounded at these boundary words. A future comparison must record both outputs and the original NonpositiveGain decision; any difference must remain a reported difference. The old raw-gain -1000 golden refusal remains unchanged. No tolerance may turn a zero gain into accepted model state.

## 5. ABI, failure publication and bounded arithmetic

The header consists of four little-endian u64 words: magic bytes HCNL011 followed by NUL, operation1..4, version1, reserved0. The finite raw word is at byte32. Input40/output8/scratch8 are exact lengths. Status1 is an extent refusal, status2 a closed-header/op refusal, status3 the public log1p domain refusal; successful status is0. An illegal finite conversion or private domain call traps. All refusals occur before the scratch/output publish block. Success writes scratch once and copies its complete8 bytes to output under a local read loan. Input bytes are never written.

Unsigned magnitude comparisons are used only on nonnegative finite word magnitudes, where integer word order equals real numeric order. Signed zero is handled explicitly. No floating comparison primitive, cast, arbitrary host numeric function or new export is introduced.

The new complete source has7 functions,50 blocks and351 operations in the local source graph, well below the unchanged per-program128/1536/8192 limits. The largest emitted function has111 SSA definitions and edges carry at most4 arguments. This is a local text/graph observation, not original assembler or backend capacity qualification.

An individual call uses at most9 outer halvings,9 squares, the unchanged old expm1 kernel, and20 fixed log coefficients. Conservative rounded primitive counts are: exp<=54, log1p<=43, softplus<=98, sigmoid<=56. Integer/header/borrow operations are extra and remain explicit in the source. The old expm1 internal halving maximum is4. This is a finite per-call arithmetic argument, not a measured native CPU bound.

## 6. Independent comparison design and remaining full166 work

Two distinct comparisons are required:

1. Exact word comparison uses the repository finite F64 integer reference plus the unchanged expm1 word oracle. It reconstructs the declared new arithmetic order, threshold, clamp and signed-zero cases. It does not call the HIA interpreter or replace the native output.
2. Real enclosure comparison uses an independent1280-bit outward dyadic interval calculation. It bounds exp by an alternating Taylor enclosure after reducing to1/8 and bounds log1p by48 positive atanh terms. It does not use the component's20-term polynomial as its mathematical oracle. Exact rational cutoff certificates handle the underflow class separately.

Tests cover both zero signs, smallest/largest subnormals, smallest normal, tiny threshold neighbors, adaptive halving boundaries, x=40 neighbors, both cutoff words and their neighbors, maximum finite magnitudes, log domain refusals, nonfinite traps, header/extents and unchanged output on refusal. They retain the original v11 borrowed VM and native-child entry. No test, source comparison or native compile was executed during preparation.

Original finite-F64, State, projection, whole HCSN golden/trained and paired acceptance gates remain independent and unchanged. The current full166 projection ABI still accepts typed hosted nonlinear fields. This component is a concrete replacement source for those scalar computations after ordinary composition and qualification; it is not by itself a complete166 producer. Sequence aggregation, all original operation ordering, original State guards, native field assembly, the original strict gain check and typed result/receipt binding must still be composed and observed.

The real bounds above are local scalar bounds. They are not a theorem that the entire recurrent166 model satisfies its original golden thresholds. They do not imply Rust powi/libm bit equality, general error monotonicity through State, unchanged classification, trading correctness, NDU acceptance, or a passed whole-model fixture. Current Agent deployment advertising v8/backendv1 does not acquire v11 authority from these sources.
