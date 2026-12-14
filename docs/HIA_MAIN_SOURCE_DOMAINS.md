# Explicit main source domains

The current native CLI and the retained main ARM test module have different
contracts for one coupled argument error. An explicit native backend paired
with `aarch64-unknown-linux-gnu` now raises `SystemExit(2)` in the parser before
reading input. The retained main test expects the earlier driver return value
of `2`. The current native CLI equivalence test separately requires the early
exit, empty stdout, and the explicit backend requirement on stderr.

Changing the production CLI to satisfy the historical return-value assertion
would break the current native continuation contract. The source workflow
therefore executes both declared domains and preserves the original files.

## Required source groups

| Profile | Physical source | Required controls | Meaning |
| --- | --- | --- | --- |
| `retained-main-dafd-source29.v1` | Complete Git tree of `dafd797f12c3175241d5977166a243db51b2cea7` | Original ARM 15, writable borrowed source 7, finite CFG borrowed source 7 | The complete unchanged original source controls still pass with their original inputs. |
| `current-main-arm64-source15.v1` | Current physical checkout | Fourteen identical original method objects and one explicitly versioned ARM parser method | Current hosted object emission and target dispatch keep their current behavior. |
| Admission controls | Current physical checkout | Four controls covering complete inventories, whole-file refusals, method relations, and terminal receipt refusals | Partial or relabelled observations cannot gain a source pass. |

The original main commit binds tree
`37ab1fd742e3c487c79fc9bca0ef92bc1bb7fcf4`. The retained runner reconstructs the
entire tree from its Git path/mode/blob index and verifies the commit hash. It
materializes all **3,335 ordinary files**, without a reduced dependency subset.
Every complete Git blob and mode is checked against descriptor-based physical
reads. Exact file/directory membership and all captured identities are checked
again after the child finishes. Project imports must originate in that same
physical source tree. The current copies of all three original test modules
must remain identical to their complete pinned historical files.

The current counterpart inherits the other fourteen original methods by
object identity. Its one new method contains a single explicit branch: the
native/AArch64 mismatch must raise `SystemExit(2)`, write no stdout, and report
the required backend on stderr. Other mismatched routes retain the original
driver-return assertions. The entire new method has a checked AST forward
relation and inverse to the complete original method. Original test files,
their assertions, production CLI behavior, and the native equivalence test are
unchanged.

Both profiles run in fresh `-I -B` Python children. The existing process owner
retains its **180 second work / 3 second cleanup** bounds and must produce an
actual terminal receipt with confirmed descendant cleanup. Each observation
records the complete planned, started, and completed test IDs; success requires
exact equality and no failures, errors, skips, expected failures, or unexpected
successes. Source-group artifacts preserve the test output, actual import
pins, complete tree/index evidence, physical file pins, and process receipt.

## Commands

Fetch the full fixed historical commit before the retained comparison. The
runner refuses missing Git objects and does not perform implicit lazy fetches.

```sh
git fetch --no-tags --depth=1 origin dafd797f12c3175241d5977166a243db51b2cea7
python -B tools/run_hia_unittest_gate.py tests.test_hia_main_source_domains
python -B tools/qualify_hia_main_source_domains.py \
  --profile retained-main-dafd-source29.v1 --output /tmp/hia-main-retained-source
python -B tools/qualify_hia_main_source_domains.py \
  --profile current-main-arm64-source15.v1 --output /tmp/hia-main-current-arm-source
```

Each output directory must be new. `--git-source` may select another local
repository holding the same complete fixed commit; its commit, reconstructed
tree, every blob, and every physical file remain subject to the same checks.

## Actual recovery observation and limits

Using CPython 3.12.16, the recovery run executed all 29 original controls in the
complete **89,187,840 byte** historical source tree, with no skipped or failed
controls. The current fifteen-method counterpart also passed, as did the four
admission controls. The current validation base had tree
`690d9d50896ba0ac627ea2273706846182e8d546`, plus these explicitly added source
domain files. Reports describe their actual source domain; these results do
not claim execution of a later commit.

The writable borrowed native class still contains four original tests and the
finite CFG borrowed native class still contains five. **Those nine native
controls remain in the native workflow and require their actual matching cold
construction evidence.** They are listed as separate pending IDs by this
source runner and are never counted as executed here. In particular, the
current compiler's fixed-width load body requires its own compatible borrowed
profile and native qualification; a historical source pass does not establish
that compatibility.

These observations qualify source controls and hosted object production only.
They do not qualify ARM target execution, a whole cold build, an installed
native stack, default activation, or retirement of the previous stack. All
such qualification flags remain false.
