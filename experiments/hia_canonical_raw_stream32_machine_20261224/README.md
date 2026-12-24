# Actual native canonical raw v1/v2 → streamed 32-row descriptor → x64 arithmetic

Separate explicit extension of #1744's finite canonical source grammar
and #1715's unchanged streaming register planner. Ordinary grammar,
source-map and Core verification remain mandatory. #1761 separately
addresses native raw descriptors/backward handoff; this experiment
includes actual forward native byte emission, ELF linking and target
execution with independent exact expression/ABI checks. No default,
installed, service/agent, production, total language or B3 claim.

The exact copied #1707 lexical and pair-stream source and #1715
register planner/ABI observer are local reproducibility input assets;
no change to either previous profile. #1744 source generator is the
basis of a separate namespace: raw count 6 bits (1–32 rows), distinct
flag bits, native token role 106 for return, 34 visible slots with
6-bit scope count/progress/match fields, 15-bit native planner rows
and native descriptor header (n in low 6, zero-based return above).
The old 8192 source-byte and 128 ASCII identifier byte bounds are
unchanged; larger long-name combinations deliberately refuse.
Canonical v1 explicit params and v2 shorthand, one pure exported
two-u64 straight-line function, six wrapping/bitwise operations.
All actual name/operation interval events and complete lexical pair
comparisons precede independent ordinary map/Core comparison.
The host relays actual raw bytes/offsets, native requested scope
slots, native row words/header and planner words; it performs no
opcode/register/byte choice for the actual target. State and
caller-relayed scope table are unauthenticated and confer no
admission authority.

Exact original historical #1702 tree stock host Python direct
object producer, not native B3. Actual new frontend Core
`13ed89e2254df9aaa321cef8d4e1b21b92783b813770e38e0decf46308ba217b`,
actual unchanged #1715 planner Core
`a604297709f85608b3d5937aecdc4f1a65f48a1c05e8dc9f4c596885cb4a2fa3`.
Each actual object generated twice (object and independent shared
build) with exact same object identity. All 88 frontend and 36
planner stock CALL32 patches independently checked against exact
internal function or existing checked-trap abort PLT target; all
nonrelocation bytes exact. Complete 63,539 and 50,129 loaded subject
text bytes and sealed-file/native function bindings checked before
and after. Original narrow Safe Core inspector is untouched; a
separate bounded 128-symbol inspector is only for this experiment's
larger pure subject. Failed initial pre-execution inspections
(raw relocated text equality and original narrow symbol limit) are
retained, corrected observer only, no prior failed run promoted.

Actual original 20+3 owner clean PASS:
- 628,851 scalar frontend/planner native calls, 61 raw streams,
  51 complete native descriptors (48 both v1/v2 at every width 9–32,
  plus three explicit pressure graphs), 3,417 ordinary source-map
  name interval matches; 3,357 native lexical and lookup streams,
  42,681 exact full raw pair streams.
- Original full independent ordinary Core/source-map/serializer
  comparison after actual native descriptor; six raw scope/cap
  refusals (five ordinary accepted outside explicit subset),
  four exact semantic refusals and nine malformed transport controls.
- Actual unchanged planner reverse frontier and forward register
  state. 44 code-accepted graphs covering every width 9–32 and
  seven independently confirmed pressure refusals. No execution
  of partial bytes, no automatic spill/other-profile fallback.
- 2,145 target text bytes from actual native planner only. Exact
  independent whitelisted register-only instruction decode and
  structural expression interning, verifying every live value
  and terminal expression modulo commutative operands and XOR-self,
  valid for all u64 input bit patterns in observed graph domain;
  not a full ISA proof or fresh SMT proof. 2,508 actual target ABI
  return/callee-register/stack observations (57 each). All target
  bytes sealed and re-observed. Target object and shared image
  identities and per-source descriptor, raw source, ordinary Core
  identity, actual native machine words and raw/pair/lookup trace
  digest preserved in the actual report.

Reproduce from the exact #1702 checkout:
```
python3.12 -I -S -B author.py lexical.hepta --check
python3.12 -I -S -B qualify.py --source-root <exact1702> --output <new>
```
No current combined cold qualification or physical platform claim.
