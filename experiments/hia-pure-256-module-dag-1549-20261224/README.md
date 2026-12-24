# 256-module original stock pure closed graph boundary

Detached synthetic empirical qualification of the **original
functional Core graph** with exact unchanged Hepta #1549
commit `50fa70272c8f5528172b644b21d3d5630890e451`,
tree `7525e5bbc2edd81efe5c127950244954aa06df04`. Extends
finite evidence from 2 through 128 modules. No ordinary/default,
production, package/MCP, resource/effect/loan, owner,
permissions or installation change. Closed graph here means
the complete workspace resolves every declared import through
the original native graph. The stock standalone closed-module
validator still refuses open imports.

## Synthetic workload and actual stock path

Entry plus 255 binary-tree node modules. Earliest 63 internal
nodes add shared leaf255, earliest 15 also add leaf254,
earliest seven also add leaf253, earliest three also add leaf252.
Each node has two pure u32/u64 functions. Leaf32 adds four
times index plus three; leaf64 adds nine times index plus thirteen.
The app uses mixed primitive arguments, explicit widening and
wrapping narrowing casts. All functions have empty effects,
no user resource/loan/owner/external operation. 128 closed leaf
module interfaces passed unchanged stock validation.

256 modules, 516 functions, 688 imports, 693 call references,
516 module-visible exports, six actual scalar ABI exports.
Every original source module/function/import/export/call name
record, native reference slot, provider-first order, typed
signature, canonical Core function body, and 693 actual
source-to-Core origin paths were independently checked.
Original adapter, typed link, legacy link and both original
builds each executed the actual original native graph once,
plus one direct packet/result observation. No alternative
resolver or gate fallback.

Independent arithmetic formulas (result modulo specified
width, `z` zero-extension and `lo` low 32 bits):

| Entry | Signature | Result |
|---|---|---|
| work32 | u32→u32 | 216a+188304 |
| work64 | u64→u64 | 216b+425034 |
| mix | u32,u64→u64 | z(216a+188304 mod 2^32)+216b+425034 |
| narrow | u64→u32 | lo(216b+425034) |
| cross32 | u32,u32→u32 | (216a+188304)−(106b+83926) |
| cross64 | u64,u64→u64 | (216a+425034)+(106b+226360) |

The independent all-node arithmetic oracle counts the
binary-tree leaf interval and four early-level shared-leaf
multiplicities rather than executing the HIA code. All
516 actual linked Core functions' whole-input independent
Z3 4.15.4 bitvector obligations were UNSAT for a counterexample,
including 128-bit pair inputs and 96-bit mixed input.

## Exact gates, actual native and VM

Original stock functional seed graph compiler gates unchanged:
CPU 10 s, AS 256 MiB, output/workspace 1 MiB, stack 8 MiB.
Original B0 seed 719784 B SHA256
`453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7`;
original graph image 88396 B SHA256
`b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8`.

Actual graph fact input 118719 B SHA256
`474eac2f2e65ad1cca6ab7b05b74fc1409ace5c33ca7c2b8d88c07d6c039b874`;
actual graph result 17288 B SHA256
`846dc0d11a17af36ef80fd73acc755f7efa4450972ab9099dd0ba21922a97625`.
Original graph's exact minimum state allocation 23464 B.
Typed and legacy canonical Core equal (247215 B), SHA256
`1db4ab7a8feb019210a923d2f1de28df06e5a1c180a1fd72945edfcda1020266`.

Actual stock direct x64 object 148016 B SHA256
`d74024fef14948e35b4218a9da987d478b33110a2cb9de65b05087bdd2fe82b0`;
actual original shared ELF 130624 B SHA256
`f4fbb79afbf7e8ddd96afcdf1cd0fd514a36562eea16ae2995e73a6fe7911063`.
Stock direct emitter generates object without external compiler;
original shared link unchanged. Sealed exact loaded six ABI
symbols independently verified before and after. Each actual
entry was called 4292 times using edge/deterministic random
arguments against pure arithmetic: 25752 actual x64 machine
calls and 768 original VM, all equal.

Independent ELF decoder verifies 522 function extents, all
nonrelocation text bytes, 699 ordered internal relative CALL
bindings (693 Core + six ABI wrappers), including duplicates
and exact per-function order, and 516 original defensive
abort PLT stubs. All 699 mutated displacements and three
independent graph/signature/origin mutations fail without
execution. No user source external call. Six original stock
negative gate cases refused: wrong import parameter type,
private providers, unresolved call, cycle, unsupported AArch64
target, and original closed-validator open imports.

### First pre-stock failure retained

Initial synthetic harness preflight refused before any stock
compiler/graph/closed-interface validation because the
independent count assertion accidentally retained previous
128-module literal values. This first real harness failure,
exit1 with empty output directory, is retained privately
under raw exact SHA256; the sanitized
`PRE_STOCK_HARNESS_FAILURE.json` records the exact one-line
correction, prior/corrected source hashes, and original
failure. No original gate was attempted before that correction.
The first actual stock graph/build/observation subsequently
passed without any original source, gate, owner, resource
or admission change or original retry. No first stock failure
is hidden.

Actual original uncompressed terminal SHA256
`e33499f3b4cdc47cacfe5495c6b1be7246da52dba876485876b266acae035540`;
independent proof uncompressed SHA256
`b7b8fc5af0ab6f78578db10ce59b42dafafb68c69c768a17889f4cde92f4ac55`.
Lossless deterministic gzip wraps all retained source,
graph, Core and machine artifacts. The actual terminal
gzip is divided into three exact immutable pieces with an
index binding chunk order, size and SHA, whole gzip SHA
and uncompressed receipt. Independent checker verifies
these before decoding. The exact compact artifacts
contain synthetic data only and were checked for local
personal paths/account strings; raw private logs are not
published.

## Distinct declared limits, remaining gap

Exact original graph image bridge
`hepta/hia_core_module_graph_image.py`, SHA256
`8441b6562181755529a60f4784a84c544935c6ceb6b4d0ceb1733a7bbc6d5359`,
declares up to 1024 modules, 1024 functions, 4096 imports,
16384 calls, 1024 exports, and 8 MiB fact packet.
Separate original module package
`hepta/hia_module_package.py` SHA256
`b96e8a6adba2acf176937ce80d1becb1b8be8017b21e444f4b3bd5f61446e524`
has MAX_MODULES=64 and enforceable source/lock count. Separate
original typed compile-only operator-selected MCP interface
`hepta/hia_module_interface.py` SHA256
`e4c0da8f38f9a0058320261b51660d744b6d4a46dce410d2edebad59619d067f`
declares max_modules64. Neither separate path was executed
or altered. The 256 functional empirical point is not
an extrapolated package/MCP pass or cap expansion. This same
two-functions-per-node plus-six-entry workload at 512 modules
would exceed the original 1024-function bound (1028 functions);
no broader fixture or declared maximum is claimed. Other
platforms, general machine proof, cold whole-system selfhost,
installed production and source admission beyond this finite
route remain outside this evidence.

## Reproduce

Clean exact #1549 source and fresh isolated output:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/exact-1549 --output /path/to/new-output
PYTHONDONTWRITEBYTECODE=1 python -B check_link_binding.py /path/to/new-output --z3-package /path/to/z3-4.15.4
```
The checker also accepts published compact exact artifacts
and split terminal index in `actual/` without executing
machine code again.
