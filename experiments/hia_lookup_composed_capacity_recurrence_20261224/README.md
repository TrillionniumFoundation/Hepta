# Exact lookup composition refusal and individual native recurrence

This optional diagnostic starts from exact #1702
`5eeb378bf008d70921eef9cae3702146a9a755a6` and actual original
#1720 cold-admitted B3 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
It composes precisely two already verified individual HIA bodies:
f112 from #1769 (source aca99192…) and f113 from #1794 (3934dac3…).
Their exact prior source, author, proof and correctness SHA256 pins
are in generation.json. Combined source 3fc9541e… has only f112/f113
different; all remaining 124 function bodies are identical original.
Original default author still renders exact original source; no cap,
source contract, default or frozen derivation changes.

## Actual original B3 seed refusal

| Source | Blocks | Operations | Actual result |
|--|--:|--:|--|
| Original | 1,520 | 8,057 | 628,108B exact B3 |
| Individual f112 | 1,536 | 8,110 | 631,800B exact prior f112 image |
| Individual f113 | 1,531 | 8,102 | 633,479B exact prior f113 image |
| Exact combined | 1,547 | 8,155 | INVALID18, no image |

The original 1,536-block and 8,192-instruction bounds remain intact.
The combination exceeds the block bound by 11, despite both
individual options fitting and the instruction count fitting.
Actual original B3 returns 4,294,967,295 in phase 0, error18 at
source cursor 473021 with 1,535 blocks admitted; complete output is
unchanged. Original discovered block table resolves the failing
`jump b22` in function ordinal125: global block base1516 plus
discovered local ordinal20 equals global block1536. The original
edge target cap refuses before the later block declaration bound.
Textual suffix22 is **not** the discovered local ordinal20.

The first actual composed seed attempt reached refusal before
emitting C1. It did not persist a separate complete helper-suite
aggregate, so no composed helper aggregate is claimed. Two
initial diagnostic prediction errors are retained with owner receipts
and hashes: prediction of later INVALID11 rather than earlier edge
INVALID18; then use of textual suffix rather than exact discovered
ordinal. Both were corrected in the final independent owner, which
also actually generated all three positive control images with
unchanged original bounds. Final diagnostic owner PASS/ECHILD.
The actual negative full output/workspace buffers are losslessly
preserved in actual_refusal_buffers.zip and independently reopened,
not reconstructed. No combined C1, C2, C3 or timing; do not relax
the source cap, infer gains or select a default from this refusal.

## Actual individual self-source fixed-point recurrence

Separate bounded owner independently starts both already verified
individual source options from original admitted B3. Fresh actual
native child calls use each actual output image as next compiler:

* f113-only: C1 → C2 → C3 each produces exact 633,479-byte image
  4886925cee71bc5c8f83f618a60741288611f15d5b8c7c6f8db6257bf709cd39,
  each with 1,531 admitted blocks, phase2, error0. Every complete
  raw output, workspace and return status agrees exactly.
* f112-only: C1 → C2 → C3 each produces exact 631,800-byte image
  2f70e3cdf942e71d095fea881ce8666001d9849a3c87b875d678ab67aa46afa0,
  each with precisely the original 1,536-block cap, phase2, error0.
  Every complete raw output, workspace and return status agrees.

Six fresh actual native generations in total, no host emitter or
synthesized successor. Original independent owner PASS/ECHILD.
actual_individual_images.zip retains one identical actual image per
option (the redundant C2/C3 copies are equal to C1); members' raw
SHA256/length and complete per-generation receipt hashes retained.
This is restricted self-source fixed-point recurrence, not new
matching all-phase cold/admitted install, production, owner authority,
broad compiler speedup or default selection. `DENY_ALL` unchanged.

## Reproduce

Use exact #1702 source, exact #1720 full prior cold/B3 image, and
exact experiment artifacts from #1769 and #1794 (pins checked).
Run `compose_candidate.py --root <exact #1702> --unroll <#1769 dir>
--prefilter <#1794 dir> --output <fresh dir> --explicit-combined`.
Then run `diagnose_refusal.py` and
`qualify_individual_recurrence.py` each with `--root`, `--compiler`,
`--cold`, `--unroll`, `--prefilter`, `--generated`, and fresh
`--output`. Each retains original 180+3 owner and actual original
source custody. The historical `qualify_composed.py` is the
now-refused positive attempt, preserved only to document why the
composition branch stopped; not a proposed admission route.
