# Static validation of the original compiler passes

Run `tools/qualify_hia_selfhost_passes.py` on the pinned original object and
image. Each run repeats the [scanner](HIA_SELFHOST_SCANNER.md), caller and
buffer checks. The tool takes an exact clean checkout and original inputs.
There is no accepted receipt path. No compiler entry is loaded or executed.

## Coverage

The caller has 50 internal and three libc call sites. The earlier proof
covered 26 helper and 11 scanner sites. This stage checks twelve more.

| Caller block | Internal target |
| --- | --- |
| b9 | f22 |
| b12 | f111 |
| b18 | f120 |
| b19 | f40 |
| b22 | f107 |
| b25 | f13 |
| b37 | f12 |
| b42 | f121 |
| b45 | f81 |
| b47 | f123 |
| b48 | f41 |
| b51 | f109 |

The proof checks 39 bodies with 322 blocks, 1,866 Core operations, 23,239
machine instructions and 568 call sites. This count includes a second
proof of f27 for arbitrary tokens with both f116 and f118 covered. Count
f27 once when combining body inventories. Each caller site is identified
by its block, linked address and target. The remaining call is b31 to f1
at address 17197. Its six descriptor words are checked at the call boundary.

## Simulation, recursion and loops

For each block the solver checks the Core and decoded machine behavior on
the same input, including all trap guards and preceding writes, addressing,
call arguments, result slots, branches and transfers. A matching abort
ends the execution. After a matched return the step check allows any common
result and memory. Separate frame checks prove byte preservation and
progress facts using earlier summaries. A callee's additional precondition
is checked before adding its postcondition. Each block invariant must have
a witness. This does not imply whole-program reachability.

For each cyclic component, remove the reviewed strictly progressing edges
and repeat on all remaining cyclic components. An unsigned cursor increases
without wrapping on a removed edge and stays equal on other internal edges.
The inner rank may restart on outer progress. The f42 alignment loop instead
decreases the low three bits of the negated output count at workspace
offset 56. Its f25 update requires enabled output. Both actual calling
contexts establish this condition. The checker exhibits a stalled step
outside the condition with disabled output and a misaligned count.

The 22 cyclic components are separate from the recursion check. The only
recursive site is f45 calling itself. The chunk count starts at most eight
and strictly decreases by one. The deepest charged call path, including a
16 KiB leaf allowance and the wrapper, uses 40,992 bytes. This scope assumes
a 48 KiB disjoint stack. It excludes the unverified f1 subtree. Earlier
SysV, loader, libc, data lifetime, initialized memory, exclusive mutable
loan and trusted checker assumptions continue to apply.

## Conditional progress in f0

The outer measure uses the remaining passes and a one-use retry at pass
zero. Edge b62 to b7 increases the pass number. Edge b61 to b7 clears
the retry byte at workspace offset 432. The nested b31 to b28 transfer
reduces the number of remaining functions when token 303 is active and
the error status is clear. It can also leave that active state.

The claim is conditional on f1 returning or aborting with matching behavior
within the available stack, increasing byte 64 on a continuing parse and
never restoring byte 432 to one from another value on pass zero. Two
satisfiable queries demonstrate that omitting either progress condition
allows a stall or a retry reset in the abstract caller. They say nothing
about the reachability of these states in the actual f1 body. No full f0
termination, compiler semantics, execution or release claim follows.

## Reproduce

Use fresh private directories outside the checkout. The dedicated encoder
manifest and its pin must match the earlier qualification. For the SSH
builds use a separate supplied-input run for each original directory.

```sh
tool=tools/qualify_hia_selfhost_passes.py
head=$(git rev-parse HEAD)
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
python -B "$tool" --expected-head "$head" --output "$OUT/checked-first" \
    --supplied-directory "$OUT/first"
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_passes \
    tests.test_hia_selfhost_scanner tests.test_hia_selfhost_f0_calls \
    tests.test_hia_safe_core_compiler
```

Each run replays 95 helper, 115 caller, 457 scanner and 1,685 pass queries
in fresh solver contexts. A changed input, unsupported instruction, missing
obligation, counterexample, unknown result or timeout fails qualification.
The output `passes.json` binds the original `scanner.json` and retains the
single open site and its outstanding obligations.
