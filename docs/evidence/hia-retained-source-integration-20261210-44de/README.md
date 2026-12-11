# Retained source integration: archive and observer successors

The complete retained-controls workflow commands passed locally against the
combined source at commit `912aa7f0db82443de560a2040457b34e74be3792`, tree
`bd4140353c48e5f7c4bc2f53b513e04791b2de2f`. The full suite executed **79 tests**,
with no failures, errors, or skips. The separate observer command also completed
all **six historical methods**, with no failures, errors, skips, expected failures,
or unexpected successes. These six methods are a separate confirmation of
controls also invoked within the suite; they are not six additional distinct
coverage claims.

## Integrated history

The isolated branch `audit/hia-retained-source-integration-20261210-44de` starts
from current native repair commit
`589b7f63c4d0942660a85b42ebb1c3e651b4519b` (PR #1241). It preserves both complete
source-successor histories:

| Merge commit | Additional parent | Purpose |
| --- | --- | --- |
| `be16d021dc4c18885fc06be067c09f0b1176b854` | `d612ac1ea6fdc0a814cc025e59cee37b048b6e99` | PR #1243 archive owner source successor |
| `912aa7f0db82443de560a2040457b34e74be3792` | `0f0d44e426962e047a22047fbaab748e747cb404` | PR #1244 observer and CLI source successors |

Both merges completed without textual conflicts. The base and both successor
heads are ancestors of the tested commit. No additional source edits were made
in this integration step. PR #1242's separate final-workflow successor history
has not been merged into this branch by this step.

## Validation and retained limits

The commands are the two existing steps in
`.github/workflows/hia-retained-native-default-controls.yml`, using the same five
test modules and the independent retained-controls qualifier. The receipt records
their full arguments and the clean source status before and after execution.

| Suite group | Passing methods |
| --- | ---: |
| Native default distribution | 11 |
| Native default retained observer controls | 13 |
| Cold codec loop scope | 3 |
| Archive owner source successor | 4 |
| Original retained archive controls | 48 |
| **Total** | **79** |

The full suite reported 35.707 seconds of test execution; the outer process took
37.480 seconds. The separate observer command took 0.565 seconds. The original
historical child budget remains 60 seconds and the outer workflow budget remains
900 seconds. No original controls, source pins, child source, or budgets were
changed for this validation.

The successful local interpreter was system CPython **3.13.5**, with real Linux
`F_ADD_SEALS`, `F_GET_SEALS`, and `memfd_create` support. The workflow's pinned
dependencies `jsonschema==4.26.0` and `setuptools==78.1.1` were installed in an
isolated environment. The workflow itself selects CPython **3.12.14** on
Ubuntu 24.04, so this is local source validation, not a claim that the remote CI
job has passed at this commit. Exact platform and transitive dependency versions
are retained in `system-python-attempt/checks.json`.

The first attempt used the available Clang-built CPython **3.12.16**. It executed
the same 79 methods but produced 12 errors: 11 missing `F_ADD_SEALS` attributes
and one missing `F_GET_SEALS` attribute. Its original failed receipt, complete
log, and capability probe remain under `primary-python-attempt/`. The successful
attempt used a separate directory and environment; no constants or tests were
patched to obtain the result.

The separate observer report preserves the original 23-source physical capture
plus 18 additional support-source entries, with a 40-file physical union. It
reports all original 11 current control methods, six historical methods, and two
sealed-owner functions preserved. Its native-execution and current-product
qualification flags remain **false**.

## Evidence and remaining integration work

`INDEX.json` lists the byte length, SHA-256, and original location of each raw
artifact copied here. Receipts intentionally retain their original absolute
paths. The source tree was clean throughout both test attempts. This evidence
directory is appended after validation and therefore is not part of the tested
tree recorded above.

This closes the locally observed archive/observer integration mismatch for these
retained-source controls. It does not qualify a built native product, establish
whole-core self-hosting, or grant current-caller, installed-product, release, or
cross-platform authority. Package custody classification, optional-target source
support, final-workflow integration, a new reviewed source freeze, and fresh
native preparation remain separate gates. They must retain their existing
controls and receive their own exact-source evidence.
