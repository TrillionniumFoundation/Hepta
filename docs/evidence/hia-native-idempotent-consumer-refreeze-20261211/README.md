# Pending consumer refreeze after the public idempotent repair

The bound public source is 55ad5b64d68c124b1bcf4d5504389a585d46d964, tree
4bd793883a4d602f6ea783d56be17422f53b9030. The private worktree was first
aligned from a clean identical local tree to that verified public commit.
Explicit `--write --replace-pending` changed exactly the current consumer reader,
profile and predecessor archive. No historical qualification or contract changed.

The resulting local implementation commit is
198f20d4e7f0d22967ee97eec6085c54bf7c75fe, tree
f8b8f33a18a6ae2870972533aef34639024069d3, parent public 55ad5b64. The profile
binds that public parent, so a default author check after the implementation
commit still reproduces identical bytes. It passed in 3.594775907 seconds, left
all three files unchanged and returned the same stdout as the explicit refreeze.

Three ordinary consumer source/discovery tests passed, with zero failures,
errors or skips, in 122.4302744029992 seconds. The original strict guard runner
is included byte-for-byte: all test-time child dispatch is forbidden and no
blocked process event occurred. The three read-only Git identity commands made
by this original runner before installing its audit hook remain unchanged.
The outer invocation records the exact arguments and environment.

The observed physical input union is 5,980 files: the retained hosted inventory
of 4,834 plus 1,146 separately captured current inputs. It includes the new
Worker adapter and idempotency test. The native domain remains 1,878; the
historical relation contains 58 retired files, 73 surviving source changes and
154 source-base additions, with 54 existing native byte changes still awaiting
fresh same-source production admission.

The five idempotency test source files were checked against their previously
verified SHA256 identities before and after the consumer run; they did not
change. Their earlier five source/AST/neutral-file/stubbed-dispatch checks were
not rerun. The three broader construction/factory checks were not rerun.
No new native prepare, generated native program or historical diagnostic ran.

The profile remains HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT. Every qualification
flag stays false; native-only output does not authorize the retained Python
publisher. The first and second failed native outputs were not transferred into
this source-only verification. Another ordinary prepare requires the next
public frozen source and a new run with original owners and budgets.

Raw reports and stdout/stderr files are preserved. `verification-summary.json`
provides the concise scope and identities; `consumer-tests.json` retains the
complete returned physical observation. `MANIFEST.sha256.json` identifies all
other evidence files. These records describe the tested implementation tree,
not a claim that later evidence-only commits were independently native-qualified.
