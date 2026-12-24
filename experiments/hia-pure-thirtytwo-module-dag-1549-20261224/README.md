# Thirty-two-module original stock pure scalar DAG boundary

Detached additive exact original stock graph experiment. Uses
unchanged Hepta #1549 commit
`50fa70272c8f5528172b644b21d3d5630890e451`,
tree `7525e5bbc2edd81efe5c127950244954aa06df04`.
It extends observed pure graphs #1863, #1871, #1882 and #1886.
No stock source, production, default, resource/effect/loan, owner,
installation, permission, or ordinary admission changes.

## Actual graph workload

One entry module plus 31 forward-declared binary-tree namespaces.
The first seven internal nodes additionally reference a common
leaf31 provider, creating a genuine shared-provider DAG. Each
node has two pure scalar functions (u32→u32 and u64→u64); the
entry module exports six functions. All 68 source functions
have empty effects, no user resource/loan operation. Leaf32
adds the leaf index; leaf64 adds three times the leaf index
plus five. Actual 16 closed leaf descriptors pass the original
closed-module checker. The app has explicit mixed input and
widening/narrowing integer casts, no implicit coercion or
aggregate ABI.

32 modules, 68 functions, 78 imports, 83 call references, 68
module-visible exports (only six actual ABI), six distinct public
scalar signature shapes. Actual original graph returns provider-first
order:
`[16,17,8,18,19,9,20,21,10,22,23,11,24,25,12,26,27,13,28,29,14,30,31,4,5,2,6,15,7,3,1,0]`.
Independent graph decoder verifies all source names, source
module/function/import/export/call records, provider-first order,
typed required signatures and exact canonical Core source bodies
and all 83 origin paths. The actual original adapter, typed link
with source provenance, legacy link, and both original public
builds each execute the actual native graph once; one additional
direct original graph invocation captures exact input and result.

Independent arithmetic oracle (modulo result width; `z` is
zero-extension and `lo` low 32 bits):

| Entry | Signature | Result |
|---|---|---|
| work32 | u32→u32 | 23a+593 |
| work64 | u64→u64 | 23b+1894 |
| mix | u32,u64→u64 | z(23a+593 mod 2^32)+23b+1894 |
| narrow | u64→u32 | lo(23b+1894) |
| cross32 | u32,u32→u32 | (23a+593)−(11b+249) |
| cross64 | u64,u64→u64 | (23a+1894)+(11b+994) |

For all internal nodes, the independent closed-form leaf
multiplicity oracle uses the node's binary-tree leaf interval
and counts early internal nodes with an extra shared-leaf edge.
It does not execute or copy the HIA operation evaluator's
arithmetic. Independent bitvector evaluation of the actual
linked Core has 68 UNSAT counterexample queries, including
all inputs of 128-bit paired signatures and the mixed 96-bit
signature. No full arbitrary machine refinement claim.

## Exact stock qualification and observed artifacts

Original functional graph seed path, unchanged source and
resource gate. B0 seed 719784 B SHA256
`453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7`;
actual native graph image 88396 B SHA256
`b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8`.
Original compiler child caps CPU 10 s, AS 256 MiB, output/workspace
1 MiB and stack 8 MiB remain unchanged. The original actual
native graph uses its own exact minimum allocation:
14292 B input wire, 2152 B result, 2952 B state. Input SHA256
`1a21b3ae5d1d47c66fa59f040cc0b9f4df4edf7654da367e9c7054126063326b`;
result SHA256
`0b65e757103895b0cdc38b46a124e770363decc45d83f53d14799b4d22f1eb01`.
Typed and legacy actual canonical Core (30937 B) agree exactly,
SHA256 `d005580fbd9a2bc17e6232450229163575230e99f9d5c33236b5ccc09463a57c`.

Actual direct stock x64 machine object SHA256
`ad122edc8f02943a66d80eaf67e57101790d43c379f745c2c44c4468f1104158`;
actual linked shared ELF SHA256
`f0da83e2f9f269bd238d014a79ec47cfae3e1a6d668b9cef7d2b640d3bc857e5`.
No external compiler for direct machine object; the original
shared-link route remains unchanged. All six public ABI symbols
were independently verified in the sealed exact load before
and after. Each was called 4292 times with edge and deterministic
random inputs, 25752 actual x64 machine calls and 768 original
VM calls, all match the arithmetic oracle. Original stock build
and execution passed first attempt.

Independent ELF checker validates 74 function extents, all
nonrelocation text bytes, the exact ordered per-function 89
internal relative CALL bindings (83 Core + 6 ABI wrappers)
including multiplicity, and 68 original defensive abort PLT
stubs. All 89 changed relocation controls and three independent
graph/signature/origin controls refuse without executing mutated
artifacts. User source has no external calls. Original stock
six refusal cases still fail closed: wrong import type, private
provider, unresolved call, dependency cycle, unsupported
AArch64 target, closed-validator open import. No alternate
path or increased cap was used.

Uncompressed actual report SHA256
`168f87f0a84144b444614bac2dd3a81071f998e4977c0fd2359639f950bc82ce`;
independent proof uncompressed SHA256
`b2cba36af1b8bc2de558ee1d746af8bc7f2ef6241559a415e3053940fcec0c42`.
Compiler custody artifacts remain private; compact exact
source/Core/graph/ELFs/receipts are retained here.

## Remaining scale boundary

This is a 32-module empirical qualification. A 64-module pure
functional graph has not been run in this experiment. The exact
stock graph's declared admission maxima are actually 1024
modules, 1024 functions, 4096 imports, 16384 calls, 1024
exports, 8 MiB packet. These are source-declared boundaries, not
evidence of execution at those maxima or of a 64-module cold
whole-system pass. The unchanged graph functional route remains
distinct from the full cold self-hosting path, installed owner,
ordinary production, package filesystem, nominal type linking
and other targets. A 64-module candidate would need its own
actual original gate/observation and must preserve the same
bounds; no extrapolated pass or new authority is created here.

## Reproduction

Clean exact #1549 checkout and isolated output:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/exact-1549 --output /path/to/new-output
PYTHONDONTWRITEBYTECODE=1 python -B check_link_binding.py /path/to/new-output --z3-package /path/to/z3-4.15.4
```
The second command can independently inspect the retained actual
artifacts, without executing the linked machine code again.
