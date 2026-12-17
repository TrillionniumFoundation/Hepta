# Active frames and real ABI spill/reload: bounded mathematical qualification

## Frozen candidate status and permitted operation

This is a source-only proposal. No new Lean, HIA, native target, installed diagnostic, or CI has run for this candidate. Only an explicit review of this exact package can authorize its one attempt. The proposed fresh isolated branch is `audit/hia-private-active-frames-38b4-v1` with unique parent `76af5b6c6f8ba1de6cececcb4c5121809638e53b`. The workflow rejects any run attempt other than 1. There is no rerun, fallback, larger deadline or automatic successor.

The proposed job installs the same complete fixed Lean 4.19 archive once, using the original installer and the original 180 seconds plus 3 seconds cleanup owner. A second original owner permits one Lean invocation, 60 seconds plus 3 seconds cleanup, on one combined module. It checks exactly 79 named declarations: the previously qualified 46, the uncompiled 26 active-frame statements, and 7 new spill/reload composition statements. It executes no HIA program or generated machine code.

## Prior actual result and failures retained

The parent commit's original run 49986833695, attempt 1, is `PASS_NEW_CALL_RETURN_COMPONENT_ONLY`. Its original artifact 17087105482 is 944738 bytes, SHA256 `b9c2a32e5a8ac82ac50819ebe4af6fc50ccab020e00b95f46c954f9b2a582d16`. All 46 members and all original sources were read. Lean returned 0 in 3427762455 ns. Its complete 4577-byte stdout contains the exact 46 declarations and only the original permitted foundational axioms. Both original owners completed and established ECHILD. Its 2347608-byte olean has SHA256 `80bd42f65e040c1e4913cb655e30fef6e657c30d17d4f0b1c80cd41d5252572c`.

Earlier original runs 49979078522 and 49984464835 remain whole qualification failures. The first had Lean elaboration errors. The second produced Lean return code 0, but its single-line report parser rejected four line-wrapped axiom records. The successful third run used a reviewed complete-record parser without weakening the axiom whitelist, warning/error rejection or resource limits. It did not relabel the second run. All three complete original ZIPs and decoded job logs remain privately retained; none is pushed into this public source tree.

This parent qualification is mathematical. It does not certify all 127 generated functions, an x86 ISA decoder, actual mappings, all body footprints, final relocated executable bytes or the integrity of arbitrary borrowed addresses.

## Exact source composition

The combined `formal/HiaPrivateActiveFrames.lean` is exactly:

1. The entire previously qualified 40302-byte `HiaPrivateCallReturn.lean`, SHA256 `7046a82e96e88200b422fa197f39fbc8f01dcc886b7c4a898cac6bf2dac4175d`, unchanged.
2. One LF byte.
3. The 21760-byte active-frame fragment, SHA256 `73d318c1cd97c19f5548bf22ffbeeba5713cc76cda1db4e0a72216dc60e791c2`.
4. One LF byte.
5. The 11402-byte spill/reload fragment, SHA256 `731033bcf1704551790728c8adde520378f966d3f9f5006ff6e67ab838fd7dd6`.

Total: 73466 bytes, SHA256 `497a7bab0e8e4f3200e70798feb1855f26330fa369ce2422418ff684a0266292`. Splitting at these exact extents recovers all three inputs. The old 46 source's historical comments are deliberately preserved along with all its proof bytes; current qualification status is given above and by original CI records.

The active fragment descends from source003 (21623 bytes, SHA256 `7cbf25652aabc197de366636301673ae773c45becf14eb35565809433b4dbd2f`). The present revision changes only one historical comment to say accurately that earlier tactical corrections preserved mathematical statements rather than all original proof bytes. Source003 itself made explicit reductions for four closed counterexample proofs and renamed one unused binder; it did not disable linters or weaken a theorem. No Lean invocation has checked the new 26 or 7 statements yet. The exact data-only splices and inverse restoration are retained separately for review.

## What the 26 active-frame statements establish

A frame has base B and allocated size F. Its ordinary local region is [B-F,B-16). Its four protected words are the packed budget at B-16, the scalar-output pointer at B-8, the saved caller RBP at B, and the return address at B+8. Protecting only the top two words cannot protect the packed budget or output pointer.

