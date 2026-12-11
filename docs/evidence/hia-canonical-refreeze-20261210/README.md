# Canonical preparation repair: current source re-freeze and verification

This receipt covers local implementation 95437a0d49caae6f001177cb157f9c2ea67abda0 and the identical public implementation 25ab52feb991803079ba2bfbbb18a2dddab20275. Their tree is 59c36186d5f94cd306d95cb8dd1806421a0c62a0. Evidence was appended after testing and is not part of that tested tree.

## Current source identity

The explicit pending author operation binds the consumer profile to public source base 66217b4d163341a0f90a2d26f0735dd4a3325a39, tree d35426dc89cfb8402667a256603b0e8e3b6c659e. The default author check subsequently passed without rewriting the profile. The profile is 5,759 bytes, SHA-256 f5abc26efefe456b9b3cf40af50a21806340a5c134a1548a2306487e9baef1b5.

There are 73 surviving source relations, three consumer relations, 115 source-base additions, 54 changed existing native inputs and 58 retired inputs retained as complete historical bytes. Native authority contains 1,878 paths. The complete physical observation contains 5,941 distinct files: 4,834 hosted construction paths plus 1,107 additional current source paths. These domains are distinct. The earlier 5,908-file observation applies only to its earlier source tree.

All five qualification fields remain false. Status remains HOLD_FOR_SAME_SOURCE_NATIVE_CONTRACT. No historical native qualification is transferred, and this profile does not authorize Python installation through a native contract.

## Observed checks

| Group | Distinct tests | Result | unittest time | Whole observation time | Scope |
| --- | ---: | --- | ---: | ---: | --- |
| Complete consumer history and current source | 3 | PASS, zero errors or skips | 122.333 s | 122.597665574 s | Process creation refused during imports and tests; 28 protected file pins unchanged |
| Original ordinary source checks | 9 | PASS, zero errors or skips | 14.561 s | 14.842138873 s | Process creation refused during imports and tests; 28 protected file pins unchanged |
| Canonical preparation construction | 3 | PASS, zero errors or skips | 50.537 s | 51.036769494 s | Restricted host assembler and object extraction oracle; 17 protected source pins and tool pins unchanged |

There are 15 distinct successful tests in this final observation. Repeated attempts are not additional distinct tests. These are source and construction observations, not native production, a full cold build, installed worker qualification or whole native delivery qualification.

## Scope correction and retained failed observation

The prior canonical-repair evidence described all three construction checks as pure memory checks with no host process. That description was too broad. The original 33.133-second result and original evidence bytes are retained. No per-child trace is invented for that earlier execution. Appended scope-correction files retract the broad process-free claim.

The retained strict 12-test attempt ran 12 tests with zero assertion failures, two errors and zero skips. Two construction tests reached the process-creation guard because their existing helpers use fixed host assembly tooling. The other ten tests passed. This attempt is retained as a scope classification finding, not a passing run. The original nine source checks were then observed separately under the strict guard, and all three construction checks were observed separately with the narrow oracle below.

The corrected construction observation records exactly 32 host process calls: 20 fixed assembler oracle calls and 12 fixed object text extraction calls. Only the two exact assembly inputs in host-construction/summary.json were admitted. All other child dispatch, native image execution, ctypes entry and executable memory mapping were refused during the tests. Generated objects were read as data; no generated HIA workload was executed.

The assembler retained its original 20-second timeout and existing resource limits. The object extraction helper retained its original lack of an explicit timeout, recorded as null. Assembler stdout remained directed to DEVNULL as in the original helper. Discarded stdout is not assigned a fabricated hash; object outputs and stderr were hashed. The complete call trace and observer are included under host-construction/.

## Remaining production obligation

The original contract and canonical cold-catalog pin remain unchanged. The canonical catalog is 112,837 bytes with SHA-256 c127eab28922f36cb43ba2d4d53231d5c438362ca7b11bc9d3e10c1164cc9a5f. Preparation at public 055720fb344fd5f768b7782f56703752505d3eb7 remains a failure; its producer stdout is not reused as output for repaired source.

A fresh ordinary preparation must use the final public source freeze, a new disposable worktree and output directory, original bootstrap roots, producer and module budgets, and cleanup rules. A subsequent production receipt and same-source contract remain required before native qualification can change. No deadline, owner, source selection or qualification rule was relaxed.

SHA256SUMS covers every other file in this directory. The original nested host-construction manifest remains intact.
