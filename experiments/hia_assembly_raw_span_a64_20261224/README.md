# General raw UTF-8 half-open source range projection: stock AArch64

This parity experiment uses byte-identical #1745 `raw_span.hepta`
and its exact Core from the #1702 stock AArch64 object producer. The
producer remains the existing host Python implementation, not a
native self-hosted ARM64 compiler. GNU cross tools compile only
the observer and link the exact HIA object. Two actual emitted
objects must match; the static observer verifier checks the complete
object text except explicitly checked CALL26 relocations, nine
stock local function bodies and six exported stubs, exact symbol
inventory, one RX load segment and non-executable stack. Guest
checks all linked HIA subject text bytes before and after calls.

The guest relays original raw bytes/offsets to the actual HIA stepper
and stores returned packed endpoint words, never host-computed native
positions. Independent fixture expected words come from the pinned
original `_coordinates`; original `decode_positions` record probes
check the geometric half-open interval and declared start line.
The original raw decoder accepts all strict UTF-8 within 1 MiB,
including C0/BOM/bare CR and line sizes/counts beyond the separate
strict assembly preflight. This does not relax assembly grammar.
Refused streams carry no positions; unauthenticated state and
endpoint words never grant source authority. Full record structural,
label, grammar and Core validation remains the original owner.

Reproduce using Python 3.12:

```
python3.12 -I -S -B qualify.py --source-root <exact1702> \
  --raw-span-source <exact1745-experiment-directory> \
  --coordinate-source <exact1721-experiment-directory> \
  --tool-root <pinned-rootless-cross-toolchain-root> \
  --output <new-output-directory>
```

Actual calls use the six-argument full-u64 ABI observer (x0–x5
arguments, full x0 result, stack and x18–x30 preservation). Existing
QEMU guest/host numerical caps remain unchanged: 10 CPU seconds,
256 MiB AS, 8 MiB stack, 16 MiB file, 32 FDs, zero core size, 20s
wall maximum and guest non-dumpable. No physical execution, timing,
native A64 self-hosted compiler, default routing, installed/agent
service, production, added-tree cold qualification or whole HIA
closure claim. Exact #1745 B3 x64 evidence remains separate.

## Actual observation

All six separate capped QEMU owners passed the first complete run:
3,306,743 actual full-width ABI-guarded calls, 27,914 exact packed
raw-boundary position comparisons, the same 199 retained raw streams
(179 accepted, 20 refused) and all 11,264 representative next-byte
suffix streams (802 accepted, 10,462 refused). Exact 7,220 independently
evaluated original module-record probes: 2,394 accepted and 4,826
refused, 3,106 geometries accepted and 4,114 refused. This includes
1,508 exact ordinary v1/v2 source-map geometries. Four additional
large raw spans matched numeric projection, and 36 isolated full-word
invalid controls refused. Both above-16,384 limits and both exact
1 MiB raw ASCII/LF streams accepted; overflow refused.

Two actual emitted objects were byte-identical at
`a78f26695e62da5cf70500322a8c515e49385b3fb8b24e8a1d7798b999916f2f`.
The actual linked observer SHA256
`43de7eaf399117fe3352f8847ee7f0926143eaa1d9bd3261205bbd7fad74ea84`.
All 16,124 linked HIA text bytes before/after matched, with 35
verified CALL26 relocations (26 internal and 9 original abort
targets, never taken on this observed semantic domain).
The successful report records exact fixtures and caps. Both
Python entrypoints refuse optimized execution.
