# Independent complete-checkout guarded-put controls

The exact source `acec5a247b5e0cf67fe1a7cdc62b0ee357eacdbc` passed all three original WordIO methods after every one of its 8,587 physical Git files and modes was checked. The same complete source checks passed after execution.

The unchanged methods exercised 640 functional native entries and 36 actual SIGILL cases. The test runner finished in 23.583 seconds, including 0.033801 seconds to retain native artifacts before invoking the original teardown. The outer observation finished in 23.840935 seconds under its separate 120-second work and 3-second cleanup limits. Cleanup took 0.002870 seconds, observed ECHILD, and left no direct children.

This closes the missing independently retained source/VM result for the complete checkout. It does not repeat the 64-call component comparison or grant cold or installed-release qualification.

`RESULT.json` contains the minimal result. `reproduce.py` runs the same original three methods in an independently supplied checkout at that exact commit, checks every source file and mode before and after, and keeps its output outside the checkout. The simplified helper is prepared from the executed observer and has not been separately executed; the native artifact-retention hook used in the recorded run is intentionally absent.

Only these text files are published. The complete local original evidence, machine identity, private environment, source inventory and compiled artifacts are outside this publication.
