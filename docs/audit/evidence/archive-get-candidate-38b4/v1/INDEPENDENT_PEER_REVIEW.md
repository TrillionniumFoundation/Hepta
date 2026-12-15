# Archive get inlining: independent source review

**SOURCE_REVIEW_GO for the unactivated candidate.** No definite source-level blocker was found in the fixed callee-only transform or its proposed normal-author/stage-test wiring. This review does not activate the helper, regenerate HIA, execute the VM/native image, or grant a performance or whole-cold result.

## What was independently checked

The Git commit 1c4823c96d1223ced35020124fc4467e92bdf9c5 resolves to tree d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df. Its complete tools/tests directory entries bind all nine reconstruction inputs, the old codec test, the actual development Builder, and limits source. The local original bytes match those entries. This is a scoped input identity check, not a new full-tree qualification.

The admitted 38,319-byte text has 45 functions. `get(w: mutbuf, at: u64)` is already exactly `return word_load(w, at)`; it is not the earlier byte-loop implementation. The 3,825-byte helper admits only the complete fixed source SHA and byte length, checks the unique function definitions and exact wrapper AST, rejects primitive shadowing/non-call uses, and rewrites only 303 callee-name spans. Independent byte reconstruction yields the complete 40,137-byte candidate, and its complete inverse recovers the original. The full AST differs only at those names. Twenty-six function texts, including get itself, remain identical; nineteen contain only these call substitutions.

All changed calls still read the same `w` mutbuf parameter, which is not reassigned; the argument AST and source order remain identical. The actual current Builder evaluates all arguments in their original order, implements word_load as buffer.load.u64.le with the same unsigned-size wrapping cast, and explicitly does not cache memory reads or calls. These facts support the intended same eight-byte little-endian read and bounds-fault position at sufficient evaluator/native resources. They are not a separate compiler/backend refinement proof.

The proposed normal author preserves its entire former byte sequence under the documented three-part inverse: one import, the source signature/Boolean guard, and the final selection. All its other functions, including main and packer invocation, remain exact. The new stage runs after the unchanged accelerate/codec/payload/token-word/LZ-branch chain. Explicit inline_get=False returns that former chain, while invalid non-Booleans are refused. The fixed source hash deliberately refuses unrelated predecessors and double application.

The original three codec test methods are byte-identical as an entire class. The existing stage-boundary method differs only by extending the saved/checked stage tuple; all its assertions survive. Both comparison sides pause the new final transform as well as the former three later stages, and the restoration check includes the new live object. The five added source methods cover explicit selection, the full AST correspondence, non-Boolean refusal, changed/repeated input refusal, and a missing predecessor with restoration. They do not claim a native behavioral test.

## Resource and execution limits

Removing a function call changes frame/depth accounting and VM ticks. Therefore this review does **not** claim equal outcomes for arbitrary exhausted fuel, a caller supplying a depleted packed call budget, arbitrary runtimes, or every possible resource trap.

Independently rebuilt fixed call graphs are acyclic and have at most six active HIA functions on either side. Current source limits are MAX_CALL_DEPTH=256 and MAX_CALL_STACK_BYTES=6 MiB. The ordinary compiler's source frame formula is `(SSA + 2) * 16 + 640`, with the retained 2,048-SSA limit. The conservative six-frame expression including the stated 16-byte allowance is 200,736 bytes. Its public wrapper source initializes CALL_BUDGET. This is a source-model margin only; it is not observation of the final image's stack, an ISA proof, or a claim of identical VM ticks.

The root's existing six-control result and stderr were read in full and their input pins checked. They report five extracted source controls plus one existing stage-boundary control, zero failures/errors/skips; the unittest log says 3.193 seconds and the observer reports 3.752833506 seconds. They intentionally use fixed extracted source functions and standard-library AST helpers. The normal author, renderer/compiler/carrier/packer and native/VM/assembler were not executed by those controls. This peer reran none of them; it ran only its own source-byte/AST comparison.

## Remaining if the candidate is selected

The normal HIA output, normal source identities/registration and package inputs must be produced from the exact selected successor. No candidate HIA counts or emitter sizes have been measured; the frame calculation is conditional on admission under the unchanged SSA limit. The old complete-output reproduction test is retained, so a source-only default change is not an already regenerated product. Actual primitive/bounds and refusal controls plus native complete-output checks remain necessary; any native or full-cold cost conclusion must come from its own original-budget result. The currently running normal chain remains separate. If that chain is sufficient, this unactivated optimization need not be selected.

The reconstruction script statically follows the actual current source()/helpers() and five predecessor transforms. Root supplied the already reconstructed, pinned text; this peer did not independently import and invoke the ordinary author. No broader reconstruction execution or package/native qualification is implied.
