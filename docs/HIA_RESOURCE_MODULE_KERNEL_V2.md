# Resource module kernel v2: full selfhost frontier

**Current source status: SOURCE-REGISTERED; generated v2 assembly checked.** This source candidate registers the v2 files, discovery resources and explicit public-builder candidates. The three v2 assembly sources have been regenerated twice with identical bytes and checked by their official generators. Fresh-cold qualification of this registered source, native full-f0 qualification, installed-package qualification and MCP qualification remain pending. Source/reference results are bound to their recorded source identities and do not establish native qualification.

## Historical author checkpoint

The following text preserves the original c626 author checkpoint and its then-pending plan. Its references to an unregistered draft, three new files, pending generation or null results describe that historical checkpoint, not the current source status.

**Unregistered author draft. New execution results are null.** Three new source files; the frozen resource-v1 inputs, original compiler, owners and limits are unchanged. Generated v2 assembly is pending actual generation.

## Exact source and remaining differences

The original target is `examples/hia_bootstrap/selfhost.hepta`, Git `87bcf08aeec70fb62379ad18ec1e7d7169167685`, 466,227 B, SHA-256 `afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76`. All 125 functions are reachable from f0. There are 1,470 blocks and 8,136 operations; the original limits leave 3 functions, 66 blocks and 56 operations. The largest function has 62 blocks and 846 distinct SSA names; at most 9 function parameters and 14 block parameters occur. This is source inventory, not a new execution.

`f0(readbuf, mutbuf, mutbuf) -> u32` retains input/output/workspace order. The other 124 functions return u64. All 125 retain read/write/trap, mask 14. Original `f110(bool,mutbuf,u64) -> u64` adds a necessary internal bool signature that cannot be replaced with a scalar or removed.

| Boundary | Frozen v1 | Minimal successor |
|---|---|---|
| Result | u64/type1 | u64/type1 or u32/type3 |
| Internal formal types | u64/readbuf/mutbuf | Add bool/type5 for f110 |
| Public bool inputs | Not admitted | Remain refused until an owner binds canonical 0/1 |
| Borrowed vector | Complete ordered types | Preserve original R/W/W; descriptor slots remain 16 B |
| buffer.len | Already supported by original operation | Preserve all 12 uses; no new lowering |
| buffer.fill_range | Outside v1 policy | Admit five uses through original bulk functions |
| Direct self call | Rejected | Exact immediate ret of the same call-result SSA only |
| Other call cycles | Rejected | Original non-self DAG check unchanged |
| Old profiles/resources | Frozen | No edits or automatic selection |

Fill-range occurs in f0 three times and f1 twice. The sole self call is f45 b10, immediately followed by `ret(v148)`. The non-self call graph is acyclic. Function bodies, effects and readbuf/mutbuf order remain unchanged.

## Source reuse and semantics

The new adapter derives from the frozen v1 container. Original parsing, CFG worklist, parallel edge copying, resource origin joins, frame setup, argument copies, operations and effect checks remain byte-identical selected definitions. Newly reachable `bulk_range_guard`, `bulk_buffer` and `operation_dispatch` are also selected unchanged. Only fill_range is added to the opcode policy; other bulk operations remain excluded.

The direct-tail transfer branch is taken verbatim from original `instruction`. Every argument is first staged in the scratch slots. Both words of resource descriptors are reloaded before jumping to the declared entry after its prologue; the frame and result pointer survive. The single-result adapter records the exact SSA and accepts only its immediate return. It does not read a nonexistent recursive return area or place self edges in the ordinary call DAG.

This does not admit general recursion, allocation, resource returns, multiple results or instruction-created loans. It is not a universal termination proof. The original f45 tail path is guarded by nonzero count, passes count minus one, and retains the original checked shift by 8.

Original fill_range validates mutable authority, usize offset/count and u8 value. It checks offset, then count against extent-offset before writing, including empty ranges. Zero count skips the derived pointer and write. A later trap does not roll back earlier independent writes.

## Independent v2 object contract

- Profile `hia.resource-module-kernel.v2-linux-x86_64`; packet `HIARSC02`/version2; ELF marker `HRK2`.
- Internal namespace `.hia_resource_kernel_v2.`; public prefix `.hia_resource_entry_v2.p`.
- Complete ordered vector and result code `r01` or `r03`; original mask14 remains `e0e`.
- Original 22-word import record, 16-byte internal slots, 128-B complete public symbol bound.
- The original 13-B wrapper uses RDI for slots, RSI for an 8-B logical-result area and RAX for zero status. A logical u32 must occupy the low 32 bits with the upper half zero; logical 0xffffffff is not wrapper failure.

Internal bool values arise through verified Core/HIA calls. Public bool entry arguments are deliberately refused by this draft. It performs no normalization of arbitrary machine words into booleans. A future public bool owner would need exact 0/1 admission and actual type5 descriptor binding. Full f0's public R/W/W signature has no bool argument.

The source emits no new owner, frontend, linker or descriptor acceptance. No produced target has been qualified by this draft.

## Concrete companion delta plan

