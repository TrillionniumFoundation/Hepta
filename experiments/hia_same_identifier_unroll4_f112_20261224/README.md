# Explicit f112 sequential four-byte prefix

Independent from the adverse guarded word-span option in #1759,
this optional source-author experiment starts from exact #1702
`5eeb378bf008d70921eef9cae3702146a9a755a6` and actual original
#1720-admitted B3 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
Original compiler source SHA256 30381e13… and original generator SHA256
46ec42b4… remain unchanged. The optional candidate substitutes only f112
(`same_identifier`); it is not a new matching cold-qualified source.

The exact original selfhost contains 35,781 numeric SSA spellings,
34,999 of them length 2–4, and 20,899 per-function repeated numeric
spellings, 20,459 of those length 2–4. These are **lexical shape counts,
not dynamic execution frequencies**. They motivate testing the first
four comparisons directly.

The candidate does not use wide reads or access outside the lexical
span. After the original record-size check and both original offset
reads, it checks each size guard and exact sequential byte pair
(0, 1, 2, 3), returning on the first mismatch. The untouched original
byte loop resumes at index 4. Left/right read order, first mismatch,
first bounds trap, size mismatch return before offsets, zero-length
offset-read behavior and arbitrary malformed record offsets are
preserved. No hash-only equality, trusted identity or omitted admission.

## Independent proof and actual correctness

Three independent libz3 QF_BV UNSAT lemmas establish exact terminal
status and first event index for all 256 byte-sized lengths and all
four possible events per first-four byte pair (equal, mismatch,
left trap, right trap), exact tail-entry condition and no event at
size 0. Induction in the proof report covers the remaining identical
byte loop.

* 607 finite helper rows, 2,428 actual old/new VM and prior-native-B3
  calls, 143 bounds/SIGILL trap rows, all complete 1 MiB workspace and
  output bytes/status exact against independent sequential byte model.
  Every byte-sized length, targeted first-four mismatch positions,
  overlapping/unaligned spans, malformed source offsets, 60 arbitrary
  u64 record-base boundary/wrap cases, source tail and short output.
* Eight actual full compiler inputs agree byte-for-byte: original
  628,108-byte selfhost fixed point, original 79,200-byte exact resource
  object, long-name-renamed bytesum with header preserved, ordinary
  bytesum, short resource, malformed/leading-zero/overflow inputs.
* Original unchanged 180+3 owner completed with ECHILD cleanup.
  Source candidate aca99192…; actual explicit native candidate
  2f70e3cd…; exact correctness report 7fff313d….

## Actual quality-matched entry timing

48 balanced AB/BA paired actual timings with fresh buffers and held
exact RX images. All complete output/workspace/status bytes match
the independently verified prior quality. Timing owner also completed
under unchanged 180+3 with ECHILD cleanup.

| Input | CPU original, s | CPU candidate, s | Ratio | Faster pairs |
|--|--:|--:|--:|--:|
| Original selfhost | 4.326681 | 4.284234 | .990190 | 5/8 |
| Exact resource | 1.333542 | 1.300538 | .975251 | 4/8 |
| Long-name bytesum | .026381 | .021196 | .803469 | 6/8 |
| Bytesum | .011014 | .012274 | 1.114422 | 5/8 |
| Resource short | .478654 | .461119 | .963366 | 3/4 |

Modest favorable main-workload point estimates are not robust across
pairs; the long-name workload is tiny and ordinary bytesum is mixed.
The negative/malformed controls are all retained, including a tiny
overflow malformed timing regression. This one quality-matched native
entry campaign is **not** evidence for a universal speedup or stable cold
deadline, and does not justify default adoption. Retain original baseline.
A candidate adoption needs its own exact source/cold and matching
post-gate qualification. No new matching candidate admission, owner,
installed route, production authority, limits or default changed.
`DENY_ALL` unchanged.

## Reproduce

Use exact original #1702 checkout and preserved original #1720 full
cold report/B3 image. Run `profile_spellings.py --root <exact checkout>
--output <fresh profile.json>` and `prove_unroll.py --output <fresh
proof.json>` (libz3). Run optional author with `--explicit-f112-unroll4`
and fresh output. Then `qualify_identifier.py --root <exact checkout>
--compiler <B3.image.bin> --cold <original cold.json> --generated
<generated dir> --output <fresh dir>`. Finally `benchmark_identifier.py`
with same root/compiler/cold and verified candidate image, correctness
and qualification files; use fresh output and coordinate CPU isolation.
The timing harness explicitly pins this observed candidate and
correctness. If a reproduction's proof identity differs, stop and
review rather than silently substitute it.
