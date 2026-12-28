# Agent Store transaction tools via HIA

The nine-file product change starts at tree `3163da66c83c58472cbe059803ddff9ec26769df` and produces `37b77d27a4bc1247bd22141abe0d74b5c6df5b71`. This experiment records independent comparisons, command observations and refusal tests.

## Explicit scope

Use the usual compiler and cold report with `tools/build_hia_agent_batch_commit.py`. Adding `--source-builder-manifest` and `--source-builder-manifest-sha256` selects the matching v3 producer for `batch`, `sealed` or `initialize`. Both absent keeps the existing route. The selected compiler and packers run under the sealed HIA observer. HIA emits the original ordered frame, including all lengths, and packs the executable. The host checks complete adapter placement, source snapshots, output bounds, all receipts and executable identity. The mode remains 0500.

The direct Store qualifier accepts the more specific `--transaction-source-builder-manifest` and `--transaction-source-builder-manifest-sha256` pair. Only initialization and batch construction use that selection. The full direct gate still requires the engine, all four published modules and the cost-sequence producer. Both runs explicitly used `--compiler-profile historical-v95-source` for the engine with the current cold compiler. The original 46 source pins, 17 helper bodies and three direct runtime test bodies remain in force. The qualification has no authority to switch the default Store, replace SQLite or promote a release.

## Evidence and reproduction

The initial test exposed a rollback gap when an error arose after creating the publication link. The fix registers the candidate before linking and withdraws only a verified matching inode. Every variant now has both a post-link error test and a competing-writer test. The initial transaction trial and its failure are retained in `prior.json`. The historic Store AST check rejected Python 3.12.16 on a helper whose bytes were identical. Python 3.14.4 reproduced the original AST identity. The experiment keeps that check unchanged.

Run `bash experiments/hia_native_agent_transaction_build/run.sh` in the checkout on Linux x86-64 with `python3` resolving to the matching 3.14 interpreter. Set `CHECK_PYTHON` to the offline test interpreter, `TMPDIR` to an executable private directory with support for anonymous temporary files, and `SEED` to the existing native compiler with SHA256 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`. All Store activity occurs in private temporary trees. The script prints its work root. Raw child inputs and outputs remain private.

## Results

The cold replay passed all 11 checks in 68.490 seconds under its unchanged 180-second ceiling. The evidence covers 166 distinct test IDs, 55 observed sealed processes, byte equality for 14 builder outputs and 12 Controller outputs, 190 rejected changes across 1,608 process starts, and 833 framing or output-capacity cases.

Each Store route executed the three original tests. Both sets of eight executable digests agree. All 33 retained calls per route matched in expected exit status and input and output lengths. The report verifies each transcript against its own raw packet digests. The isolated sealed writer appended 656 bytes and returned a 256-byte receipt. A stale request returned 73 and left the state unchanged. Each route also rejected three malformed anchor cases. The production Store was untouched.

The cost-sequence and engine compilation steps in this trial still use their historic host orchestration. Host checks, process control and publication remain in place. This is evidence for the three transaction tools only.