Well-formedness gives 16 <= F <= B and B+16 < 2^64. A newest-first descending frame list places each younger protected high endpoint below every older local low endpoint. The proofs derive pairwise separation and show that any checked local span owned by any active caller avoids every active protected region. Therefore a legitimate callee result buffer can reside inside an older caller's local frame. It need not be outside the private stack.

External roots use a separate contract: their whole span lies below the private-stack low bound or at/above its high bound, and all active protected regions lie inside that stack interval. A checked nonempty subspan inherits no-wrap, write permission and separation from its root. Numeric bounds or writable mappings alone do not authenticate such a root. Counterexamples explicitly show caller-header corruption missed by a callee-only check and budget corruption missed by a return-header-only check.

The inventory formula is F=16(n+1)+640 for 1 <= n <= 2048, giving 672 <= F <= 33424. Actual parameter/SSA slot indices require the parser's distinct-name inventory, not the numeric spelling of a name. A 16-byte slot at B-32-16i with i<n is wholly in [B-F+640,B-16). Its two 8-byte value/length halves inherit the checked contract. At most sixteen staged 16-byte arguments lie at P=B-F; the scalar result lies at [P+512,P+520). Both are below the slot area P+640 and are disjoint.

## Seven new ABI composition statements

The composition does not assume that an entire trace already preserves protected bytes. It classifies each byte write into one of three concrete address obligations: (a) younger stack storage below the current body's local low P; (b) a checked local span owned by an active frame; (c) an externally separated buffer-root span. These are still obligations to be established for the real instruction trace. They are not inferred from a register name or from mapping writability.

The younger-storage lemma derives exclusion from the descending layout, including the new callee's E8/PUSH/metadata initialization below the older caller's P before that callee joins the active list. The trace lemma derives `SafeTrace` from all three categories, frame well-formedness, the descending layout and the stack/header interval relation.

The spill initializer models two real little-endian 8-byte stores at B-16 and B-8. It proves that both complete encoded words are initialized without aliasing. Combining that fact with the derived trace exclusion and the previously proved four-word preservation gives the original budget and output pointer when their words are read and decoded. Word-size bounds remain explicit; the model does not conjure mapped addresses.

For a packed budget 512*remaining+depth, the next-call reload theorem derives the exact existing guard condition and exact accepted debit. It uses remaining<=6291456 and depth<512, and characterizes guard acceptance rather than assuming every call succeeds. A returning callee may leave RDX holding its output address. The parent's next E8 prelude must reload its saved budget; there is no callee-saved RDX requirement.

The scalar-result lemma derives preservation of every active protected byte for an 8-byte store at the caller's reserved P+512 word, from inventory layout and active-frame separation. A concrete counterexample shows distinct budget and output-pointer reload values, so treating the return's RDX value as the budget would be wrong.

## Relation to the named 127-entry and body observations

The privately retained exact-name entry report is 110499 bytes, SHA256 `b77822aeda2148c9d0c3afc21b7487a62d98e22b127367f39fb6aa99cb80f1a8`. It reads full names from actual workspace/packet slices and matches all 127 complete entry prefixes. Its actual frame sizes range from 720 to 15280 and all follow the distinct-inventory formula. Every prefix has the accepted-budget guard, PUSH/MOV frame setup, chunked stack allocation and probes, both metadata spills, and parameter copies.

The separately retained pure-data body report is 1043319 bytes, SHA256 `46e9f7daaa39f1970859089367ea02242e4480e9cec3bf59113e28929f10e1ef`. Prefix matching and a rejecting finite body recognizer cover both objects' 650842 text bytes. The recognizer accounts for 97662 body instructions, 1882 ordinary calls, one f45 tail-self jump and 400 return suffixes. Every normal call has LEA RDI=[RBP-F], LEA RSI=[RBP-F+512], then MOV RDX=[RBP-16] before E8. Every return suffix reloads RDX=[RBP-8], writes one 8-byte scalar through it, and executes LEAVE/RET. All fixed control relocations and external-call relocation records were accounted for.

The same report finds 37637 fixed RBP-relative stores wholly in [-F,-16). Non-frame writes match the source inventory: 34 byte stores, two 8-byte stores and five range fills; non-frame reads match 154 byte loads and one 8-byte load. This is a concrete finite source/byte relation under the reader's unverified instruction-effect projection. It is not a Lean ISA-refinement theorem, and this CI does not execute or import that reader or those native objects.

