# Hepta main-only changes and the frozen common candidate

This is a source comparison of the three commits on `main` that are not ancestors
of the frozen Hepta candidate. It changes no product source, candidate selection,
installation, budget, or execution evidence. It does not merge either main.

## Exact revisions

| Role | Commit |
| --- | --- |
| Hepta merge base | `f33d8da316de8fdf27b504371f1a5310997ff548` |
| Observed Hepta main | `7ee785c601009ffe1ae4b215fe20cf4e3232391a` |
| Frozen Hepta candidate | `c3796719e1a57028d33ae3de28a67a39c14466d1` |
| Frozen Runtime candidate, unchanged | `0a7727ea05da105dc13269b87c437d8f38c682f3` |

The exact GitHub compare response reports three main-only commits and seven
modified files. The reader received all seven complete files at all three
revisions: 21 snapshots. Each complete UTF-8 source was checked against its Git
blob SHA. REVIEW.json records every blob, byte count, SHA256, revision, and path.
Original immutable Git sources remain the inputs; copies of the product are not
substituted for an installed qualification.

## Actual read result

The read-only source reader passed in **114409583 ns**. The original review is
**12197 bytes**, SHA256
`26bbaa26771a9ca46a6bdbc99dec9003ce467b919cddf611dd1e0cebbad317a3`.

- Both candidate checker alternatives require `native_selection_sha256`, with
  the original lowercase 64-hex schema and `additionalProperties: false`.
- The Python reference checker's selection digest expression has the same AST.
  Both cached-proof substitution/deletion rejection test methods are identical.
  The existing scope assertion differs only in where the same `digest` import
  occurs. These test definitions were compared, not executed by this reader.
- All **84** main schema-check records are retained unchanged among the
  candidate's **98** records. Both source catalog/generator hashes match their
  respective reports. The five new main refusal fixture definitions have
  identical ASTs. This comparison does not turn recorded schema checks into a
  newly executed runtime check.
- Main's journal delta consists only of its four catalog digest words. The
  candidate guard binds the full SHA256 of its own current catalog, encoded as
  four little-endian u64 words. All **11** functions in the guard's call closure
  were compared: nine whole bodies match after exact digest replacement and
  consistent callee renumbering. The other two helpers were previously expanded
  from eight-iteration byte loops into straight-line code. A bounded symbolic
  reader checks all eight ordered accesses, all checked shifts, and the returned
  expression for each pair. Both complete symbolic traces are identical in the
  Linux x86-64 u64/usize domain. No product interpreter, compiler, machine code,
  target process, or loaded-memory mapping was executed or inspected.
- The candidate source identity is exactly its **1910-path native authority**
  minus the support document itself: **1909 files**, zero Python paths. The
  candidate catalog and journal bind their actual current bytes. The Python
  reference checker remains in the repository and retains the main fix; it is
  outside this entire native authority domain. The old main's Python hash must
  not be pasted into a native-only manifest as if it were native evidence.

The source review found no missing change from these three main commits. It
does **not** establish that either current main has been integrated, that the
frozen common campaign has completed, or that MCP, adoption, rollback, recovery,
or loaded-byte gates passed. Those outcomes still require their own original
exact-candidate evidence. All such claims remain false in REVIEW.json.

## Reproducing the source read

Use a checkout/object database that already contains the three exact commits.
The helper uses only `git cat-file blob`, with complete original byte checks; it
does not fetch, stage, commit, run product modules, or contact a remote service.

```sh
python capture-snapshots.py --repository /path/to/Hepta --review REVIEW.json \
  --snapshots /tmp/main-candidate-snapshots.json \
  --authority /tmp/main-candidate-authority.json
python read-compatibility.py --snapshots /tmp/main-candidate-snapshots.json \
  --compare MAIN-ONLY-COMPARE.json --authority /tmp/main-candidate-authority.json \
  --output /tmp/main-candidate-reproduced-review.json
```

The capture helper is provided for reconstruction and was not needed for the
recorded run; that run consumed the complete GitHub-fetched immutable snapshots.
Elapsed time will differ on reproduction. The initial reader invocation had a
local AST-field typo (`node.values()` instead of `node.values`) and stopped with
TypeError before producing a result. That source-reader typo was corrected; no
business or native job was started or repeated.