1. **Frontend:** independent source/image/schema; JSON literal `hepta.hia.rsrc-json.v2` stays under the original 24-B packed-literal limit. Retain the decoder/renderer; admit bool only in internal formal/import vectors and u32 in single-result vectors; preserve the distinct parameter subset. Emit HIARSC02/version2. Retain 8-MiB JSON, 1-MiB packet and node/depth bounds.
2. **Linker/bridge:** distinct HRK2/HIARLK02/HIARABI2/version2 identities. Parse return type from the real public symbol and put it in descriptor word10/byte80, replacing v1's constant1. Bind full actual symbol, object, wrapper, descriptor, image and effect mask. Keep 256-B descriptor, 128-B name, 64 objects, 1-MiB object and 8-MiB linked output. Refuse public bool for this first successor.
3. **Whole-Core policy:** add u32 scalar/block/result support, internal bool parameters and fill_range. Keep no allocation or returned loans. Admit exact direct self-tail shape without weakening the native non-self graph check. A host precheck cannot substitute for native parser enforcement.
4. **Owned regions:** use logical argument indexes, preserving create-only files, original reads, disjoint ranges and canaries. The first gate owns one read-only input and two independent mutable regions, each at most1MiB under the original process memory bound. Retain actual PROT_READ on input; do not temporarily write it. Read the full result word and check u32 high bits. No larger/aliased physical resource set is accepted by this plan.
5. **Module grouping:** initially one module with all125 bodies and zero import stubs. One function per module would exceed the existing64-module/object bound. Future partitions must keep local+import function records at most128 and preserve bodies, actual types and source identities.

The separate public-entry directive is a framed representation layer, not a change to original function bodies or private-Core scalar exports. Retain original whole-file and function SHA alongside the independently hashed frame; do not call the framed assembly the original466227-B file.

## Positive qualification plan

All phases require actual fixed source/tool identities, full streams/receipts/outputs and final terminal joins. A phase does not substitute for the next.

| Phase | Positive workload | Acceptance |
|---|---|---|
| Generation | Two official generations plus --check and original-definition identities | Actual equal bytes, all original capacity checks, verified Core roundtrip |
| Finite reference producer | Nine new Source methods: internal bool/u32, u32 import, R/W/W fill_range, resource tail swap/nonfirst entry, ordinary call | Original2M VM per observation; complete object bytes and refusal output preservation |
| Full original f0 object | Original125 bodies, originalmask/order, one module, f0 export | Native producer under original20s child and180+3 owner; full HRK2 bytes and125 typed symbols bound |
| Owned ABI | Logical u32 0/0x80000000/0xffffffff; unequal R/W/W extents; empty/full finite fill ranges | High32 result bits, both mutable images, protected input, canaries, actual descriptor words |
| Tail | Scalar recurrence with independent integer oracle; unequal two-word mutable descriptors swapped before tail; nonfirst entry | Actual expected values/bytes without recursive stack growth; both words exercised |
| Original helpers | f110 false leaves state, true records originalcode; f45 zero count and fitting mode2 byte emission | Original bodies plus independent byte/word oracle; no claim that f45 tail ran unless separately observed |
| f0 compiler | Valid scalar, shifts, borrowed copy, loop and tail fixtures; then original selfhost bytes | Full bytes match independently bound existing compiler on same inputs; original budgets/custody |
| Bootstrap | New f0 compiles original compiler; subsequent fixed-point/canonical-byte checks | Actual builds and target runs; only then assess wider selfhost claim |

Keep useful tail refusals (other returned SSA, continuation/edge after call, wrong arity/type, mutable alias, non-self cycle) and bulk authority/type/effect/void controls. These supplement valid cases. Any trap-prefix control must use an owned region and retain actual prefix bytes and process termination; a signal alone is not rollback evidence.

Do not increase the2M VM budget to replace native full-object compilation. Existing20s compiler-child,180+3 owner,1MiB source/output/workspace,128/1536/8192,16parameters,2048SSA,262144Core-nodes and12000relocations remain. New complete-f0/front-end JSON size, producer capacity and native elapsed times require actual measurement.

## Evidence state

One local AST-only attempt was rejected before process creation because exec-server was unavailable. It was not retried. New AST/generation/reference/native/qualification results are null; nine Source methods are definitions only. No product imports or tests executed.

Prior v1 evidence (9Source, finiteVM observations and native emission of original f121's ten-function object) remains attached only to its original sources. It transfers neither to fullf0 nor to newR/W/W ownership, installation, MCP or the future frontend/linker.

Primary Git blobs:

- Original semantic author `5a509c2592420c6fcb869be2dc41da2e1630a419`.
- Original module container `159ba29ac5ec5f616f63298d2b163e6c84cf7cef`; declared-effect helper `5538766c8133452a93a2c71e90e4608bdcbfced0`.
- Frozen v1 object `60de242e7569d7bced3522b562483e32b812dcc3`; selector `d98a61d63f401132765df55818d2d51580192963`.
- Original return/tail result rules `1dac7fb2fb0985076288e9ca6a8fd62a8bc081dc`; existing tail fixtures `6037422784d03ada89b0f7e1678e454185d0d2ee`.
- Independent runtime semantics `dd24880949eef55aa7516ddafe9e023c09ec48d6`; peer tail-source note `3c404d575d067f77f0866d864ca7fe791b8e3800`.

The author baseline is actual commit `c626bd21d037464e068f6fd951f8473d046fe927`, tree `dd1bfc7f250263ef995e96d4eb39e9621379efec`, 3,358 files / 90,183,508 B. Its complete actual Git tree was matched against map `441528804520791b2988b35ea594843012a27e8b`; the five frozen kernel files match their previous bytes. The three new paths are absent from that parent. Frozen Backend inputs are untouched. A future successor commit, generated output and companion qualification identities remain null until actually observed.
