# Offline review of a Pair8 package

This optional experiment packages exact Core and ELF bytes plus six regenerated proof queries. A consumer can verify the package in a separate process without the original private Worker store. It grants no authority to execute, deploy or adopt a program. It does not change any MCP tool, default compiler profile, installation or release selection.

## Review the minimum fixture

Use isolated Python on Linux x86-64 with the reviewed Z3 4.15.4 wheel. Set `H` to the Hepta reference source tree at `93bea8ccc50e7114404e6299920811e754cd39bd`. The script checks the Python package source inventory and the reviewed model and matrix digests. The separate receipt is the public `experiments/hia_remote_lifecycle/pair8/receipt.json` in the evidence checkout. Set `R` to that file and `P` to the bundle. Run from the directory containing these scripts.

```sh
receipt_sha=794756ca8d3899f30735e2c674b72cc172b6f9fdb2ddc15ed8ca508cdc2188e9
package_sha=e8112284964bd2424d9ed768f7ad254a5160e0012ca7428b78be0ba3b46c323c
python -IB package_pair8.py --hepta "$H" --receipt "$R" \
  --expected-receipt-sha256 "$receipt_sha" verify \
  --package "$P" --expected-sha256 "$package_sha"
```

The bundle for this fixture is 28,045 bytes. Obtain the package digest through an independently trusted review record. A bare hash beside untrusted input cannot authenticate a publisher. The receipt match confirms equality to the reviewed public subjects and queries. It cannot establish which machine produced an identical copy.

To generate the same package from the private qualifier output, choose a new destination and run the following.

```sh
python -IB package_pair8.py --hepta "$H" --receipt "$R" \
  --expected-receipt-sha256 "$receipt_sha" pack \
  --local "$OUT/local" --output "$P"
```

Only `base.hepta`, `candidate.hepta`, `pair.o` and `pair.so` are read from the local handoff. The package contains both programs, the relocatable object, the shared image, machine and Core queries, solver and checker identities, assumptions and unresolved obligations. These four reviewed inputs are deliberately portable. The private transcript, job identifiers, user and host paths, key material and wall times stay outside the package.

## What verification establishes

The reader checks a separately supplied full-file digest and rejects duplicate JSON members, noncanonical encodings, extra fields, incomplete proof sets and changed subjects. It imports a fresh copy of the pinned checker sources in a private directory. It verifies the matrix identities and the corresponding eight-byte literal from the pinned Lean model. It calls `recheck_pair8` on the exact four byte strings, solves Core equivalence and five machine obligations, and requires byte-for-byte equality with the entire regenerated package. Solver inputs come exclusively from the checker. No supplied proof text is executed. Neither package command invokes the producer, linker or image.

The admissible inputs are the twelve named matrix fixtures and the one additional reversed-comparison baseline for the minimum handoff. For other reviewed matrix cases omit both receipt flags. They have no associated private SSH claim. The scope is the stated SysV AMD64 caller, ELF mapping assumptions and trusted Python models and SMT solver. The checker reads the pinned Lean literals without invoking the Lean kernel.

## Regression

```sh
python -IB test_package_pair8.py --hepta "$H" --receipt "$R" \
  --expected-receipt-sha256 "$receipt_sha" --matrix
```

This test uses GNU ld 2.44 to generate fresh fixtures. It exercises all 144 pairs. Forty valid packages must regenerate exactly, and each of the other 104 must return the specific Core counterexample rejection. Other failures cannot satisfy that check. It also checks 24 malformed or unauthorized inputs and two altered receipts. For the quick controls without a linker, supply `--local "$OUT/local"` and omit `--matrix`. Neither procedure runs the generated images.

## Archived reproduction

[minimum.bundle.json](minimum.bundle.json) reproduces the byte subjects of
the [private handoff summary](../hia_remote_lifecycle/pair8/receipt.json).
[Rechecking it](verified.json) recomputed all six obligations from the
fixed trusted sources. In the [cross-product test](results.json), all 40
equivalent combinations packaged and passed rechecking. All 104
inequivalent combinations produced Core counterexamples. The same run
rejected 24 modified inputs and two mismatched handoff records.