The conditional body RSP observation assumes that each ordinary callee returns with caller RSP/RBP restored. The old 46 theorem gives restoration only after its own header-byte, body-frame, mapping/mode/fetch and return-address conditions are supplied. The new classified-write lemmas contribute header integrity; they do not replace those remaining premises or prove the unverified decoder. The tail-self branch retains its current frame and result pointer and targets the post-prologue body entry.

## Explicit remaining obligations

Actual accepted guard instructions must refine the packed arithmetic and preserve the required state; the real call site must have RSP=P, and relative calls/branches must bind the immutable final loaded image. Source-level buffer origin propagation must refine actual pointer/length slot transfers, preserve SSA values, and connect initial values to authentic ordinary-memory roots. The numeric 34/2/5 store inventory alone cannot establish their dynamic addresses or disjointness.

The initial private stack and external buffers must have the claimed no-wrap canonical addresses, access permissions, nonconcurrent ordinary-RAM behavior and lifetime. Mapping and ownership must remain stable. The caller-provided output pointer must be the actual reserved scratch word, and metadata initialization must have the claimed real write effect. Lower stack limits, E8's physical return-address reservation, processor mode and exceptional/interrupt behavior remain explicit model/loader obligations. Preserving protected words is not a proof that all other program values or arbitrary application semantics are correct.

These conditions must not be replaced by a blanket premise that the whole program is safe. This candidate adds geometric and byte-value composition; all flags for full body refinement, physical mapping establishment, borrowed-root authenticity, the finite decoder, x86 semantics and the final loaded image remain false.

## Frozen execution closure and unchanged gates

The archive is exactly 343842845 bytes with SHA256 `6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe`, downloaded from the fixed Lean 4.19 release URL in the unchanged lock. The main Lean binary pin is `92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023`; the Omega olean pin is `4b2613345cb64b57ac4f8a0183f43e1afe4138ef8eaed2158e9d053107262491`. The unchanged 22994-byte dependency inventory, 517-byte lock, 4867-byte installer and 17601-byte process owner are copied exactly from the qualified parent. The owner SHA256 is `36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2`.

The installer performs one fresh physical extraction of that complete archive. The checker inventories its complete content closure, including resolved internal symlink contents, before and after the proof. Earlier 809 physical identities are not inherited. No extra package download, import path, project build, target program, native diagnostic, hidden elaboration admission or old olean reuse is permitted. Python, standard library, OS/kernel and fetched immutable CI action implementations remain execution TCB, as in the parent plan.

The proof subprocess remains bounded by the original owner at 60+3 seconds, with 4 GiB address space, 16 MiB file size, 128 descriptors and zero core dump limit. The archive/individual/aggregate read bounds, owner implementation, one-Lean command path, per-phase 180+3/60+3 budgets, workflow ten-minute outer cap, checkout and artifact action pins, upload retention, and resource policies are unchanged.

The qualified-name list is exactly the 79 source `#print axioms` directives, and the bare theorem inventory must agree in order. The complete-record parser is byte-identical to the successful parent: whole stdout <=64 KiB, each list record <=4 lines and <=1024 characters, exact grammar, unique known declaration names, no duplicate/unknown axioms, and only `propext`, `Quot.sound`, `Classical.choice`. Any diagnostic text, malformed/unknown/truncated record, missing theorem, nonzero Lean exit, nonempty stderr, changed inputs/checker or absent/empty/oversized olean prevents PASS. No linter is disabled. The actual Lean return record is saved before parsing.

## Success, failure and retained evidence

Only original owner completion before deadline with complete cleanup/ECHILD, all unchanged source/tool/checker maps, Lean rc0 and complete strict axiom output, a nonempty freshly generated olean and all 79 expected declarations can produce `PASS_NEW_ACTIVE_FRAME_COMPONENT_ONLY`. That status has the limited mathematical scope above.

The workflow retains its exact nine source files, run/attempt binding, raw installer and Lean output, both original owner requests/receipts/returned results, all maps and produced olean. Any failure is retained as an original failure. Its source may be corrected only in a separately reviewed new identity; there is no automatic repeat or budget increase. Raw artifacts and physical maps stay private.
