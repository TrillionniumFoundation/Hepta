# General Direct v5 pure-scalar plan native comparison (#1549)

The exact #1549 source is `50fa70272c8f5528172b644b21d3d5630890e451` (tree `7525e5bbc2edd81efe5c127950244954aa06df04`). This is an evidence-only continuation of original stock #1567 and explicit specialized leaf #1572. **The four specialized-profile scope refusals remain valid.** The separate already-existing general Direct v5 plan admits the same original `sum_8` and `edge_swap` primitive Core function bodies without modifying any instruction, type, signature, effect, or default profile. This is hosted Direct, not B3 selfhost.

Two explicit agent-supplied register maps (caller-only and wider callee-save), reviewed instruction selection, exact block/function order, and a no-plan Direct incumbent are compared to exact original current B3, C++ and Rust comparator objects, using the identical previously observed corpus and same native SysV full-u64 function-pointer caller. Existing plan checker inclusive noninterfering intervals and independent compact-frame witness matched the emitted frames. Five actual negative controls refused atomically: sum and loop overlap each, duplicate block, forbidden register, stale Core. Original source plan/compaction/build tests 20/20 PASS. These are bounded plan witnesses, **not independent full-machine semantic refinement**.

Three actual emitted objects:
- Direct no-plan: text1162B, edge224B / sum240B frames, `832ba34e...`.
- v5 caller-only: text992B, edge160B / sum192B frames, `58d198a5...`.
- v5 wider: text981B, edge112B / sum192B frames, `2a400c04...`.
The original ordinary Direct linked-object builder (GNU ld) accepts exactly its existing abort import, two local wrapper calls and two abort calls. All four call relocations independently resolved and replayed for each actual linked object; all remaining text bytes exact. The single abort PLT relocation was independently audited. No host C++ codegen of HIA; C++ compiles only the independent observation harness.

Actual same AI MAX physical run, fresh six-arm timings using exact previous current #1549 comparator objects: 49,152 correct full-u64 calls; 17,842,176 timed calls, 11 paired rotated/reversed rounds per arm and exact checksums. Exact source claim and fresh #1549 cold native B3 readback; original bounded180-second process and3-second cleanup gate passed. Independent readback confirmed every object, linked artifact, corpus and driver byte digest.

| Fixture | B3 median ns | C++ | Rust | Direct no-plan | v5 caller-only | v5 wider |
|---|---:|---:|---:|---:|---:|---:|
| sum_8 | 12.772 | 4.477 | 4.485 | 15.289 | 11.248 | 11.008 |
| edge_swap | 176.374 | 35.249 | 10.429 | 201.459 | 158.837 | 194.087 |

Best sum_8 wider paired median speedups: 1.164x B3 and 1.379x no-plan Direct,11/11 wins each. Best edge_swap caller-only: 1.115x B3 and1.269x Direct,10/11 wins each. Both selected plans have zero paired wins against C++ or Rust across either fixture. The wider edge plan is slower than B3 (0.911x,1/11 wins), despite its smallest frame. **Retain negative.** The exact static nonzero backedge path is 43 instructions for all three Direct variants, with stack-reference instruction counts33/25/12; reducing memory references or frame size is not a reliable latency proxy. This static observed path classification is not measured CPU cycles or proof. Full arithmetic/loop competitiveness remains open.

Reproduction: run `qualify_v5.py <exact #1567 stock.hepta> <new output>` under exact #1549 source. `diagnose_static_loop.py <that output>` uses actual objdump. Physical benchmark requires separate unchanged original cold/source ownership gates, exact prior comparison custody and new isolated directories. No production, installation, other profile admission, or mainline change.
