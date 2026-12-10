# Current CLI custody and retained package inputs

The `03be269353d305d9022dd623a5df33bd89fd7d43` integration could not
import the complete CLI discovery source suite. Its assembly history reader
still pinned the original 18,499-byte caller helper, whereas the current
18,497-byte helper selected the Apple package successor. The full helper
diff was one package-reader import; its physical file and callback checks
were unchanged. The rejection was reproduced before editing.

The CLI custody package successor records complete forward and inverse
relations for four files: the manifest, source inventory, caller helper and
assembly history reader. The caller now explicitly selects this successor;
the assembly reader pins that complete current caller file. All other
existing executable statements remain identical. Historical Apple and
earlier package readers receive their exact predecessor bytes only for
comparisons, while the physical capture retains the actual current files.

The original Apple profile, author, tests and reader are unchanged. The native
authority has the same 1,912 inputs and the cold catalog the same 1,911 inputs.
The native source contract and release-stage table are byte-identical. The
repair grants no native-execution or whole-delivery qualification.

The new seven-control suite checks actual native-bridge admission, physical
capture retention, complete predecessor replay, source tampering, immutable
native inputs and qualification-flag forgery. The complete original discovery
suite passed all 73 methods with no skips, failures or errors on the stable
generated sources. An independent reviewer also verified the full source
delta and the forged-callback refusal. A preliminary run overlapped source
generation and was rejected for changing physical inputs; it is not counted
as a qualifying run.

CI executes the existing assembly-history controls and the new custody
controls. Complete cold construction and installed CLI acceptance remain
separate required gates; these source results do not establish them.

The source-only profile can be reproduced from the committed predecessor:

```sh
python -B tools/generate_hia_cli_custody_package_successor.py
python -B tools/run_hia_unittest_gate.py tests.test_hia_cli_assembly_source_history tests.test_hia_cli_custody_package_successor
python -B tools/run_hia_unittest_gate.py tests.test_hia_cli_discovery_source_successor
```

## Complete retained input integration

The next current CI run exposed twelve additional source endpoints in the
pre-u64 fixture that had not been composed with the current integration. Each
now has an exact whole-file inverse and forward replay to the already fixed
`9dcc8256ef89d18cc959b77bfd8eb8107c1a3f64` input. The original 544-file input
inventory, seven historical method bodies, physical capture implementation and
refusal assertions remain unchanged. The current negative-test fixture now
copies the complete captured support closure, including the assembly-history
reader it actually invokes, and verifies the source capture after copying.

All twelve current and historical reader tests pass with no skips, including
unknown current bytes, late file/mode/inode changes and historical-view cleanup.
These are source-regression results; no native product scope is inferred.
