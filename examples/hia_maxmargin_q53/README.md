# Native Q48 weight choice from a Q53 margin envelope

This HIA module **computes the weight**, constructs its exact F64 bits, and
writes a zero-centered 159-word parameter vector with only word 101 editable.
The selected integer is not an input. Qualification feeds the produced bytes
through the original Q96 codec into the actual affine159 HIA module and checks
all six Q192 scores, target actions and ties on eight archived source states.

The source is the independent one-coordinate maxmargin analysis in
[`hepta-private-ci` commit 7ba50a1](https://github.com/TrillionniumFoundation/hepta-private-ci/commit/7ba50a18d380e6d9d0a8d7470027c1ac70de578a).
No new model, gradient, LP, DP, world or policy-quality evaluation is performed.

## Contract and algorithm

Input is exactly 56 bytes: ASCII `M531`, four zero bytes, then six signed
little-endian 64-bit words `[L,U,C,lo,hi,e]`. `L,U,C,e` are in units of
`2^-53`; the weight integer `k` is in units of `2^-48`.
Coefficients are bounded by `2^60` in magnitude, the closed integer domain by
`2^48`, and `0 <= e <= 2^60`.

The native code maximizes the concave envelope

```
E(k) = min(L + 32*k, U - 32*k, C),  lo <= k <= hi.
```

It computes the mathematical floor of `(U-L)/64`, compares the clamped floor
and next integer, and obtains the envelope at the selected point and its
existing neighboring grid points. The negative floor uses an absolute-value
shift and a remainder correction. It requires both:

```
E(k) - e > 0
E(k) - e > max(E(k-1) when in domain, E(k+1) when in domain).
```

For a concave sequence, each side beyond a strictly lower neighbor can only
decrease further. If the actual joint exact/F64 margin `M` satisfies
`E-e <= M <= E`, these inequalities prove a unique maximum over the entire
integer domain. A singleton has no competing point. Flat ceilings, half-grid
ties and insufficient rounding bounds are refused, without choosing a fallback.

Output is exactly 1,336 bytes: eight signed 64-bit words
`[k,E(k),E(k)-e,competitor_upper,L,U,C,e]`, followed by 159 F64LE words.
Only word 101 can be nonzero, with value `k/2^48`. The conversion is integer
IEEE-754 bit construction and is exact throughout the admitted domain.

Status 10 rejects magic/reserved/extent; 11 rejects numeric domain; 12 rejects
an empty domain; 13 rejects unproved unique dominance; 14 rejects a nonpositive
conservative action margin. Every refusal occurs before any output write.

## Actual qualification

- 32 owned optimizer calls: 17 valid, 15 refused. All outputs are byte-exact;
  refusal output buffers retain every original `0xa5` byte.
- 8 owned affine calls use the **native-produced** parameter bytes. All six
  exact scores, target actions and ties match the archived source.
- 2 completed-request replays introduce no new owned invocation.
- Both roles close successfully, with 0 active leases. A retained SQLite
  snapshot allows independent inspection of the 40 owned invocation records.
- Formal compilation evaluation has five workload cases in addition to the
  owned-call count. Forty does not count every native execution performed by
  the qualification infrastructure.
- One actual run, exit 0: 16.850672025 seconds including the process wrapper;
  inner wall time 16.697487199 seconds and coordinator CPU 8.116009016 seconds.

For the scientific source, HIA chooses `k=19129849214024` and reproduces the
1,272-byte parameter SHA-256
`095c187c6f67fa925c8d5c50a390e4efea905b27e1d8ca751fae011f0658a755`.
The exact envelope margin is `164551862822961/2^53`; the native conservative
joint lower bound is `164551862822960/2^53`; every competing point has envelope
upper bound at most `164551862822939/2^53`. The latter includes the other nearest
point, so it differs from the smaller bound on only the farther points in the
source mathematical study.

## Reproduction

Current sources are `maxmargin_q53.hepta` and `reference/affine159.hepta`;
their program bytes are unchanged by the suffix migration. The retained
`PROTOCOL.json`, audits and completed results bind the original names, emitter
and driver. For the historical run below, obtain this example's frozen files
from Hepta `efc25976cddc127aca6ec763aea404a723adc7e1`. A new run of the current
driver requires a separately frozen protocol and fresh source-bound results;
do not replace the historical protocol or reuse its PASS for the migrated tree.

Use the Python/compiler tree from Hepta commit
`4c1b7b8775acbbf4d68b36a42a313bb3a362e7a3`. All 324 Python source files used in
this qualification match that commit's Git blob identities and sizes; see
`COMPILER_GIT_IDENTITY.json`. Keep this example separately when checking out the
pinned source commit, or use a second worktree.

From the directory containing this example:

```sh
python build_source.py
python qualify.py --protocol PROTOCOL.json --source-root /absolute/pinned/Hepta --reference reference --output fresh_run
```

`fresh_run` must not already exist. The frozen protocol checks source and fixture
identities before creating the isolated service. It retains failed state and
logs instead of retrying an unknown invocation. `prepare_fixture.py` is the
archived preparation program for the research workspace layout; the committed
fixture is complete, so rerunning preparation is not required to qualify.

## Boundary

The host derives and binds `L,U,C`, the original radius domain, the fixed-row
comparison set and the global READ-addition rounding bound. The native kernel
does not infer these facts from activations or authorize a caller's claimed
error bound. It is a deterministic component behind an authenticated and
source-bound planner. Features and Q96 packing also remain host inputs.

This example does not install or edit a live trading model, implement the full
encoder/planner, prove unknown-state behavior, or provide a joint root-gate
production transaction. The maximum-margin weights choose the same source
actions as previously qualified weights and produce no additional source NDU
gain. Full raw logs, native images and the ownership database are retained in
the private evidence package; public summaries retain their exact identities.
