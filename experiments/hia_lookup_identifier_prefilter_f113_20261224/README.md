# Explicit f113 guarded complete-table hash low-byte filter

This independent source-level experiment uses exact #1702
`5eeb378bf008d70921eef9cae3702146a9a755a6` and actual original
#1720 cold-admitted B3 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
Original compiler source 30381e13… and generator 46ec42b4… remain
unchanged. Only f113 (lookup_identifier) changes, 9→20 Core blocks.
No extra state, cache, writes, ownership, default or frozen source
derivation changes.

The actual verified original final workspace holds 126 function
records whose name offsets, lengths and stored hashes are checked
against the exact original source and independent hash recurrence.
The source contains 1,815 direct call attributes (matching the
original kind1 relocation count). The source-order logical lookup
scan for one such call-reference pass requires 76,305 probes; just
1,832 match the target low hash byte and 74,473 do not (97.60%
potential full-hash reads filtered). This is actual table readback
plus a source-order logical count, **not a dynamic instrumented
native call count or a claim about all cold phase work**.

The candidate preserves the original count-zero early return and
the original target hash read. It selects a fast loop only when
20 <= workspace length <= 1 MiB, count <= 128, base and stride
are bounded, and the last complete per-record four-byte hash field
is within workspace. These conditions establish that all reached
hash fields are fully readable with no modular wrap. A differing
low byte excludes the original full-hash equality without hiding
a possible bounds trap. A matching low byte still requires the
original full 32-bit hash AND original exact identifier comparison.
Earliest full exact match and comparison/trap order persist. For
every other input, arbitrary count/base/stride or incomplete hash
field, the original loop remains unchanged. Both implementations
read immutable state and source (no writes); no extra source bytes
are accessed and aliasing of unchanged read views is harmless.
The argument is within the ordinary HIA borrowed-buffer contract,
not racy external mutable-memory callers.

## Independent proof and actual correctness

* Six independent libz3 QF_BV/QF_LIA UNSAT lemmas prove exact low-byte
  projection/exclusion, fast-span integer bounds, rolling record
  identity/no wrap and safe final increment. Explicit finite product
  bounds and read-only earliest-match/first-trap induction establish
  the general guarded/fallback behavior.
* 413 finite helper rows, 1,652 actual old/new VM/native calls,
  45 actual bounds/SIGILL trap rows. All 256 hash low bytes,
  equal-low/unequal-high hashes, full hash exact-name collisions,
  duplicate earliest match, missing entry, count0/short target
  workspace, partial-record hash traps even on low-byte mismatch,
  arbitrary u64 base/stride/count/wrap, source-helper first trap and
  short result controls. Complete raw output/workspace/status and
  independent sequential lookup agree.
* Eight actual full compiler inputs agree byte-for-byte: original
  628,108-byte selfhost fixed point, original 79,200-byte exact resource,
  ordinary and header-preserving long-name bytesum, short resource,
  malformed/leading-zero/overflow. Candidate source 3934dac3… and
  actual prior-B3 generated image 4886925c…, correctness e8f60575….
  Unchanged owner 180+3 PASS, ECHILD cleanup.
* The first private author harness selected f112 rather than f113;
  original verifier refused duplicate function before source generation.
  Retained exact failed harness and summary; no native execution from
  that refused attempt. Corrected selector then verified the f113-only
  change, unchanged default original bytes and all actual evidence.

## Actual quality-matched entry timing

64 balanced AB/BA native entry pairs with exact old/new RX images,
fresh independent buffers, full raw output/workspace/status equality
pinned to preceding correctness. Original 180+3 timing owner PASS
with ECHILD cleanup.

| Input | CPU original, s | CPU candidate, s | Ratio | Faster pairs |
|--|--:|--:|--:|--:|
| Original selfhost | 9.182939 | 9.034233 | .983806 | 11/16 |
| Exact resource | 1.985947 | 1.989985 | 1.002033 | 5/12 |
| Resource short | 1.067408 | 1.079406 | 1.011240 | 5/8 |
| Bytesum | .013505 | .011334 | .839253 | 7/8 |
| Long-name bytesum | .033463 | .021119 | .631110 | 5/8 |

Original-selfhost median paired CPU ratio .984116, wall total ratio
.983445: a small favorable scoped point estimate. No broad speedup,
stable cold or candidate acceptance is established; exact resource
is essentially neutral and short-resource total regresses. Tiny
measurements are noisy (long-name median paired CPU .993663 despite
large total reduction). All refusal timing retained. Keep the original
default; candidate adoption would require its own exact source/cold
and matching post-gate qualification. No owner, installed route,
production authority, limits, or default changed. `DENY_ALL` unchanged.

## Reproduce

Use exact #1702 checkout and preserved #1720 original full cold
report and B3 image. Run `prove_lookup.py --output <fresh proof.json>`
(libz3). Run the optional `author_candidate.py --root <exact checkout>
--output <fresh generated dir> --explicit-f113-prefilter`. Then
`qualify_lookup.py --root <exact checkout> --compiler <B3.image.bin>
--cold <original cold.json> --generated <generated dir> --output
<fresh dir>`. Finally `benchmark_lookup.py` with same root/compiler/
cold, verified exact candidate image and correctness/qualification,
fresh output and CPU isolation. This benchmark pins observed candidate
and correctness identity; if a reproduction differs, stop and review
rather than silently substitute its proof identity.
