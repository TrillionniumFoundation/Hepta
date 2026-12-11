# Complete original package controls and current admission

The original development control was written for 22 development inputs and
the complete 1912/1911 native/cold source domain. Its full class and all twelve
method bodies remain unchanged. The current package has 28 development inputs
and a separate 1878/1877 native/cold source domain. Updating the original
`EXPECTED` tuple or its counts would erase the original comparison.

`tools/qualify_hia_native_package_test_domains.py` retains the original five
test selectors, all 77 method IDs, their order and the complete-test gate.
Seventy-six controls execute against the current source tree as before. The
one complete-manifest control executes against its explicitly named, complete
public historical checkout:

| Binding | Value |
| --- | --- |
| Historical commit | `c648a02f8adef36b10885fed5fa58a74378183c2` |
| Complete tree | `5d6230170dae059bab6ca28c4fd08a8451de4a42` |
| Tracked regular files | 9717 |
| Historical test source | 18967 bytes; SHA-256 `c07bf76544059b08f3af0b4451caec60e7bf2b8fd9f6253496c9c842ebd71d63` |
| Complete unchanged class | 14910 bytes; SHA-256 `32571db75e8a37bc1f17add1eff132d1191c26a344a3e7aebd530430b305b5cc` |
| Actual historical contract | 374601 bytes; SHA-256 `a05c6df99378c44a1d28cd2601f2a4bc0eb4e824cbbcd34ee125a7473ec6e849` |

The supervisor verifies every tracked historical file against its actual Git
blob and mode, retains complete physical bytes and parent identities, then
rereads them at the terminal. An isolated Python child imports the original
test and producers from that historical checkout. It calls the real
`current_sources()` and the original method without replacing functions,
editing a contract, or supplying a synthetic source map. The test output
explicitly labels this one method's historical input domain.

The default supervisor also requires a separate **current contract gate**.
That gate invokes `current_sources()` against the actual current checkout and
checks all 28 declarations and the full 1878/1877 inventories through the
existing current comparison observer. A stale or missing current native
contract fails this gate, even if every historical control passed. Source
and test-domain success gives no native, cold, installed or whole-delivery
qualification. The normal package workflow uses this combined mode.

## Running the controls

Prepare a separate, clean checkout of the exact public historical commit.
Use `umask 022` so that its physical modes match Git. The workflow places this
checkout under the runner's temporary directory, outside the current package.
The supervisor performs no implicit fetch, checkout mutation, or contract
generation.

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_native_package_test_domains
python -B tools/qualify_hia_native_package_test_domains.py \
  --historical-root /absolute/path/to/the/clean/c648/checkout
```

For an explicitly source-only diagnostic before a new native contract exists,
`--mode original-controls` runs the unchanged 77-control plan with its named
historical method. `--mode current-contract` independently runs the strict
current admission gate. `--mode historical-control` checks only the complete
historical checkout and its one original method. None of these modes emits a
native qualification claim; only the default combined mode is the normal
package workflow entry point.
