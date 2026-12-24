# Eight-module original pure mixed-width stock graph qualification

This additive experiment extends #1863 and #1871, using the unchanged
exact Hepta #1549 commit `50fa70272c8f5528172b644b21d3d5630890e451`,
tree `7525e5bbc2edd81efe5c127950244954aa06df04`. It is not a change to
production, defaults, normal admission, permissions, resource/effect/
loan semantics, installation, MCP, or ordinary typed floating-point.
No broader open-import or target support is inferred.

## Actual stock graph and mixed primitive semantics

All 15 functions are pure, with empty effects, primitive u32/u64
parameters and one primitive scalar result. The eight namespaces
(app,a32,b32,l32,a64,b64,c64,l64) form a consumer-first DAG with
local forward calls and shared leaf references. The original graph
selected provider-first order [3,1,2,7,4,5,6,0]. There are 13 imports,
18 calls, and 13 module-visible exports, exactly three of which
become real ordinary x86-64 Linux ABI entry points. This includes
actual cross-module `a64.mix64(u32,u64)->u64` import and an explicit
wrapping u32-to-u64 zero-extension. No implicit coercion, resource
operations or external user calls occur.

The three independent ABI result formulas are:

* `work32(a) = (5a+11) mod 2^32`.
* `work64(b) = (3b+25) mod 2^64`.
* `mix(a,b) = (zext64((5a+11) mod 2^32) + 3b+25) mod 2^64`.

These are three separate observable scalar outputs, not an aggregate
or arbitrary multi-result ABI claim. The mixed function calls the
forward-declared local work32 and mixed-signature external module;
the full 15-function integer formulas are verified in the independent
proof. Two closed leaf source modules passed the unchanged original
stock interface validator. The actual graph used the exact original
stock functional seed path, unchanged original source and limits:
B0 seed 719784 B SHA256
`453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7`;
native graph 88396 B SHA256
`b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8`.

Actual 2759 B stock graph name/fact packet SHA256
`4209bc292d1b64d3d36c7c6ebd96a6a470377d91b26ee6c50e1e6c8677d00c76`;
actual 480 B native result SHA256
`b4b69bfbb392ed8825ba74fc4bf1ed95d351540447c3bced28d0891aa6b5fdce`.
The independent result decoder compared all names, records, reference
slots, public entries, typed signatures, and entire resulting Core
functions and all 18 actual source-to-Core origin paths. The native
graph adapter, typed link, legacy link and both original builds
each executed the actual graph once; a direct exact packet/result
observation additionally executed the graph once. Typed and legacy
canonical Core are identical, SHA256
`7ca1856911356110cd8d3dd9322cce33e017733e33911fbac40b85ffd14e19e3`.

## Observed machine behavior and exact independent proof

Original direct x64 stock object SHA256
`4a21c61a192ed0f0503c61ab66e211e11d6d297e4b7ebc20601cff8beff260d7`;
original linked shared ELF SHA256
`7cfe9384a5d66e21998e23cbef9f485b60688deec12e921f147d6d04b044333c`.
Both builds retained stock native graph, Core and original gate
bindings. The sealed exact loaded three ABI symbols were independently
verified before and after observation. Each of the three entry
functions was called 4292 times with edge cross-products and
deterministic random pairs: 12876 actual native machine calls and
384 stock VM comparisons, all exact.

Independent Z3 4.15.4 bitvector evaluation of full actual linked Core
proves 15 counterexample queries UNSAT, including two mixed
96-bit input functions. The exact paired object/ELF relocation
decoder checks 18 function extents, all nonrelocation text bytes,
21 internal relative calls (18 Core plus three ABI wrappers) and
15 stock defensive abort PLT stubs; no user-program external call.
All 21 changed internal call relocations plus three independent
wire/signature/origin mutations refuse without execution. This is
source arithmetic/refinement and exact observed call binding, not
a general full-machine proof. The original graph controls still
refuse mismatched import type, private provider, unresolved call,
cycle, AArch64 target, and closed-validator open imports. No failed
build output, no fallback or alternative target path.

Actual uncompressed terminal report SHA256
`865f0c57b626151592e8af2ec0ae897b21490ccf40f337352d618f4ab14a36f8`.
Independent link-binding receipt SHA256
`822da306b05d87852e6463745beff075c6e4c1b8f94dc151ff5ccfcddab9a6bc`.

## Independent contextual source observation

`check_context.py` reads and independently cross-checks exact pinned
#1856 closed references and #1863/#1871/current original pure graph
receipts. It does not resolve imports or execute anything. It projects
160 prior detached closed-reference rows from 116 physical evidence
rows (42 original closed source modules), and 20 actually observed
graph imports (1 + 6 + 13). These scopes remain distinct. The original
#1856 named-export descriptor hash includes the symbol, whereas stock
graph import `signature_sha256` hashes the primitive call signature
without the symbol. The first separate offline checker rejected
the incorrect assumption that these hashes were identical. The
corrected observation explicitly retains both original hash conventions
and a separate logical signature digest. Original stock gates and
historical evidence were not changed.

180 exact offline queries passed and 33,480 wrong context/signature
kind/target/receipt/hash/authority queries refused. The same u32
logical signature across distinct actual graphs does not transfer
the observed import or linked Core identity. All rows retain explicit
`execution_authority_granted=false`, with distinct observed native
graph scope versus unopened historical detached reference. No new
installed or MCP route. Uncompressed contextual report SHA256
`b829a82af79ddf1ba22815ce0294c1827d0c46b1edc1bd2637ae590d09bcc176`.

## Reproduction

Run using clean exact #1549 source and fresh isolated output:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/exact-1549 --output /path/to/new-output
PYTHONDONTWRITEBYTECODE=1 python -B check_link_binding.py /path/to/new-output --z3-package /path/to/z3-4.15.4
```
For the independent offline observations, run from this experiment
directory against the retained exact parent evidence:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B check_context.py \
 --manifest1856 ../hia-module-abi-evidence-1549-20261224/manifest.json.gz \
 --report1856 ../hia-module-abi-evidence-1549-20261224/actual/PUBLIC_REPORT.json.gz \
 --report1863 ../hia-pure-module-linked-fixture-1549-20261224/actual/PUBLIC_REPORT.json.gz \
 --report1871 ../hia-pure-four-module-diamond-1549-20261224/actual/PUBLIC_REPORT.json.gz \
 --report-eight actual/PUBLIC_REPORT.json.gz
```
Private compiler custody artifacts and original logs remain local.
