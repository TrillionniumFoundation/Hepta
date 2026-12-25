# f30 explicit inline word membership — exact bounded source candidate

The original classic keyword classifier is packed lookup, not f34 match;
f34 is only used for short identifier/reserved spelling checks and explicit
export loader hook filtering. That full-word candidate is low-frequency.
This experiment changes only the repeated word scan in f30 next_token.
Original underscore lookahead keeps f32 is_word call exactly unchanged;
f32 itself and original keyword/decimal/identifier/failure logic remain.

For any byte b in [0,255], original is_word(b):
- b<64: (LOW >> b) & 1;
- 64<=b<128: (HIGH >> (b-64)) & 1;
- b>=128: 0.
The explicit loop selects LOW/HIGH by b<64, shifts by (b&63), and masks
by b<128. The shift is always 0..63; no speculative trap. The bit is
exactly equal for all 256 possible raw bytes (not merely ASCII valid).
The masks are the actual original source constants.

Induction on position: before loop both original and candidate have same
pos and all prior workspace operations. Candidate local scan initially 1.
If pos>=n, neither reads. If pos<n, both read precisely source byte pos.
If it is a word, both advance one; the candidate scan remains one. If
nonword, both leave pos unchanged and stop; the candidate scan is zero
and the next condition reads no source. At EOF both stop and read no
byte at n. pos+scan cannot overflow because it is incremented only with
pos<n and scan=1. All observable source byte reads in this loop are in
the same order; EOF/nonword order identical. Local scan, scan_byte and
scan_mask never escape. Original c/val/kind/begin/quoted state, every
workspace write, original quote/zero/error/decimal/underscore and
identifier behavior unchanged. No new acceptance, no state or memory
layout change. With malformed dirty workspace all earlier traps and
prefix writes unchanged; the new scan is entered only at the same
point as old. All exact full compiler source bytes must reproduce
ordinary baseline, only f30 Core may differ, original 1536 block cap.

Actual qualification plan: independent exhaustive all 256 byte masks
and ordered read/cursor trace for positions/EOF, direct old/new f30
native+VM helper source frames for all byte values including inside/
at boundary/malformed quote, malformed cursor/short/dirty workspace,
and full raw output/workspace/trap comparisons. Original same-source
classic and keyword compiler old/new full byte/status/workspace on
ordinary original and candidate self-source, names/exports/negative and
large/capacity controls, exact original native B3 and old keyword
semantic/bundle identities. Preserve all failures; no timing in this
qualification, no default or current cold claim.
