# Independent LAN qualification of #2047

Actual fresh exact source checkout on a configured Linux x86-64 workstation (CPython 3.14.4). ROG's earlier Git transfer timed out before any source gate. The new authorized LAN checkout completed, then the original source checker detected the first harness's private 0600 file mode (exit 2). A **different** fresh standard Git checkout with 022 umask inside a private directory reproduced the exact same commit/tree and normal source mode 0644; no gate, product file, original checkout or prior refusal was changed.

Original `make check` completed exit 0 with clean tracked source before/after. 875 HIA source files, 3,406 Python source files including 393 package files; 5,449 source contract members. The original source gate passed, two original source tests passed in 4.276s, followed by all 52 original Core/Agent/edit tests in 129.115s. One nonfatal Python SyntaxWarning was observed. Terminal stdout and stderr were durably published by the runtime and read through their complete byte counts (11,484 / 9,752). Only an aggregate and test results are published here, not logs containing workstation-local paths.

The original HIA catalog remains exact f8db4c9d… ; independent live Runtime discovery was **not qualified**. It returned an observation-unavailable result and the corresponding existing job's terminal observation recorded a launch failure (missing configured interpreter, exit 127). No replacement job or release configuration change was attempted. This is not a successful MCP call.

No current cold-selfhost, full native delivery, physical cross-target, complete compiler correctness, performance superiority, production/default selection or main merge is claimed. The actual source check is separate from those gates.
