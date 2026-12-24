# Standard HIA v9 native numeric FixedQ32 recursive path

A genuine HIA source implementation of the finite scalar numerical recursion
in the exact original corrected upstream Rust bridge source
8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d. This is standard admitted HIA v9
source compiled directly to native x86-64 machine code and executed, not a
Python arithmetic replacement or new language syntax. It is a bounded
numeric component, not a rewrite of the whole original NDU provider, digest
or candidate decision authority.

Exact numeric scope of the original recursive bridge:

* Signed FixedQ32 raw i64 values, utility limit L=1,000,000*2^32. Event count
  1..512, terminal and instant within [-L,L], discount in [0,2^32].
* U[k] = clamp(instant[k] + nearest_ties_even(discount[k]*U[k+1]/2^32)).
  Original Rust multiplies using i128, then checked signed ties-even and
  projects into bounds; the corrected bridge refuses any projection.
* HIA implements magnitude m=hi*2^32+lo, p0=lo*d, p1=hi*d, quotient
  p1+(p0>>32), remainder low32(p0), exact half-even increment and signed
  restoration. All products fit u64 for this domain, and all signed sums
  fit i64; clamp and flag match the original. No wider integer type or FP
  arithmetic is required.
* Forward numeric validation precedes reverse preflight, which refuses any
  projection without output writes. Only a successful complete preflight
  allows the second identical backward pass to store the vector. All
  numeric/extent refusal paths have no mutable-buffer write. The input
  caller storage is immutable and disjoint throughout the invocation.
  Context/event digests, sequence/uniqueness, full arbitrary i64-range
  standalone Rust utility, utility evidence digest, original Pareto/candidate
  decision and other authority remain outside this numeric kernel.

## Explicit borrowed-byte ABI

The HIA Core verifier normally refuses public resource descriptors. This
program uses the existing opt-in native borrowed-byte adapter, not a widened
ordinary scalar export. Explicit entry q32_numeric_path, maximum foreign
extent 16,384 bytes. Actual default scalar exports do not include this
entry. The source's internal scalar bounds helper is a separate ordinary
scalar entry; there is no production activation.

Input is immutable little-endian u64 horizon, i64 terminal raw, then horizon
pairs (i64 instant, i64 discount). Exact input extent 16+16*n. Output is
exactly 8*(n+1) bytes, so each complete i64 Q32 value U[0]..U[n] is retained.
Core u32 status: 0 success; 1 horizon; 2 invalid bounds; 3 invalid discount;
4 projection (original bridge refuses); 5 invalid byte extent. The existing
native wrapper has its independent high-word ABI rejection status, not
conflated with Core numerical status.

## Reproduction and exact observed evidence

On Linux x86-64 with GNU ld use a new evidence directory. The original
corrected provider is the genuine separately qualified Rust executable from
#1402, with its exact build identity/source checkout, not a replacement
scalar model:

    python -B experiments/hia_ndu_q32_numeric_path_20261224/qualify.py --oracle-hepta-root <exact-reviewed-corrected-builder-checkout> --identity <actual-corrected-build-identity.json> --output <new-evidence-dir>
    python -B experiments/hia_ndu_q32_numeric_path_20261224/prove_arithmetic.py <new-proof-dir>

Initial verified run: 179 genuine corrected Rust native numerical
request/refusal responses; 183 actual Direct HIA calls and 183 original HIA
VM calls, all matched independent signed big-integer recurrence and complete
owned post-exit snapshots. The preserved final repeat adds the actual
half-up SMT counterexample and signed/parity companions: **183 original Rust
native responses, 187 actual HIA Direct calls and 187 VM calls**, all
bit-exact and complete. 172 accepted paths; 2 horizon, 3 invalid bound,
4 invalid discount, 2 projected, and 4 independent byte-extent refusals,
with output bytes unchanged on all refusals. Four additional single-case
actual native captures retain full output bytes: horizon 512 (all 513
actual native values match original Rust) and projected/invalid-discount/
invalid-extent refusal payloads unchanged. Actual original unverified
high-utility candidate is still refused by original Rust decision owner.

Exact HIA Core SHA d43b2fc1e9feba40a607c1fede64688ae514f39c52e2af0a3cf34debb4c2a5a8;
actual direct object dbd0ed838b497fbd764bdfbe01ba8520f5dea11896885d1357be62e76a5c6af8;
actual shared ELF 98357711254e72d77c444ec59751ea516d0a1ce4c6d563774c630a030252a8d1;
raw maximum-horizon output SHA 603b13417a83cf8020ae6886d330a20405a13f071bb1a7efdd87ec4bcd8ff1e1.

Pinned Z3 4.15.4 discharges 14 exact bounded mathematical queries UNSAT:
limb product/decomposition, Euclidean quotient/remainder equality to whole
i128-style product, signed ties-to-even, signed bounds/addition, clamp flag,
all event/output offsets and maximum extent. The actual reviewed Core step
identity is bound; actual Core CFG audit establishes unique completed
preflight before either store, no store→refusal path and identical reverse
step prefix/seeds. Three well-typed source mutations reject (wrong tie parity,
different preflight recurrence and reversed projection refusal). A separate
incorrect half-up SMT control finds a concrete SAT counterexample.
These are an independent arithmetic/source-control argument, **not a proof
of the complete emitted machine ISA** or proof that arbitrary external
pointers are valid. Existing Core type/effect/loan verifier and Direct
emitter, owned disposable runner, and original Rust oracle remain explicit
trust/evidence boundaries.

Actual proof queries, sanitized local observations and all 513 captured
maximum-horizon Q32 values are retained here. Full raw initial and final
original/VM/native observations and independent expected cases are preserved
locally and hash-bound. No production, digest/identity authentication,
learning, universal optimization or overall NDU decision claim is made.
