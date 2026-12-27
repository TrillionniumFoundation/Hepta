# Portable clock and terminal-deadline regression controls

This directory contains 148 unittest methods for the current repository sources:
55 atomic/ordinary-clock controls (the original 45 plus 10 repaired regressions),
51 service-composition controls, 14 public context-admission controls, and
28 runner-local terminal-deadline controls. Execution results and input hashes
are retained in separate audit receipts.

From the repository root, use Python 3.11 or newer for the dedicated suite:

    python3 -B -m unittest discover -s tests/hia_clock_controls -t tests -p 'test_*.py' -v

This command discovers only this suite while using the package import mode used
by repository-wide discovery. Dedicated direct-module discovery is also supported
by omitting -t tests. Both modes use explicit import branches without catching
ImportError from a fixture.

The uniquely named _hia_clock_* fixtures resolve the repository from their own
file locations and read hepta/ directly. They need no audit workspace, external
input manifest, previous candidate directory, or frozen product source hash.
The ten atomic regressions exercise only the current implementation, preserving
the original v2 fault injections and assertions. Vulnerable atomic v1 source is
not bundled or loaded.

The two standalone clock modules execute in isolated synthetic packages. Store
transaction guards, selected service and hosted-dispatch methods, the external
budget create/_drive/_execute/db methods, and run_native_batch are extracted
from the current source AST. The whole hepta package is not imported.

SQLite connections, WAL transactions, temporary plain-data files, and bounded
thread coordination are real. Slot/evaluation/proof/contract checks and native
journal/budget decisions remain fixed data substitutes. These controls do not
validate compiled HIA, VM, generated objects, ELF, live MCP, installed profiles,
devices, operating-system suspension, or real native children.

The runner's Popen, time, OS-signal, interpreter and import dependencies remain
fixed substitutes. Its 28 cases compare complete retained expected result data,
communicate/signal/import observations and counts. Fixed non-executable
plaintext/buffer files are created and removed. No real runner child is started.

One of the original atomic controls starts the same isolated Python/SQLite crash
child using -I -B, a five-second timeout and os._exit(73). It checks durable intent
without a committed effect. The child imports only the local data fixture and
two standalone clock modules; it does not run HIA or native code. No other
real child process is started by this suite.

External budget-create COMMIT failure before/after persistence retains a pending
official anchor and may leave zero/one external budget. A known public rejection
may be durable and replayed without creating again. Official reserve/admit-intent/
ready COMMIT uncertainty poisons the shared Store guard and cannot be replaced by
a terminal response, even when ready physically committed. These cases remain
separate in the tests.

A pre-deadline sample does not prove that physical SQLite COMMIT or all following
Python instructions completed before the deadline. Early unauthorized COMMIT
cannot be undone; the regression checks guard propagation. Rollback exemptions
and reference/native cached paths retain their scoped behavior.

Normal source-contract registration and generated metadata use the repository
maintenance tools. They are separate from this dedicated unittest command.
