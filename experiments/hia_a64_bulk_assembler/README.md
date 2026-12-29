# Local loans and memory operations in a separate ARM64 candidate

[bulk.hepta](bulk.hepta) extends the [checked copy experiment](../hia_a64_copy/README.md)
without changing any published ABI or default tool. It adds `borrow.read`,
`loan.end`, big-endian 64-bit loads and stores, `buffer.fill`, `buffer.swap`
and overlapping `buffer.move_within`. It keeps the original three-buffer
filter entry and 1 MiB limit. The executable is a static 393,216-byte AArch64
ELF. All three native self-builds reproduce it on Linux under QEMU.

## Replay

Start with the copy experiment's `stage3` or the older ARM64 assembler's
`stage3`. Use a trusted qemu-aarch64, Linux x86-64, Python 3.12 and
z3-solver for the proof. Select a new output directory outside the checkout.

```sh
A=experiments/hia_a64_bulk_assembler
OUT=$(mktemp -d)/build
Q=$(command -v qemu-aarch64)
python3.12 -IB "$A/test_bulk_assembler.py" -v
python3.12 -IB "$A/qualify_bulk.py" "$PRIOR_STAGE3" "$Q" "$OUT"
python3.12 -IB "$A/checked_bulk.py" "$OUT/stage3" --qemu "$Q" < "$A/trial.hepta" > "$OUT/trial.checked"
cmp "$OUT/trial" "$OUT/trial.checked"
python3.12 -IB "$A/prove_move.py" "$OUT/trial.checked" > "$OUT/proof.json"
python3.12 -IB "$A/bulk_inventory.py" . "$OUT/stage3" "$Q" > "$OUT/recheck.json"
python3.12 -IB "$A/checked_inputs.py" . "$OUT/stage3" "$Q" > "$OUT/checked.json"
```

Add `--linux-assembler "$HIA_AS_NATIVE" --android-assembler "$HIA_AS_ANDROID"`
to the qualify command for the two cross-target controls in the
[recorded run](observation.json). The x86-64 and emulated ARM64 tools
both generated the same 383,099-byte x86-64-to-ARM64 executable. That
executable reproduced the ARM64 compiler and trial ELF. No physical device
ran this candidate.

## What the checks establish

The native reader admits a local read loan of a mutable view, zero or three
u64-to-usize casts, one disjoint checked copy from the borrowed view and its
immediate end. It rejects a nested loan, a write during the loan, an unmatched
end and a loan crossing a terminator. The backend copies the descriptor into
the borrowed slot and zeroes it at the end. This restricted sequence covers
the observed record workloads. Borrowing and control flow in general still
require host Core verification. For a new source use
[checked_bulk.py](checked_bulk.py). It also enforces the explicit
`selfhost_exec` module, a pinned assembler and full ELF comparison before
writing a result.

The [trial](trial.hepta) accepts six big-endian u64 values and a 256-byte
body. It fills a 1 MiB buffer, copies the body, moves a range using the
direction required for overlap, swaps bytes, stores a big-endian word and
borrows the result for a single copy. Sixteen malformed or unsupported
programs are rejected. The 548 executions include all 512 destination,
source and length triples in 0 through 7, large overlap cases, extremal
offsets and short input. Every byte of 523 successful 1 MiB outputs matched
the reference. The other 25 executions exited 86 with no output.

The [machine-code proof](prove_move.py) covers 49 instruction words at
0x2398 through 0x2458 in the trial ELF. It assumes the indicated stack
slots and writable arena, no concurrent writes and non-returning Linux
exit_group. The proof checks all unsigned 64-bit triples against 65-bit
bounds sums, both traversal directions, the untouched frame and termination.
The 20 proof domains are inhabited and the negated claims are unsatisfiable.
A symbolic branch mutation reverses the decision on [0, 1, 2] moved from
offset 0 to offset 1 with length 2. It produces [0, 0, 0] where [0, 0, 1]
is required. The [proof record](proof.json) excludes the rest of the
executable, frame construction, compiler, kernel and hardware.

## Source coverage

The [pinned assembly inventory](recheck.json) preserves every previously
checked product and adds 14 direct and three renamed inputs. The 56 JSON
files remain separate. All 63 original refusals returned 2 with no output.

| Assembly inputs | Direct exact ELF | Host renaming then exact ELF | Unsupported |
|---|---:|---:|---:|
| All 456 | 393 | 33 | 30 |
| Explicit selfhost_exec subset of 85 | 74 | 11 | 0 |

The [checked replay](checked.json) runs the explicit subset through the
checked API. The 11 sources needing an identifier rewrite first fail direct
admission. Use `--numbered-view` explicitly for such a source. The host
verifies the inverse renaming against the original canonical Core. Other
modules in the full inventory are encoder tests only. Neither inventory
driver executes any corpus product.
