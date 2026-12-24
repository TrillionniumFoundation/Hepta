# Explicit f112 guarded full-word identifier comparison

This optional source-author experiment starts from exact #1702
`5eeb378bf008d70921eef9cae3702146a9a755a6`, original compiler source
`30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35`
and its actual unchanged-budget #1720 fresh B3 admission
`b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
The optional author substitutes only f112 (`same_identifier`); the
original author, frozen sources, reference, owner and all default paths
remain unchanged. Candidate source d26fa7b2… and native image 32d3859a…
are not a new matching cold-qualified source.

The original comparison performs two byte loads per loop iteration.
The candidate compares a whole little-endian 8-byte chunk only when both
complete original spans are in bounds and at least 8 bytes remain. It
does not read extra bytes beyond the lexical spans. No hash-only equality,
identity shortcut, widening of lengths or trusted operand is introduced.
Mismatched lengths return before reading offsets. Short and malformed
spans use the original byte sequence (including first mismatch and bounds
trap order). Source and workspace remain immutable to the helper.

## Proof and actual correctness

* Eight independent libz3 QF_BV UNSAT lemmas establish the guard,
  full-chunk bounds, loop progress, residual bound, packed equality and
  nonwrapping original fallback index. The report gives the induction.
* 511 helper rows, 2,044 actual old/new VM and prior-native-B3 calls,
  93 bounds/SIGILL trap rows; all complete output and 1 MiB workspace
  bytes, return/trap status and independent bytewise reference agree.
  Cases include every byte-sized length, unaligned/overlapping spans,
  mismatches at chunk borders, out-of-range offsets, span-tail traps,
  source 1 MiB boundaries and short result traps.
* Eight full compiler inputs agree byte-for-byte, including the original
  628,108-byte fixed point, original 79,200-byte resource object,
  valid renamed long identifiers, bytesum, short output and malformed /
  leading-zero / overflowing decimal input. Real source and image identity
  checks and original owner 180+3 PASS, ECHILD cleanup.
* The first campaign failed an independently constructed **harness fixture**:
  the regex renamed header schema version identifiers. Retained owner and
  failure summary distinguish this from the candidate. The corrected run
  preserves the header verbatim and successfully admits the long-name
  body. Both runs emitted exactly the same candidate image.

## Actual paired entry timing

48 balanced AB/BA pairs, with fresh buffers, held exact RX mappings,
and complete original/candidate output/workspace/status equality.
No candidate cold, owner, default or production acceptance is inferred.

| Input | CPU original, s | CPU candidate, s | Ratio | faster pairs |
|--|--:|--:|--:|--:|
| Original selfhost | 4.529772 | 4.784747 | 1.056289 | 2/8 |
| Exact resource | 1.303731 | 1.332226 | 1.021856 | 3/8 |
| Long-name bytesum | .019248 | .019194 | .997230 | 3/8 |
| Bytesum | .011618 | .013475 | 1.159828 | 2/8 |
| Resource short | .606582 | .499896 | .824119 | 3/4 |

Negative and tiny controls are retained in raw timing. The short-output
improvement does not justify a default change: important valid selfhost
and resource workloads regress and the tiny long-name result is mixed.
Retain original default. No broad compiler acceleration, cold stability,
runtime authority, native owner or installed behavior is claimed.
`DENY_ALL` unchanged.

## Reproduce

Use the exact original #1702 checkout and preserved original #1720
full cold report and B3 image. Run the optional author with
`--explicit-f112-word-span`; the generated directory is fresh. Run
`prove_identifier.py --output <fresh proof.json>` (libz3). Run
`qualify_identifier.py --root <exact checkout> --compiler <B3.image.bin>
--cold <original cold.json> --generated <generated dir> --output <fresh dir>`.
Then `benchmark_identifier.py` with the same root/compiler/cold,
the candidate image and correctness/qualification files produced by
that verified campaign, and a fresh output directory. The benchmark
source pins this observed exact candidate and correctness report; if a
reproduction's owner metadata or raw report identity differs, stop and
review, do not silently substitute proof identity.
