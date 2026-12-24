# Authored native canonical Core JSON → HCFG6401 → A64 ELF execution

Exact #1593 parent49c045d75bc008db2e2dffbb4997aa31c51632d4,
treee4ef5f7c0d7caeaa7671e4338e70822ee64ccdbb.
Explicit new HIA representation author only; HCFG6401 lowerer,
existing HIA object container, HIALOW01 original scalar packet,
Core admission/default/installed and all owner/loan/resource/authority
paths untouched. Existing audited HIA JSON decoder and packet shape/
field/name/uint helpers are exact inherited source; original components
unchanged. New authored HIA source reads canonical Core JSON itself,
resolves local names to positional slots, validates block IDs, type
and order, edge target/arity/args, const/arith/compare shape and
return/branch/jump, and writes actual HCFG6401 packet bytes. It does
not receive the packet fields computed by Python. Independent hosted
semantic Core verifier remains required and is used for exact input
admission; host supplies canonical Core bytes, buffer framing and
invocation, and independently calculates expected HCFG6401 bytes only
for comparison, not as actual downstream input. This is not native
general semantic verification or an installed owner route.

Explicit accepted subset Core v1/v8, one u64-return function, no
effects, ≤4 u64 parameters/ops per block, ≤8 blocks, exact original
HCFG6401 ordinary pure scalar CFG; local bool comparison results
only for branch condition, all edge/return args u64. Reject unknown
keys, fields, incompatible types, duplicate local names/block IDs,
bad/undefined source slots, malformed CFG target/argument counts,
out-of-capacity input. Existing decoder scratch output/workspace can
change on structural refusal (original decoding scratch contract).
No downstream machine/ELF generation on refusal. Duplicate decoded
JSON key and malformed syntax keep original return statuses.

Actual native HIA-authored packet source029343b5… Core d4f7a20e…
38 functions/676 blocks/2742 ops; stock direct AArch64 native helper
333944B SHA6f6ffe26… and genuine glibc DSO330904B ec91ea74…,
40 full linked spans,421 internal+38 abort calls, only f0 dynamic
export and GLIBC_2.17 abort import, RELRO/NOW/NX/no RWX.
Independent repeated direct helper build byte-identical.
Actual original canonical Core v1 edge_swap and v8 hia_cfg_diamond
exact bytes from prior HCFG6401 proof subject, independent host Core
admission. Native HIA guest source packet output1056 bytes each;
exact independent reference, but ACTUAL bytes passed into unchanged
native HCFG6401 lowerer, ACTUAL complete 1056 instruction bytes then
fed HIA container. Actual reproduced original proven ELF1744B each:
e5b0b23199fd356a6daa7adc1563e2fa42372c6b28d075200434c69f69f5721c
and540b08192adf82c402fe9d70abfcd2e0c21b2faf2fd2135537952bada02bb449.
No reference packet or object substitution. Original supplied actual
machine block proof re-evaluated29 UNSAT,2 SAT wrong arithmetic mutants,
no mutated code execute.

14 initial actual source refusals (12 representation invalid, duplicate
JSON key, malformed/truncated JSON); historical label too-many-blocks
was exactly8 blocks with duplicate IDs, not capacity overflow, raw
genuine refusal retained and correction explicit. Three separate true
capacity controls with literal12 blocks,6 ops,5 params actually refused
0xfffffffb. Total17 actual source refusals,6 actual positive native
chain invocations:23 real helper calls. Every one under exact original
all-six guest+host hard/soft caps and full source/ABI/loaded HIA/glibc
guards, source readonly. Parser scratch changes explicitly recorded;
none of17 refused inputs passed to lowerer or container. Preparatory
decoder hash transcription and capacity helper local-import pin refused
before any native call; corrected exact source selection, no cap/profile
relaxation.

Actual fresh native-generated exact two ELF objects linked into genuine
freestanding Linux AArch64 QEMU ELF22664B SHA
ad72b10fd0246c6c5a234e9e7e8497cebe557ee770bb3b13e8c9db9cfe4b2646
with original independent stock-derived ABI observer unchanged from
HCFG6401 proof. All180 actual returns/x0/x18/x19–29/SP, 4 complete RX
mapped text ranges,24 original mapping parser controls, original
exact six resource bounds and terminal exit0/stderr0. Independent
persisted readback actual23 helper invocations,17 refusals incl3
capacity, all three actual stage joins and exact object identities,
29 actual supplied-machine proof queries and180 actual target results.
No physical platform, native general semantic admission, installed or
production qualification, whole compiler selfhost or absolute safety.
DENY_ALL.
