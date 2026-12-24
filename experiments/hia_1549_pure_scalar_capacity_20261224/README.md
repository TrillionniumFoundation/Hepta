# Exact current B3 pure scalar 8192-operation boundary and independent objects

Source #1549 `50fa70272c8f5528172b644b21d3d5630890e451` and tree `7525e5bbc2edd81efe5c127950244954aa06df04`. Current fresh actual B3 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`. Original MiB limits and 180+3 second physical process/cleanup gate unchanged. Synthetic effect-zero one-block pure u8 functions only; no agent schema, memory/loan, owner, installation or runtime changes. The exact generator re-admits original standalone and combined same function bodies through stock hosted Core verification (not native qualification).

The independently repeated three-module fixture has 24 functions per module, 128 operations/function, each 3072 operations. Distinct scalar input arities1/2/3 with wrapping u8 arithmetic. Original combined stock source contains precisely the same 72 function bodies, total9216 operations, no changed instructions. Additional prefixes isolate the cap (64×128=8192 vs 65×128=8320), both below function/block/source/output limits. Actual current native B3 calls:

| exact native original input | operations | result |
|---|---:|---|
| mod0 | 3072 | 62,616-byte object |
| mod1 | 3072 | 63,336-byte object |
| mod2 | 3072 | 64,056-byte object |
| capacity64 | 8192 | 167,616-byte object |
| capacity65 | 8320 | atomic 0xffffffff refusal |
| combined72 | 9216 | atomic 0xffffffff refusal |

Both over-limit cases recorded native instruction counter8192, diagnostic reason261/phase54, source/output unchanged, no host codegen or limit change, no refusal output published. Three actual independently emitted B3 objects linked as **disjoint** exported scalar objects via external GNU ld, all72 exact public symbols and185,904 complete native text bytes verified byte-for-byte at nonoverlapping contiguous placements, no imports/relocations. Linked199,616B SHA60809770212cc1cef7517cb512e13198d0bd425304399b2918023443825047c2. Actual native aggregate library observed18,864 complete u8 return values versus independent oracle (exhaustive one-input u8 for every mod0 function, bounded fixed varied tuple corpus for mod1/mod2). No cross-module HIA calls were made in this disjoint aggregate experiment: independent ordinary object linkage is not whole-program HIA selfhost or proof of arbitrary larger language programs.

Actual bounded original process exit0 and verified clean ECHILD; independent readback rehashed all six original sources, all six complete native output preimages/payloads, each accepted object, refusal absences and linked actual aggregate bytes. Raw report022d6163c61a78ceecede89870afba3eb13eaca9d7ba79ec577263c203633bae. Future true HIA-typed scalar native cross-module linkage of the separately generated explicit workspace (9649 operations, 48 imports) is a separate experiment. Do not infer it from this result.

Reproduce exact fixture with `PYTHONPATH=<exact #1549 source> python generate_fixture.py <new output>`. Actual physical `stock_capacity.py` requires a fresh exact current original cold B3/source gate and resource preflight. It runs raw native compiler independently inside existing bounded observation; no host compilation of HIA target bodies. No production or mainline activation.
