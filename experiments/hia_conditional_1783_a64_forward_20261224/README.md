# Exact #1783 raw conditional typed receipts → actual A64 conditional targets

This distinct independent replay consumes the 35 **unique** native
typed source descriptors of #1783, whose two exact repeated raw
receipts match byte-for-byte (70 repeated observations, not 70 unique
sources). The native descriptor word is read from the exact original
receipt's actual typed query result, not reconstructed by the host.
The exact published fixture archive and manifest, source/raw event
chunk, full prior readback and report are included as byte-pinned
inputs. All 71 archive members and all 35 source/Core identities are
independently checked; original ordinary grammar/Core and source map
are re-evaluated, including 641 exact original native name intervals.
Independent ordinary typed graph extraction checks explicit ordered
signed i64 wrap casts + compare.lt/select vs unsigned compare.lt/select,
plus six wrapping arithmetic ops, four u64 arguments and 1–3 rows.
The original 13 raw/13 semantic/30 malformed controls per prior
repeat remain refused and are never passed as valid descriptors.
This experiment does not rerun the original raw frontend.

Actual exact #1690 baseline and #1700 dependency AArch64 HIA planner
sources use the historical #1702 stock host direct A64 object producer,
not native B3. Two emitted objects per planner match exactly; all
linked text/CALL26 and loaded RX bytes verified before/after.
The actual capped guest captures full returned u64 query words
(not a host-selected reference code string), and its actual supplied
words alone are packaged into the target ELF object. Each separate
target retains the original ordinary public function name, including
the 128-character name. No host opcode, signedness, register or
target word selection.

Actual first complete experiment PASS:
- Two planner guest owners, 598 guarded queries each (including
  124 distinct invalid descriptors queried at q0/q1 per variant).
  Baseline exact A64 object
  `6bd0db6d586469f01b1277ec865f51563386fa5a41b428e02b8466539a8dbcc6`,
  18,800 loaded text bytes and 16 verified CALL26 relocations;
  dependency object `86e823527759686cfea782ced7c2eeb17e42cea36c850a157064bcb3e1ec03b6`,
  36,000 bytes and 15 verified relocations. Actual binary guest
  planner captures preserved before target packaging.
- Actual 35 baseline targets (624B emitted text) and 35 dependency
  targets (448B). Independent exact supplied-word register-only
  CMP/CSEL/RET and arithmetic decoding to explicit signed/unsigned
  bitvector semantics. All 70 direct all-input BV queries returned
  **UNSAT**, no timeout/unknown, with system libz3 4.13.3.0 exact
  pinned SHA and original 10,000 ms solver budget. Exact proof query
  texts and actual generated ELF objects retained in compact archive.
- 70 actual separately linked/emulated target owners, 3,990 guarded
  four-u64 ABI calls (57 each), exact original return/callee-register/
  stack observations and complete loaded HIA subject RX bytes before/
  after. Every one of the 72 planner/target owners retained exact
  guest/host CPU 10s, AS 256MiB, stack 8MiB, FSIZE 16MiB, NOFILE32,
  CORE0, non-dumpability, 5s readiness and 20s original wall/guest
  alarm. No resource refusals occurred in this distinct run; first
  gate refusal would stop rather than retry or relax a cap.
- All 350 prior native typed query identities from accepted source
  receipts bound; no new host-generated native descriptors.

Reproduce using Python3.12 in the exact historical #1702 checkout
and pinned rootless AArch64 toolchain:
```
python3.12 -I -S -B qualify.py --source-root <exact1702> \
   --tool-root <pinned-rootless-cross-toolchain-root> --output <fresh>
```

Actual guest emulation, no physical ARM64, no timing comparison,
no default/agent/service/installed/production or whole compiler
claim. Current combined source/cold gates remain independently
required; no inherited #1784 cold qualification.
