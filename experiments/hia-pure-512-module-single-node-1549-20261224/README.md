# 512-module original stock pure graph, distinct single-function providers

Synthetic detached original graph functional empirical point using
unchanged Hepta #1549 commit `50fa70272c8f5528172b644b21d3d5630890e451`,
tree `7525e5bbc2edd81efe5c127950244954aa06df04`. The earlier
256-module family has two functions per provider and six entry
functions: 512 modules of that same family would require 1028
functions, exceeding the unchanged original 1024-function bound.
That over-cap workload was not attempted. This is a distinct
one-function-per-non-entry-module workload, not a rerun or
reinterpretation of an original refusal.

No changed ordinary/default, production, package/MCP, resource/
effect/loan, owner, permission or installation gates.

## Distinct pure graph

One entry module, one mixed-signature join provider and two
separate 255-node trees (one u32, one u64). Each of the 511
non-entry modules has exactly one pure function. The 256 leaf
module interfaces pass the original stock closed validator.
The u32 tree uses two shared leaves (255 for early nodes <=63,
254 for <=7), the u64 tree uses different shared leaves
(253 for <=31, 252 for <=15). Leaf u32 adds six times index
plus five, leaf u64 eleven times index plus seventeen. The
mixed join explicitly widens the u32 result and combines
it with the u64 root. No implicit coercion or user external
resource, owner, loan or effect operation.

512 modules, 517 pure functions, 631 imports, 634 calls,
517 module-visible exports and six actual scalar ABI entries.
All provider names, actual wire fact rows and returned
references, provider-first order, typed signatures, entire
canonical Core source bodies and 634 actual source-to-Core
origin references are independently checked. Each original
adapter, typed link, legacy link and both original public
builds invokes actual native graph once, plus separate
direct original packet/result observation. No fallback.

Independent formulas (result modulo width; `z` zero extension,
`lo` low 32 bits):

| Entry | Signature | Result |
|---|---|---|
| work32 | u32→u32 | 198a+255120 |
| work64 | u64→u64 | 174b+400443 |
| mix | u32,u64→u64 | z(198a+255120 mod 2^32)+174b+400443 |
| narrow | u64→u32 | lo(174b+400443) |
| cross32 | u32,u32→u32 | (198a+255120)−(98b+113740) |
| cross64 | u64,u64→u64 | (174a+400443)+(86b+219955) |

The independent internal-node arithmetic oracle counts
each tree's binary leaf interval and shared-leaf
multiplicities, not HIA operation execution. Independent
Z3 4.15.4 evaluation of exact linked Core checks all 517
functions' mathematical formulas over all argument bit
patterns, including mixed 96-bit and paired 128-bit inputs.
All 517 counterexample queries UNSAT.

## Original actual stock observation

Original functional graph compiler seed path and gates
unchanged: CPU 10 s, AS 256 MiB, 1 MiB output/workspace,
8 MiB stack. Original B0 seed 719784 B SHA256
`453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7`;
actual original graph image 88396 B SHA256
`b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8`.

Actual graph input 120111 B SHA256
`ff3787144e068efd616683f166ae38f4eb9cb0457e2dff760cd148a3fc7038ba`;
actual result 18416 B SHA256
`cde7fa750a7b811131817060f2d3d93274a3c5c9c8130ca9212555dfe76ec1ce`.
The original graph exact minimum state allocation is 26648 B.
Typed and legacy canonical Core identical (237153 B),
SHA256 `f1d222b4cb092409ff9539b80bf920743ce97415ede905e81e4d7c1345a44208`.

Actual stock direct x64 object 142416 B SHA256
`3aa340d08aae7d119b38ce1d3bc12a42c5c0a4e37853af1433e85d75a699a70a`;
original linked shared ELF 126576 B SHA256
`ec9273bef28c3f01f3b07d59765fce936c9d8ce613ccd2f107998c55edab8456`.
Direct object stock machine emitter uses no external compiler
for object; shared-link route unchanged. All six exact sealed
loaded ABI symbols verified before and after observation.
Each was called 4292 times with edge and deterministic random
inputs: 25752 actual native x64 machine and 768 original VM
calls, all match. Original stock graph/build/observation
passed first actual attempt.

Independent ELF checker verifies 523 function extents, all
nonrelocation text bytes, exact ordered 640 internal relative
CALL bindings (634 Core + six ABI wrappers) including
multiplicities and 517 defensive abort PLT stubs from the
stock backend. All 640 changed call-displacement controls
and three independent graph/signature/origin mutations
refuse unexecuted. User source includes no external call.
Original stock gate negatives still refuse: wrong import
type, private provider, unresolved call, cycle, unsupported
AArch64 target and original closed-validator open imports.
No original gate altered or alternate path attempted.

Exact uncompressed actual terminal SHA256
`385ae84cfb99ed1ffaf052aed6758272b1ab011ae0faddeff47c0cab98035544`;
independent proof uncompressed SHA256
`0dc936fb638c9dee959fd935655ff34dcaf9dbf314a47d9459949a69ececaa34`.
Lossless deterministic gzip retains exact original synthetic
source, Core, graph, machine outputs and proof. The actual
terminal gzip is split into four ordered pieces with index
binding each size/SHA, whole gzip hash and original report
bytes/hash. Independent proof reproduced byte-identically
from those retained compact artifacts. New published
data is synthetic and checked for no personal local paths
or account strings. Raw compiler custody remains private.

## Distinct scope and residual cap

This 512-module empirical original functional graph pass
must not be confused with package and MCP support beyond
64 modules. Exact source `hepta/hia_core_module_graph_image.py`,
SHA256
`8441b6562181755529a60f4784a84c544935c6ceb6b4d0ceb1733a7bbc6d5359`,
declares modules/functions/exports <=1024, imports <=4096,
calls <=16384 and 8 MiB packet.
Separate `hepta/hia_module_package.py` SHA256
`b96e8a6adba2acf176937ce80d1becb1b8be8017b21e444f4b3bd5f61446e524`
has MAX_MODULES=64 and separately enforces source and lock
counts; original `hepta/hia_module_interface.py` SHA256
`e4c0da8f38f9a0058320261b51660d744b6d4a46dce410d2edebad59619d067f`
declares separate operator-selected compile-only typed MCP
max_modules64. Neither separate path was executed or changed.
The next 1024-module graph point would require a distinct
single-entry, one-function-per-module workload to respect
the 1024-function limit. A six-entry version would exceed
it (1029 functions). No higher empirical pass, package/MCP
expansion, nominal type/owner/install/production, other
platform execution, broad safety or full cold selfhost is
inferred from this finite source/native binding evidence.

## Reproduction

Use clean exact #1549 source and fresh isolated output:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/exact-1549 --output /path/to/new-output
PYTHONDONTWRITEBYTECODE=1 python -B check_link_binding.py /path/to/new-output --z3-package /path/to/z3-4.15.4
```
The second command accepts the retained compact exact gzip
artifacts and split terminal manifest in `actual/`, without
rerunning native linked code.
