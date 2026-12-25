# Explicit native HIAPRE03 static parser diagnostics

New separately pinned raw-assembly stdin → versioned 64-byte diagnostic envelope
+ complete Core wire, using unchanged selfhost_exec static entry. Raw cap1MiB;
payload max1MiB−64 (1,048,512). No argv/paths, no dynamic loader/libc. Transport
exit0 means envelope delivered, not parser success or Core admission. Native
parser return/reason/phase/line in the envelope comes from exact original v3
render mode (positions disabled), never a guessed or retagged failure.

The entire original 41-function parser assembly body is byte-identical except
private entry rename f0→f41; a bounded HIA wrapper validates raw/output/workspace,
calls original body, checks native status fields, and shifts a successful
payload backwards to make room. No new allocation/syscall/OS behavior, no
default/registry/Agent/authorization change. Original 8MiB native render API
and full HIALIN02 remain untouched. If standalone output saturates, exit3 and
empty stdout, explicitly no original parser result claim (it may have observed
later grammar after 1MiB). Generated Core payload is never executed.

Exact historical admitted #2017 B3 builds each flat and static twice under
0/255 fill, paired images identical. Actual 253 shared source inputs:
7 successful exact Core wires,246 exact native refusals with original status,
version, reason, phase, line; original independent host strict lexical
comparison in applicable cases. 13 transport controls and 257 actual owned
static invocations with empty PATH. Original 120-function example emits
977,540 Core bytes and is shared-domain exact; fixed200 emits1,633,540 and
new standalone exits3 empty. A later malformed row actually returns original
FFFFFFFF after1,633,498 private emitted bytes, while standalone saturates at
1MiB and emits nothing, preserving no invented reason. Valid and malformed
exact1MiB raw, overcap, output/workspace bounds, extra argument covered.
Canonical static ELF RX load, non-executable stack, no interpreter/dynamic/libc.

Initial source-generation attempt failed before compile on u32/u64 comparison;
only new wrapper widening corrected. Initial actual complete shared runs then
failed the *control* assumption that the historical machine-code capacity
fixture implied >1MiB Core representation. Actual old family audit retained
120/160/200/240 results, no original fixture result hidden. Final rerun uses
same exact new native images, tests the 120 valid shared case and 200/late
malformed saturation. Both initial raw and final actual input/output/owner
archives retained. The actual final raw report incorrectly labels historical
admission count2 due local loop variable shadowing; it passed the exact
5418-count assertion before native execution. Independent original admission
replay verifies5418, exact map hash, preserves raw report and records reporting
only future harness correction. No old native result or actual receipt changed.

Raw reports/logs normalize operator-local path prefixes only on publication;
raw hashes retained. ZIP transport split parts verified after reassembly.
Standalone evidence/portable artifact, not current-source cold or full HIA CLI,
general grammar/admission or whole rewrite qualification.
