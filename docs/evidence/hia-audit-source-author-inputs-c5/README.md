# C5 current source authoring input repair

This change preserves the current journal catalog repair and the current 14-file
release DAG. It makes the existing historical source controls understand the
complete current inputs and declares the dependency their loader actually imports.

## Observed C4 failure

The unmodified C4 workflow shell bodies were executed in an isolated Linux x86_64
checkout at bdcf0030dfd29593ec417e5fb4c33071b8756330 with Python 3.12.14.
Source capture, the ptrace probe and preseed completed. The direct-edge unittest
gate failed: its recorded run contains 173 tests and two errors in 178.871 s.
A class setup failure and a missing imported dependency mean that 173 is not the
complete expected test count.

The first error rejected the repaired journal's complete bytes against a prior
historical comparison endpoint. The second error was an undeclared jsonschema
dependency. The native contract producer did not start, and no F3 or D3 was made.
The original stdout, owned process receipt and step receipt are retained here.
The process owner reported no timeout, complete cleanup and an exit status of 1.

## Exact source relations

The current physical journal remains 420034 bytes with SHA256
96c00613f3c4af8801ff0aa33a722dcba97c6392585524346d9047778a2ef6c2.
A single explicit inverse checks that whole endpoint, replaces exactly the four
reviewed catalog word constant lines, checks the complete 75eff67b2f9cdbd8535df70b1233fdb01a869520e0b9246c68b6c6aa11f26e65
comparison endpoint and replays all four lines to obtain the original current
bytes exactly. Mixed, truncated, extended and stale complete inputs are refused.

The qualifier, retained Store and Delivery Source9 readers use this relation only
for their local comparison dictionaries. Their actual physical captures remain
current. The old qualifier, retained Store and 153-file Source9 fixtures are not
changed. Source9 also composes the already pinned deadline and complete
13-source additive caller relations. Its historical fixture setup projects only
a copy of captured bytes; all five existing test methods remain unchanged.

Historical test views can run historical code as their explicitly declared
controls. They are not evidence of current native product execution. The actual
native preparation must still use a clean exact new source head containing the
repaired physical journal and must produce the full 1910-path native authority.

## Workflow prerequisite

The workflow adds one setup step installing jsonschema==4.26.0. The workflow
history reader checks the new whole file, removes exactly that step, checks the
unchanged complete 30202-byte predecessor, and replays the step exactly.
All 17 prior shell bodies and metadata compare byte for byte; there are now
18 shell steps. Original hard deadlines and qualification gates are unchanged.

The prerequisite was actually executed with the isolated Python 3.12.14
environment. The exact script and return code are recorded separately.
The existing front-word profile imports C2SourceHistoryTests, so its eight new
controls are loaded by the original direct-edge workflow command. All 16
previous methods in that class retain their original bytes.

## Additional real observations

The initial focused run is preserved as a failure, rather than overwritten.
It exposed strict Source9 raw mode checks against an isolated checkout created
with private file permissions. Its documentation bytes and Git blob matched the
fixed fixture. The separate full 153-input byte comparison found six physical
successors: journal, proof caller, deadline caller and three additive callers.
All six are now covered by explicit complete existing or added relations.

Only private checkout preparation may restore tracked ordinary files to their
Git-declared 0644 or 0755 modes. It must preserve every source byte and must not
alter the C4 failure directory or host-wide settings. The raw mode gate remains
strict. Subsequent clean checkouts use a child-process umask matching the
standard CI checkout, inside a private parent directory.

## Qualification boundary

Attached focused checks and source relations alone do not qualify a native
compiler, frozen source, bootstrap distribution, installed bundle, cold run or
agent caller. A new clean source authoring run must still execute the unchanged
original gates and native producer, followed by source freeze and distribution
construction. Old manifests are not restamped, old fixed authorities are not
weakened and no historical distribution is relabelled as current.

## Candidate status at commit

The independent static review passes. The initial focused run is retained as
33 executed tests with three errors. The subsequent 38-test task has an unknown
transport outcome. An attempted new-key guarded retry was an operation error:
its launch was reported, and a formal cancellation returned `already_exited`
without confirmed termination. Its actual outcome has not been read for this
candidate commit. Neither observation is relabelled as a pass of the original
unknown task. The production verification is a new complete source-authoring
run after the clearly failed C4 author, using the new exact clean source head.
