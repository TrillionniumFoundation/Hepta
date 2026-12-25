# Bounded native materialization: exact representation refinement obligations

This is a mathematical statement of the narrow typed-record materialization boundary exercised in the original verified author graph. It is not a machine-checked theorem about the HIA source implementation or its generated machine code, and is not a full compiler-correctness, sandbox, formal-release or all-input qualification claim.

## Definitions

Let a completely verified primitive Core function be a finite ordered block graph (G=(B,E)). Each block (b) has ordered typed formal parameters (P_b), ordered typed operations (O_b), and a terminator with ordered edges. An edge (e:b	o c) has ordered actual arguments (A_e), type-matched positionally to (P_c). Let (iota) be the injective, exact neutral binding from a typed SSA/block label in the current verified graph to its bounded numeric representation. Let (D) be the inverse mechanical relay on the admitted image of (iota). It does not choose a value, edge, operation, or rewrite.

The independent original full verifier and original structural witness checks remain prerequisites. Every native result must be produced by the exact pinned existing selected kernel in the current qualification, not substituted from a historical expected byte string. Every new materialization record is independently compared to the original graph transformation afterward.

## Lemma 1 — liveness record projection

Let (Min{0,1}^{N}) be the actual native parameter mask, bound to the exact ordered parameter-slot frame and accepted by the existing original reachability witness. For each block define (I_b={i:M_{iota(P_b[i])}=1}), ordered by original index. The original materialization is
[
P'_b=igl(P_b[i]igr)_{iin I_b},qquad
A'_e=igl(A_e[i]igr)_{iin I_c}quad (e:b	o c),
]
with all operations, labels, edges, conditions and non-argument terminator fields unchanged.

Under exact neutral metadata binding and checked bounds, the HIALMR01 selected record stream is representation-equivalent to this projection: its block loop visits each original parameter index once in order and emits its typed numeric pair exactly if the native mask bit is one. Its edge loop visits each argument in original order and emits it exactly if the corresponding target formal mask bit is one. The block parameter and edge argument records therefore decode under (D) to the equations above by induction on loop position (empty sequence base case; append exact current typed pair on bit one, otherwise retain prefix). The corresponding count fields equal the number of emitted pairs by the same induction. Type preservation of each retained edge position follows from original positional type matching and application of the same ordered (I_c) on both lists. Native root and resource mask checks plus the independent original witness retain every original entry/resource root; this argument does not replace reachability correctness or the original complete verifier.

The actual closed corpus: 126 functions, 1,777 blocks, 2,053 edges, 12,993→8,087 parameters, 15,921→9,843 edge arguments; all 3,391 resource parameters retained. See independent actual HIALMR01 qualification #2272 and W48 actual transform capture #2265.

## Lemma 2 — forwarding record relay

Let ((A,R)) be the current actual native forwarding result, with active bit vector (A) and ordered rewritten edge records (R), bound to the original verified function and accepted by the original structural forwarding guards (entry active; removed blocks strictly admissible empty forwarding jumps; retained edge source/target/arity/slot geometry; no rewriting an edge whose original target is active).

The original materialization constructs blocks in original order for which (A_b=1) and maps each corresponding (R) target and argument slot to the exact original label. Under injective neutral block/slot binding, HIAFWM01 emits exactly this retained order and the typed target/argument records, and their mechanical decode equals original apply. Proof: induction over original block positions with no record on a zero active bit and append exactly one mapped block on a one bit. Within the retained block, induction over its original terminator arm order yields the same sequence of target and typed argument labels; the exact geometry and original guard ensure every emitted target and argument lies in its admitted mapping. Operations and untouched terminator fields are carried without a new semantic choice.

This is an equivalence of materializing an already accepted native decision, not a proof that a particular forwarding decision preserves arbitrary program behavior or a replacement of the original cycle/candidate decisions. Actual W48 corpus: 1,777→1,520 blocks, 257 removed source jumps, 2,053→1,796 retained edges, 267 actual target changes including one changed argument vector; independent native materialization evidence retained separately.

## Lemma 3 — bounded fold record relay

Let the current actual original fold result for a verified input block contain a typed action per ordered input operation and a slot alias vector, independently admitted by the original fold guards. The HIAFMR01 v1 domain used by the original closed actual graph is explicitly restricted to identity aliases and actions KEEP, LITERAL and DEAD_LITERAL; other alias/duplicate modes are refused rather than mapped to an old implementation silently.

KEEP emits the original opcode, typed operands, output and static attribute in its original order. LITERAL emits the original typed output slot as a constant with the exact native-provided literal bits (with zero operands), without recomputing arithmetic. DEAD_LITERAL emits no row. Terminal references are copied through the identity typed slot map. By induction over ordered original operations, these exactly match the original ordered materialization for this domain. Counts are the number of non-dropped rows. The declared native input bytes and original verified typed metadata fix every emitted label and static attribute. The original verifier checks the resulting graph independently; this lemma does not assert soundness of arbitrary constants, nonidentity SSA aliasing or duplicate elimination.

Actual closed graph in #2271: 1,520 blocks; 8,227→8,057 operations (4,568 KEEP, 3,489 LITERAL, 170 DEAD_LITERAL, zero duplicate, all aliases identity). The unsupported cases remain explicitly separate obligations.

## Composition and limits

Conditional on all three original native semantic decisions, witnesses and neutral bindings being accepted, Lemmas 1–3 give equality of the selected mechanically decoded graph to the original independent materialization, in order. Thus exact verified intermediate canonical bytes and final bytes agree, without deriving graph semantics from final-byte formatting. The full original verifier must run before and after each selected stage; its independent result and the separate original reference are never an output fallback.

The independently verified final formatting leaves and native assembly renderer establish a *different* representation property on the fixed original final graph: all actual final canonical bytes and actual assembly bytes, not program execution. Their byte identity cannot substitute for the three original semantic witnesses. The historical B3 fixed-point/loaded image evidence and any matching-current cold gate remain separate. A formal all-primitive-input compiler theorem would additionally require proof that the compiled machine code refines each bounded implementation, proof of complete native arithmetic/SSA semantics and resource safety under all admitted inputs, and independent acceptance of all release/ordinary installed/default paths. Neither finite actual corpus coverage nor these conditional mathematical lemmas establish that theorem.
