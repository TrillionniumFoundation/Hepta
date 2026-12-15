# Archive get-call inlining candidate

## Purpose and exact scope

This is an unactivated source candidate against product `1c4823c96d1223ced35020124fc4467e92bdf9c5` / tree `d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df`. It targets call overhead in the cold archive actor. It has not changed that frozen product, run its normal HIA generator, or gained native, timing, cold-chain, installed-entry, or whole-delivery qualification.

The exact admitted author text is 38,319 bytes (SHA256 `1a53b31468d66d0c63872ea21f89c8b4afdc6e49f3fa400d81e5308ab92f691f`). The existing wrapper returns the primitive `word_load(w, at)` directly. The candidate changes only the callee name at 303 fixed call sites. The two arguments, their order, every condition, operation, return, and all other text bytes remain unchanged. The wrapper itself remains. The output is 40,137 bytes; the entire inverse reconstructs the admitted original, and the entire AST matches the original after exactly those 303 callee substitutions. The primitive's existing bounds/trap behavior remains. This structural argument still requires native output comparison before execution qualification.

## Prepared normal-author integration

The four proposed production files are:

- `integration/tools/hia_cold_archive_get.py`: the fixed-source transformation (same bytes as the standalone helper).
- `integration/tools/generate_hia_cold_master_archive.py`: appends the transformation after the unchanged five preceding stages. The explicit Boolean `inline_get=False` retains the complete earlier profile; the candidate default and explicit true select the same transformed text. Non-Boolean values refuse.
- `integration/tests/test_hia_cold_codec_loops.py`: pauses this additional later stage on both sides of the existing codec-stage comparison. The three original codec test methods and all of their assertions remain AST-identical. The existing stage-restoration control now observes all four later stages.
- `integration/tests/test_hia_cold_archive_get.py`: five source controls for complete original/default identity, full AST correspondence, Boolean options, changed/repeated input refusal, and predecessor refusal with restoration.

The integration files are copies under this evidence directory, not an activated product tree. `prepare_integration.py` records the complete inverse of its two existing-file edits. The new test file is also pinned in `SOURCE_INTEGRATION_RESULT.json`.

## Actual source controls

The isolated source check ran six methods successfully, with zero failures, errors, or skips, in a 3.752833506-second measured wall interval. It evaluates only the extracted candidate `source()` function, pinned strings, and the retained standard-library AST transformations. It includes the five new controls and the existing codec stage-boundary control. It does not import or invoke the normal author module, renderer, compiler, carrier template, packer, HIA VM, assembler, native image, Worker, or installed fixture. This is source control evidence, not a normal-author production receipt. `SOURCE_INTEGRATION_STDERR.txt` is the complete original output.

The other three original codec controls require normal HIA generation and were not rerun here. Existing source53 and old native/cold results keep their original subjects.

## Remaining integration gates

1. Complete independent source review of the helper and integration copies.
2. Decide from the current ordinary cold-chain result whether this candidate is necessary.
3. If selected, regenerate the actual HIA archive through the normal author and retain its complete outputs; verify reproducibility and the original stage controls.
4. Compare the complete native outputs and all original refusal cases on the same inputs, preserve original owner/time/resource contracts, and measure the intended workload.
5. Rebuild the new normal package/source identity and take that source through its own ordinary prepare, construct/export, cold, installed and runtime consumers. Do not transfer `1c4823` receipts to it.

There is no new performance result and no claim that this closes the previous 180-second cold deadline or the separate installed rc65 result.

## Call-budget and tick scope

Independent source review passed (review blob
4bd226851d432c819119e2fcae89b2d91c569ec5). Removing a get wrapper also removes
its call-depth/private-stack charge and changes interpreter tick use. The
argument/value/load relation is preserved; arbitrary already-depleted budgets
are not claimed equivalent. The actual 45-function source graph is acyclic
with longest path 6. A conservative frame-model estimate is 200736 bytes under
the existing 2048 SSA limit, below the standard 6 MiB budget. This is a source
model margin, not actual emitted-frame, native-execution or ISA qualification.
The new HIA output still needs its real admission limits checked. No native
execution or performance result is added by this review.

## Actual shared-renderer admission

The fixed old and candidate author texts were subsequently passed through the
real bulk_word_document and render_assembly functions, then complete portable
Core admission. The old assembly exactly reproduces e1fbdc0ed0fbbfc8cc7faf328194330401ed7467
(217398 bytes). Candidate assembly is 895de9e95b53e08b479c15256dc1e3844694ae95
(229271 bytes). Both have 45 functions and 846 blocks. Candidate metrics are
3779 operations, 4625 including terminators, max SSA high-water 1458, 459 calls
and 329 word loads, all within the original limits. Actual old metrics are
3489/4335/1419/762/26 respectively. Sixty-seven fixed original dependency files
were equal before and after. This closes the real HIA representation/admission
check; it does not execute the full author entry, native codegen, VM or target.
Total source observation was 3.117811 seconds, not a runtime benchmark.
The first observer launch stopped before imports because its relative source-map
locator was wrong. That locator was corrected; no target run was retried.
