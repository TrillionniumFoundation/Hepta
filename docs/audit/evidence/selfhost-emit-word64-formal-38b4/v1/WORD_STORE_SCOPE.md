# Actual eight-byte emitter substitution: conditional final-memory equivalence

## Result and exact subjects

The new proofs relate the actual `emit_bytes` / `f45` change at
`24fecafeee44f6ab6af1826b016d9765e94792fc` to its sole parent
`352d4edc034859c31fc18eb33c47b36e7d79ee65`. Under the existing complete-capacity
guard, the eight sequential byte writes and the new little-endian word store
produce the same final eight output bytes, four-byte cursor update, and return
value zero. They preserve the same surrounding output and workspace bytes.
The parameterized theorems cover every canonical unsigned 64-bit input word.

These are final-memory statements for exclusive mutable buffers without
concurrent or intermediate observation. They do not establish equal intermediate
write traces, hardware atomicity, interrupt visibility, concurrency behavior,
instruction counts, instruction budgets, or execution times. Output and workspace
are distinct logical memories; physical alias separation and valid exclusive
borrows remain caller obligations.

| Complete fixed input | Bytes | Git blob |
| --- | ---: | --- |
| Parent `tools/generate_hia_selfhost.py` | 96,283 | `a44802ed7a96e21f4efa031980aaf12bec6ffdee` |
| Candidate `tools/generate_hia_selfhost.py` | 96,354 | `a24fa26fdef602a293a85f5363aaddb4a43e4425` |
| Parent `examples/hia_bootstrap/selfhost.hepta` | 477,114 | `939ff2b759465793faab3d48725ef51a84fb9028` |
| Candidate `examples/hia_bootstrap/selfhost.hepta` | 477,501 | `bae085c6a1f26db6e32bb976cc314f2bc0339629` |
| Candidate runtime opcode interpreter | 52,550 | `54a54bc2268877202063c9a063c7ede7f116dba7` |
| Candidate opcode catalog | 23,584 | `d707bf40cd234920954d5adf9fa1ec8069e8c731` |

The historical private-offset work used packet source `00497314...` and actual
object-producer source `e3b71fa...`. Their identities are not substituted for
this optimization's parent and candidate.

## Actual source correspondence

`bind_candidate_sources.py` reads all four parent/candidate files and both
complete opcode files as inert data. It does not execute the generator, import
Hepta, run HIA, map a native image, or run an ELF. Every complete source body is
checked by Git and SHA-256 identity.

Removing exactly the candidate's two inserted lines restores the complete
parent generator. Replacing only the complete `f45` definition with a marker
restores equality of the entire HIA file: every other function and metadata
byte is unchanged. The old `f45` has 16 blocks and the new one 18. Fifteen mapped
blocks have identical typed statements after finite alpha-renaming, including
the exact branch argument order. The non-four-byte dispatch now reaches the
inserted `remaining == 8` test. Its true branch casts the same cursor to usize,
stores the same word using `buffer.store.u64.le`, and reaches the same cursor
update. Its false branch reaches the original byte loop.

The reader explicitly checks loop initialization, comparison, low-byte cast,
wrapped address/index arithmetic, checked shift count 8, iteration argument
order, and the finish block's call to `f38` at offset 56. It verifies every new
word-store statement and successor argument. `f25`, `f38` and `f39` are byte-
identical between parent and candidate. The complete one-block `f38` and `f39`
definitions are mechanically translated to Lean; kernel-checked lemmas identify
their models with the previously checked cursor store/load. The new loop's
direct u8 cast is proved equivalent to the previously masked-byte loop.

This finite source reader is inspectable data logic, not a kernel-verified HIA
parser or a compiler-refinement theorem. Full generated definitions, source
slices, typed instruction lists and source identity records are retained.

## Premises and observations

On the changed fast path, remaining is 8 and phase is 2. The existing outer
condition checks `cursor <= outputLength` before unsigned subtraction, then
requires `8 <= outputLength - cursor`. `capacity_guard_exact` proves that these
conditions are exactly `cursor + 8 <= outputLength`. Subtraction underflow is
not assumed away.

Actual usize lengths must be canonical and below `2^64`, so source length casts
are identities. Mathematical byte-operation lemmas use the weaker bound
`length <= 2^64`; source interpretation still needs the strict canonical bound.
Successful cursor reads require four initialized bytes at offsets 56 through
59. Those reads are unchanged. The selected post-read path requires
`60 <= workspaceLength` for cursor writes. Interpreting the entry also requires
the unchanged phase byte at 48 and cursor read to be available.

