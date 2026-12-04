# F26 original Source33 failure and exact sdist declaration repair

The original Core workflow run `47348539922`, Source job `145094544439`,
step 33 completed with one failure in all 977 original reference tests.
Step 34 uploaded artifact `15855885104`. The full original ZIP is preserved
in six reversible base64 carriers; all 14 member files were independently
decompressed, CRC checked and hashed twice. The full raw member size is
13,351,552 bytes and the original ZIP is 2,944,781 bytes.

The only failing test is
`AgentInstalledResourceSourceTests.test_sdist_manifest_explicitly_preserves_every_agent_resource`.
The original resource contract includes `tools/hia_core_static_policy.py`, but
`MANIFEST.in` omits its explicit include. The source file itself exists in the
frozen F26 tree. The 346 Agent resources and 1,898 support files require 2,244
unique declarations; the original manifest has 2,243. No test was skipped.
The separately executed 24 physical-current proof-contract controls all passed.

The reference command exited 1 after 2,744.181981065 seconds without timeout;
the physical-current command exited 0 after 37.762147312 seconds. Both retained
their original three-second cleanup and reported their owned child reaped and
owned process group absent. The overall Source job was still running at this
API capture; the failed step does not imply that its later original steps have
finished or passed.

The sibling `f26-sdist-static-policy-fix-v1/after/MANIFEST.in` adds exactly one
40-byte include after the existing Core edit template generator. Forward and
inverse patches are retained. Four full input sources were checked against the
original physical-source inventory. The original test method and all its
assertions are unchanged. The static declaration reader is an actual source
review; it does not claim a rerun of the original test on the candidate.
The subsequent combined cold candidate must execute that original method on
its complete source tree and rerun the complete original qualification.

The full physical before/after inventories are byte-identical and their 8,602
Git entries independently reconstruct tree
`a1e9a0546f6a5a4c5932a4d1535f991f50087266`, the official tree of F26
`3e09c2e943706e049a8bfdc65a85aaa705ce9e6b`. This independent receipt reader does
not claim to have reread all 563,875,787 physical source bytes itself; it checks
their complete original inventory and the exact source files used for the fix.

To restore the exact original evidence in a clean copy of this folder, run
`python -B reconstruct.py`, then `python -B read_complete.py`. These commands
only process archive data and JSON. They do not execute an archived product,
change a gate, widen a timeout or turn the original failure into a pass.
