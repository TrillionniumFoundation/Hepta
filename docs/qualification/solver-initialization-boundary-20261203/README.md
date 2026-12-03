# Retain failed solver initialization as an unknown proof

A real public MCP `hia_verify` request on the existing x230 installation terminated while importing the pinned Z3 Python binding. Its expected wheel library directory was empty; the binding loaded the host's older `libz3.so` and raised `AttributeError: undefined symbol: Z3_solver_register_on_clause`. The original request key and failed worker output remain retained. This is not evidence that the public installation is the current common candidate.

The same missing exception boundary was reproduced against exact Core source `e42c1cc54acab2df922ab8f365618516227c4dd3`. `validate_safe_core_artifact` caught only `ImportError`. Other dependency-initialization exceptions escaped or became an unrelated input rejection.

## Change

Normalize exceptions only around `importlib.import_module("z3")` into `SafeCoreRejected` with the original exception type, message, and cause. The existing Agent verification path then returns an unknown, non-authorizing proof result. Solver/source/DSO identity checks, query obligations, native solver selection, and budgets are unchanged.

The new tool-boundary control exercises ImportError, OSError, the actual missing-symbol AttributeError, and RuntimeError. Every failed dependency result has no solver, validation, or query artifacts; it cannot authorize evaluation. A distinct request succeeds after the dependency recovers in the same service. Existing native no-decision hooks select the general provider under test without replacing the checker.

## Executed evidence

- Host: ai395; Python 3.14.4; isolated pinned z3-solver 4.15.4.0 environment.
- Base: `e42c1cc54acab2df922ab8f365618516227c4dd3`.
- Original diagnostic run: one added test, two failures and two errors, including the missing-symbol exception. Raw full stderr is retained.
- Fixed run: 50 discovered tests, **35 executed and passed, 15 native-specific tests skipped** because their decoder/CNF selectors were absent. Exit 0; 25.169 seconds including the outer runner.
- Original fixed suite includes real emitted ELF validation, wrong-machine counterexamples, proof rejection/consumption, adoption, and a consumer lease.
- A separate run with the original physical e42 decoder/CNF manifests was submitted as `1a23bc48c84-e37d-4a24`; its launch acknowledgement is unknown. No success or native no-skip claim is made from that request, and no new-key replay was issued.
- The first local test construction had a line-continuation syntax error. It was an invalid setup, not a reproduction or pass. Its original remote files remain retained; the subsequent baseline and fixed logs here are the corrected tests.

Complete source file SHA-256 values and original test logs are included. The patch does not repair or silently reclassify the old public x230 installation. Its separate library restoration attempt also retains an unknown launch outcome. Final common-package qualification must use one coherent F/D/Runtime/checker inventory.
