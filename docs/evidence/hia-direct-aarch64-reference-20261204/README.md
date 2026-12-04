# Actual development evidence, 2026-12-04

REPORT.json is the complete original report from the fresh v5 control run;
unittest.log is its original complete output. SOURCE-ACQUIRE.json records the
new exact Git fetch/checkout. SOURCE-ADMISSION-summary.json retains the actual
complete-base admission summary, not a reconstructed inventory. The full
source-before/source-after inventory SHA-256 is recorded in REPORT.json; the
two original local inventories matched exactly.

The report is PASS only for its 21 explicit development methods. It records
native_linux_execution=false, physical_device_execution=false and
whole_backend_refinement_proved=false. The result is 1,964 positive emulator
calls and 317 expected traps. Four real post-import source mutations were
refused in fresh copied packages.

independent-source-review.json binds the three earlier source-only blobs and
records two findings at that revision. The candidate fixes the stale CALL26
docstring and binds object checkers plus the input route. The review itself is
retained unchanged; it is not relabelled as an independent review of later code.

An earlier execution host reset lost the previous development report and
temporary checkout. Earlier observed counts are not used as this run's source
identity. This run recovered the source, bound the new files and ran again; its
new elapsed time and full output are preserved.