The fast-path cursor premise is explicitly `cursor + 8 < 2^32`. The helper
really writes four cursor bytes. The result therefore includes a later cursor
read equal to `cursor + 8`, rather than claiming progress after a 32-bit wrap.
For a partial fallback prefix the invariant is `cursor + remaining < 2^32`.
One successful byte advances the cursor by one without either 64-bit arithmetic
or 32-bit stored-cursor wrap and preserves `cursor + remaining`.

The word-store primitive uses its specified complete-width check and eight
little-endian byte values. The complete runtime source checks the whole range
before access; the opcode catalog selects little endianness. This model does
not prove preservation by the native word-store backend, borrowed-byte
implementation, hardware, operating system or linker. A HIA input word must
satisfy `word < 2^64`; the mathematical definitions' total extension to larger
naturals is not an enlarged HIA input domain.

`eight_result_readback` produces common final output/workspace, both return
values zero, little-endian readback of the input word, and cursor readback of
`cursor + 8`. `eight_output_workspace_frame` preserves every output byte outside
`[cursor, cursor + 8)` and every workspace byte outside `[56, 60)`.

## Short capacity and partial failures

The word store is selected only after the original complete-capacity guard.
A short word store would have different prefix-write behavior from eight
attempted byte stores. That replacement is neither made nor claimed correct.

The unchanged `f25` first attempts the next output byte, then updates the four
cursor bytes, then returns. The unchanged `f45` slow block shifts by eight,
subtracts one from remaining, and recurses. The alpha-equivalence record
preserves every statement and argument. If an initial eight-byte request is
short, its next count is below eight; subsequent counts cannot select the new
word-store branch.

The source-context theorem is polymorphic in every unchanged branch's result.
That result may retain the exact written prefix, workspace, trap or budget
outcome. `short_branch_preserves_exact_outcome` returns the same supplied
outcome. `below_eight_ignores_word_branch` proves independence from the word-store
branch below eight. These facts do not create rollback, erase a prefix on
failure, or assert that partial bytes are unobservable. The short-capacity and
no-wrap lemmas preserve the arithmetic conditions after a successful byte.

This is local contextual substitution plus source correspondence, not a formal
small-step semantics of the entire recursive HIA compiler. Existing instruction
budgets may distinguish operations with different costs; no step-count equality
or new budget qualification is granted.

## Mathematical checks and custody

Three new modules are checked: `HiaEmitterWordStoreSource`,
`HiaEmitterWordStore` (14 printed theorem dependency records) and
`HiaEmitterWordStorePrefix` (four records). The 18 successful records depend
only on `propext`, `Classical.choice` and `Quot.sound` where needed. None uses
`sorryAx`, `Lean.ofReduceBool` or `Lean.trustCompiler`.

Four new Lean calls produced three successful selected modules and one failed
attempt. `wordstore001` is retained in full. It exposed two unclosed definitional
monad reductions, an unavailable `split_ifs` tactic and an unused arithmetic
premise. The correction supplies the reductions, uses ordinary case splits,
and removes the unnecessary premise, strengthening that statement. Complete
diff, failed stdout, source, owner and input maps are preserved. The earlier
35 attempts/16 failures and later 11 attempts/five failures remain unchanged;
no previously selected proof was rerun.

Each call used fixed Lean 4.19.0. Its complete 809-file current identity was
checked before and after every call. The fixed owner allowed 60 seconds plus
three seconds of cleanup and observed the leader reaped and final kernel ECHILD
for all four attempts. Sources, checked imports, owner and runner were unchanged
during each call.

For these calls the actual copied work inputs were separately read and hashed
before invocation and afterward, with nine-field physical identities. This
improves custody without reclassifying the preceding 38-proof calls, whose
copies were read only afterward. Work copies under
`/tmp/hia-emitter-wordstore-proof-001/` are retained as complete checkpoint bytes.
Historical source and output physical observations stay associated with their
original paths. Transport metadata does not become an execution observation.

Root's review of the earlier 38-proof publication is attached as a compact
summary, complete result pins, reader sources and the first data-reader failure.
The 145-input physical graph remains in its original local record; it is not
duplicated into this checkpoint. Root bound the exact commit to a recomputed
complete Merkle tree, with no Lean, HIA or product rerun. Raw JSON bodies remain
text inside wrappers so nanosecond integers are not rounded by JavaScript.

## Remaining boundaries

No whole-compiler, native source-image, cold, installed-entry, cross-platform,
performance or absolute-security qualification is granted. Live caller validity,
a verified source parser, alias separation and concurrent atomicity remain open.
The source candidate, finite native comparison, ordinary source-authority
integration and full cold qualification retain distinct subjects and outcomes.
No installed-entry diagnostic was executed or reconstructed here.
