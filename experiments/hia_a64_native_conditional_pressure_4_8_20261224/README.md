# Detached native HIA A64 pressure-aware 4–8 conditional typed DAG

Separate explicit four-u64 pure source fixture domain; prior A64 conditional
dependency 1–3 rows (#1690/#1700), original raw-native #1783/#1796 scope,
and straight-line #1798 unchanged. Exact #1804 typed source fixtures and
prior original backward receipts (59 source/Core identities). No new raw
frontend admission, automatic fallback, ordinary target/owner/default,
calls, spilling, memory, or general branch support. Two explicit budgets
7 or9, physical x0–3 then x9–13 (no x18), four-bit register-map slots
and sentinel15. Native row_word 20-bit op4 + four slots4, exact native
backward liveness, forward map and native instruction-word selection.
Host obtains ordinary typed fields from independently verified Core.

New A64 CMP/CSEL pairs always CMP first, CSEL LO for unsigned or LT for
signed guard. All valid operand registers read before destination update;
independent native reuse may choose dead compare operand, true/false arm,
or any dead/free register, never overwrite a required live value.
Independent structural DAG comparison treats exact CMP/CSEL semantics as
the same ordered comparison/select expression as the validated source.
For subtraction flags C=unsigned(a)>=unsigned(b), LO=!C. LT=N xor V for
r=(a-b) mod 2^64, V=sign((a xor b)&(a xor r)), N=sign(r): same-sign
operands cannot overflow and N is exact ordering; opposite-sign operands
have N xor V equal the sign of a. Therefore exact decoded condition
semantics for all 64-bit inputs; concrete 64-bit signed boundary pairs
and independent numeric decode also checked. No SMT or physical ABI
execution claim.

Actual x64-host native HIA object/linked helper, exact source of
#1758 clean b280f4bb11a5094195d31e117e18ffcf0873a651,
tree45e7d01e35a79d0cba8cf9cd96a858036bb76446,4588 support before/after.
59 source graphs;112 actual accepted profiles (53 explicit7,59 explicit9),
same6 original pressure0..5 genuine seven-register slot4 refusals,
separately requested9 admits all. No partial word serialization/target.
8199 actual native calls,5210 actual malformed controls,2836 actual
produced A64 instruction bytes, highest physical x13;102 observed
compare-before-CSEL alias cases, including both original signed/unsigned
compare-dead controls for each budget. Independent 112 all-input ordered
structural proofs;84,336 numeric decoded result observations on 753
deterministic vectors/profile (NOT target execution). 93 actual guard
sign-mode mutant concrete counterexamples never executed;34 no finite
witness explicitly not proved equivalent; four malformed decoder-only
controls independently refuse, never executed. Independent persisted
readback all8199 queries and exact words, all guard/pressure controls.
First preflight label/spelling mismatch before native execution and second
harness incorrect slot1 negative control preserved; exact author repeat.
No machine target execution or QEMU reattempt after prior #1790 refusal.

Source SHA256 46dd93b78c6dcb6a051bbd3d89550431fdabb00aa18aa05858d024c0832f8550,
Core 108969a5f41249a6fb82a39956439eb87c30ec6e1261fca77ae1b8ecdcfe04bf.
Actual x64 object 4b75cebf51c28bd47a676c0a276066b732cc1866364bb562112f46ae954cd224,
linked 66f21c58e32fa5d72af96e04fc82d167d93235b032d43a2ff85fcf7fdd38fb5b.
Actual produced word stream b741f57a06f9cc555208f4578413b22fde06fa79e92c27cce8f6a0c83e3c4325.
Static-only A64 planner object 4bb102fc5cd4c8961ab9838796952d90c5e38a0da5a8b83151ce4b8e9bc03d6c,
twice exact; no actual A64 guest or target. Raw native query SHA
eb2eed53998a2401da7e13d0797be567e3c77ec4a9c287c8b649156c5dfca9fc,
report SHA0960d49bc415f167335d6320a1e8a4aef5be8a12b4c370cae455e9afabf1623e.

Reproduce: CORE exact #1758 clean tree; new isolated D with input/ three
exact #1804 original compact files (manifest.json,fixtures.json.gz,
report.json.gz) from head5f99036af18302016b86a66ccba42814334a98b5.
Pins in semantics.py. Run `python -B author.py CORE D/conditional_pressure_a64.hepta`,
`python -B verify.py CORE D`, `python -B readback.py CORE D`.
Public REPORT.json.gz, native_queries.bin.gz and actual_A64_words.bin
can be read directly (no guest launch). No physical/installed/default,
general full compiler/production claim.
