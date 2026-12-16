# Private compiler header word candidate — source review scope

The current normal author is the full 96283-byte a44802ed7a96e21f4efa031980aaf12bec6ffdee file. Its actual materialized compiler source has 127 functions and 187 state_get32 calls. The earlier assumption that all calls belonged to the documented 15 header offsets was rejected by the first reader and is retained with its original failure.

The fixed header set has 179 actual calls at 13 offsets. Declared offsets 104 and 136 currently have no reads. Eight further calls belong to names-table logic: fixed offsets 456, 472, 480 and dynamic base/record offsets. They and the entire original state_get32/get/put bodies are preserved byte for byte.

A complete static call-graph/argument inspection records the original entry check rejecting workspace extents below 1048576, workspace propagation through all relevant calls, and absence of rebinding of w. The 179 selected header reads have an exclusive upper extent of 256. The candidate adds one separate private helper and redirects exactly those fixed-source calls. The helper returns:

    word_load(w, at) & 4294967295

For any eight byte values, masking the little-endian u64 to its low 32 bits equals the original four byte reconstruction. Terms for bytes 4–7 are multiples of 2^32. This identity does not assume the high bytes are zero. It assumes valid borrowed views and stable bytes for the duration of the helper; it does not establish semantics for invalid foreign pointers or concurrent foreign mutation.

The original generic short-view reader remains unchanged. The new helper is only used in this proven source entry/workspace domain; it has not been qualified as an arbitrary public helper. The normal source/document API flags are explicit and default False. The retained borrowed-u32 author profile rejects opt-in use; its default path is unchanged.

Version 1 added the source flag. Version 2 only threads the same flag through the original document API, allowing the complete ordinary Builder and its original folding/compaction/verifier path to produce the candidate. The first version is retained. A pure preparation path typo after writing the v2 source/helper/API diff is recorded in AUTHOR_API_REVIEW.json; the pending full diff/report were then completed without rerunning an author or target.

This is source-domain analysis and an isolated candidate, not a whole compiler equivalence theorem. No formal proof kernel, native compiler, candidate HIA, or compiled target has run here. There is no budget-equivalence or performance claim. The prospective inventory is 128 source functions; actual compact Core block/instruction capacity remains to be checked under the original limits.
