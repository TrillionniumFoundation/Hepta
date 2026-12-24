# Finite HIA-native one-organ Q32 rank candidate

The original corrected bridge, upstream commit
`8e52e1187f47f6d4edc8d942fc7cb7eca4bc447d`, evaluates the numeric path
and one maximizing utility dimension with zero tolerance. Hard constraints
and the risk/resource ceilings precede utility, uncertainty is validated but
does not break a tie. The exact zero-effect abstain alternative is required.
This experiment implements the bounded numeric ranking component in regular
typed HIA v9, not a host-language ranking implementation.

## Owner contract

Only the explicit borrowed-byte profile exports these functions, with a
16384 byte limit per loan. Ordinary implicit object admission refuses a rank
program with no admitted scalar entrypoint. This is a test-only synchronous
caller with disjoint, immutable input and a live owned output. Identity,
canonical ordered stable-ID ordinals, candidate/event/verification digests,
whole-request validation, path identity binding, and production authority
remain upstream responsibilities. Do not expose this directly as a tool.

First call the previous native Q32 numeric evaluator for every candidate
path. Any refusal stops the composition. Bind the abstain row to the
actual abstain path by the original caller identity. The separate native
`q32_abstain_path(readbuf)->u32` checks 1–512 exact events and terminal
and every instant equal to zero; it is not a discount/domain evaluator
(which remains in the numeric-path gate). Status 1: wrong horizon or
extent; 2: nonzero terminal or effect. No writes. Thus even if nonzero
instants cancel numerically, they cannot be passed as a zero-effect
abstain merely from the final value. **The caller must enforce the
separate guard and numeric gate.** A rank input that lacks that original
history cannot independently prove the guard was executed.

The ordinal rank input is little-endian unsigned 64-bit words, with
two's complement signed utility:
- Header 32 bytes: candidate count 1–128, abstain ordinal, risk ceiling
  0..2^32, nonnegative signed-Q32 resource budget no greater than i64 max.
- Every 40-byte row: numeric path first value in +/-1,000,000 Q32, verified
  bit (0 or 1), risk (0..2^32), cost (0..i64 max), uncertainty (0..2^32).
  The abstain row must be value0, verified1, cost/risk/uncertainty0.
- The exact output extent is 32+16n: disposition 0=InfeasibleExplicitAbstain,
  1=UniqueParetoRecommendation, 2=ParetoSetRequiresSlowPath; selected
  ordinal (u64 max for a tie); evaluated candidate count; frontier count;
  then each row reason bitmask 1 hard, 2 risk, 4 resource, and frontier
  membership 0 or 1. Combined reasons are decoded in that order.
- Status0 success, 1 header, 2 row domain, 3 abstain row, 4 byte extent.
  Every row is validated before any store. Refusals leave all bytes
  untouched. First pass computes feasible maximum/count; second pass
  returns exact ties (not an arbitrary chosen candidate).

## Reproduce

From root, with the separately built and verified corrected original Rust
oracle and identity receipt (not the scalar provider):

```sh
python -B experiments/hia_ndu_q32_rank_20261224/qualify.py \
  --oracle-hepta-root /path/to/corrected-bridge-source-checkout \
  --identity /path/to/actual/identity.json --output /new/output
python -B experiments/hia_ndu_q32_rank_20261224/prove_rank.py \
  /new/proofs /new/output/vm-and-native-cases.json
```

The checked-in observations summarize the actual run, not an installed
release receipt. 279 genuine native numeric calls supplied rank values;
26 accepted original Rust requests (including 128 candidates) and 11
original refusals. Separate guard handles the cancellation-history refusal;
rank recognizes the remaining 10 original refusal categories/cases and
11 byte/late-domain controls. All 47 actual guarded rank calls and 43
actual guarded read-only path checks match 90/90 independent disposable
Direct and 90/90 Core VM observations. Original Rust expected rank bytes
are produced only in the test oracle, not in the native rank path.
Reasons masks 0..7, all three dispositions, ties, order, inclusive caps,
and maximal row count exercised. Exact checked source contract and ten
bounded algebraic/induction-step SMT UNSAT lemmas; three separately
compiled wrong-semantics native mutants produce actual mismatches.

This is a finite native HIA numeric/ranking candidate. No general
multi-organ NDU, full recursive provider rewrite (including digest,
serialization, receipt verification or state continuation), complete
formal machine-code refinement, controller/adoption/rollback authority,
cold installation, or production claim. No existing profile altered.
