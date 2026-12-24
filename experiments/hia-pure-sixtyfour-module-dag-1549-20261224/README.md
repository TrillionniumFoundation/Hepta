# Sixty-four-module original stock pure scalar DAG boundary

This detached synthetic experiment extends the 2, 4, 8, 16 and
32-module evidence, using exact unchanged Hepta #1549 commit
`50fa70272c8f5528172b644b21d3d5630890e451`,
tree `7525e5bbc2edd81efe5c127950244954aa06df04`.
No stock source, production, default, ordinary admission,
resource/effect/loan, owner, permission, installation or MCP change.

## Original functional pure graph

One entry plus a 63-node binary tree; the earliest 15 internal
nodes include a shared leaf63 reference and the earliest three
include a second shared leaf62. Leaf32 adds twice the leaf
index plus one; leaf64 adds five times index plus nine.
Each node has two pure u32/u64 functions. The six app functions
include mixed scalar and explicit widening/narrowing casts.
All functions have empty effects, no user resource/loan or
external operations. The 32 closed leaf interfaces passed
the existing original closed-module validator.

64 modules, 132 functions, 164 imports, 169 call references,
132 module-visible exports, six actual scalar ABI exports.
Actual provider-first graph order, all encoded names and
native returned reference slots are independently checked
against the entire original source declaration. Actual typed
and legacy canonical Core agree, with every function body
and all 169 source-to-Core call origin paths checked.
Each original adapter, typed link, legacy link and both
public builds invoked the actual graph once, plus one direct
exact packet/result observation. There is no host graph
resolver substitute, fallback or extra authority.

Independent arithmetic oracle (modulo result width, `z`
zero extension, `lo` low 32 bits):

| Entry | Signature | Result |
|---|---|---|
| work32 | u32→u32 | 50a+5352 |
| work64 | u64→u64 | 50b+13705 |
| mix | u32,u64→u64 | z(50a+5352 mod 2^32)+50b+13705 |
| narrow | u64→u32 | lo(50b+13705) |
| cross32 | u32,u32→u32 | (50a+5352)−(24b+2294) |
| cross64 | u64,u64→u64 | (50a+13705)+(24b+7171) |

The independent closed-form oracle for every internal node
counts the subtree leaf interval plus the early-node
multiplicities of each common leaf. It does not execute the
HIA arithmetic evaluator. All 132 formulas were checked for
all input bit patterns by independent Z3 4.15.4 actual linked
Core interpretation, including 128-bit paired and 96-bit mixed
arguments; all counterexample queries UNSAT.

## Original resource scope, exact observed artifacts

The original graph compiler functional seed route and original
compiler child CPU 10 s, AS 256 MiB, 1 MiB output/workspace,
8 MiB stack gates are unchanged. B0 seed 719784 B SHA256
`453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7`;
actual original native graph 88396 B SHA256
`b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8`.

Actual graph wire 28956 B SHA256
`cf499beb95812df9937d7095897de7eaed189f2e8db0354e680d4ac6155b0db9`;
actual result 4296 B SHA256
`4e04e0db50ef22d83bbca0e6db5e9f8a8ae9649de5a71dce76895677d9a7a8a4`.
The graph's existing minimum state allocation formula gives
5864 B. The actual linked canonical Core (61579 B) SHA256
`586093f775058ce9effbef29a0ce469a75b853eb361ef6887f48dfebed5b3438`.

Actual original direct x64 stock object SHA256
`b800bddd3648f5eee9e68148ffae53009a3961cd17bf0b31faaf62ad58ebb238`;
original linked shared ELF SHA256
`0b9e796ee5d67d11edde5b489df1f9d2cd2c67807a279404c7a003b075bf7c80`.
No external compiler for direct object; stock shared link
remains as originally defined. Exact sealed loaded ABI symbols
were verified before and after observation. Each of the six
ABI exports was actually called 4292 times with edge and
deterministic random inputs: 25752 native x64 and 768 actual
original VM calls, all match. Original build and observation
passed first attempt.

Independent decoder verifies all 138 function extents, all
nonrelocation text bytes and 175 ordered internal relative CALL
bindings (169 Core + 6 ABI wrappers), including per-function
multiplicities; 132 defensive abort PLT stubs are original
backend output. All 175 changed call-displacement controls and
three independent graph/signature/origin controls refused,
without executing mutated artifacts. All six original stock
gate negatives refused: wrong import type, private provider,
unresolved call, cycle, unsupported AArch64 target and original
closed-validator open import. No original cap increase or
alternative path attempted.

Uncompressed actual terminal report SHA256
`ef86eb6bd9fc4b42bc0e278b19ba4e97882de642455ab22d96b1000a6e56bec0`;
independent proof uncompressed SHA256
`2156642f966f6d458ea6824ad467e7cab775a9ef0d411d34c22f02551ee50e01`.
Large JSON evidence is gzip-compressed without modifying the
uncompressed bytes. Independent proof reproduced byte-for-byte
from those compact retained artifacts. Published input and
machine artifacts are synthetic and anonymized, with no personal
local paths or account data. Original compiler evidence custody
remains private, not published.

## Distinct source-declared scale limits

This is a 64-module original graph functional observation,
not a package/MCP qualification. The exact original
`hepta/hia_core_module_graph_image.py` SHA256
`8441b6562181755529a60f4784a84c544935c6ceb6b4d0ceb1733a7bbc6d5359`
declares up to 1024 modules, 1024 functions, 4096 imports,
16384 calls, 1024 exports, and an 8 MiB packet. Those are
declared bounds, not execution qualification.

The distinct original `hepta/hia_module_package.py` SHA256
`b96e8a6adba2acf176937ce80d1becb1b8be8017b21e444f4b3bd5f61446e524`
declares MAX_MODULES=64 and separately requires source and
lock inventories each within this cap. The original
`hepta/hia_module_interface.py` SHA256
`e4c0da8f38f9a0058320261b51660d744b6d4a46dce410d2edebad59619d067f`
declares a separate 64-module operator-selected compile-only
typed MCP import producer. Neither the package path nor
typed MCP path was executed or altered here. 64 is the
current empirical point for this graph functional route and
the separate declared cap for those two other paths. No result
for a larger graph or any 64-module package/MCP production
execution is inferred. Other platforms, full stock selfhost,
installed production and general machine refinement remain
outside this evidence.

## Reproduce

Clean exact #1549 checkout and fresh isolated output:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/exact-1549 --output /path/to/new-output
PYTHONDONTWRITEBYTECODE=1 python -B check_link_binding.py /path/to/new-output --z3-package /path/to/z3-4.15.4
```
The second command accepts raw or exact compressed retained
source/Core JSON and verifies the published artifacts without
executing the linked machine code again.
