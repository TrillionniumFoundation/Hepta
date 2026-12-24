# Explicit full ordinary ASCII identifier lexical/equality byte stream

Exact independent Hepta #1616
`0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. Standalone pure scalar
HIA native implementation of existing ordinary lexical identifier production
`[A-Za-z_][A-Za-z_0-9]{0,127}` and exact byte-stream equality only.
No new ordinary syntax, generic binder, source admission, authority,
default, owner/security/install/production or full native B3 claim.
Existing #1704 7-byte packed symbol profile and #1696 finite source map
unchanged.

Tag21 lexical state returns actual count0..128 preserved under fixed marker;
one native call consumes exactly one valid ASCII byte, checks initial vs
continuation byte, refuses above128 or malformed value/state/tag; finish
requires at least one character and returns exact count. Tag22 paired
stream uses separate counts0..128, ended flags and monotonically retained
mismatch bit. Each native transition receives two actual raw byte values
or explicit end sentinel256. Both streams must be lexically valid to
completion even after mismatch, ended side cannot restart; repeated
sentinel on already ended side only while peer still active. Finish
requires both explicit ends, returns1 equality,2 inequality,0 refusal/
incomplete. A differing byte or differing length sets mismatch and no
later equal byte can clear it. No hashes, truncation or host equality
on actual path; a caller-relayed state is not authenticated history or
admission authority. Host relay must include every actual byte in order;
unchanged ordinary validators remain independent.

Actual HIA Core
`82f285e7b24b2b0016d1d82680d1ce3b32e756e97c2c2544ef3da1001f33a446`,
actual object and shared artifact identities bound in report. Two
complete deterministic independent native runs: 196,188 actual scalar
calls (196,130 new stream +58 exact old packed boundary controls).
1,304 lexical cases: 494 accepted,810 refused; exhaustive every first
and subsequent byte0..255, every length1..128 actual native accepted,
129 and malformed UTF8/NUL/non-ASCII/punctuation/first digit refused.
All valid lexical cases independently ordinary-admitted in actual
ordinary source fixture. Four raw lexical refusals independently
ordinary fixture-admitted because ordinary parser trims surrounding
token whitespace; not ordinary identifier production change.
2,064 pairs: 258 equal,1,402 unequal,404 refused, every length
1..128, first/middle/last differences, every byte at position128,
prefix unequal lengths, exact full-length equality, invalid peer,
empty/end/129 controls. 68 explicit invalid framing/state/tag/byte/end
refusals. Exact prior #1704 native packed artifact actually still
accepts7 and refuses8/128. No larger packed symbol identity or scope
binding claimed; this is streaming lexical and pair equality only.

Independent Z3 actual state transition model: 8 UNSAT obligations
(count/shape invariant, ended sides cannot restart, mismatch monotonic,
different/equal bytes and completed nonempty equal counts, lexical
bounded/initial),3 SAT mutation controls (reset mismatch,129 cap,
ended restart). Bounded arithmetic model, not full machine refinement
or authenticated stream proof. Actual 187,212 stored native raw step
rows independently recomputed using complete-prefix oracle,6,754
persisted identity checks. Both complete actual report
`bedfbe44b3a7abe1bdd93d094b1548dd7d268dbf5be2c8fb8fefb79955d90e74`,
raw trace
`86f46b0107852f264908a57b2f5c0ed388e8edbb332f0b162235039829c525c4`
byte-identical. Complete control and raw state trace receipts losslessly
compressed; compact ~310KB. Actual native lexical/equality function
calls only, no source target machine/code generation or physical-host
claim. Original packed and ordinary routes unchanged.

Run qualify.py with fresh output and exact #1704 native artifact
directory; repeat output-repeat. Run lemma.py and readback.py for
independent prefix/digest readback. Pinned ordinary #1616 Hepta and
independent Z3 environment. The compressed control manifest allows
exact reconstruction of raw control receipt.
