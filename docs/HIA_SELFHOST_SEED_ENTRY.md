# Binding parser progress to the first seed invocation

The [table induction](HIA_SELFHOST_TABLES.md) requires a 1 MiB
zero-initialized workspace. The first B0-to-B1 invocation of
`tools/qualify_hia_selfhost.py` satisfies that precondition. The proof
applies to the original shared-library seed entering f0. The flat
successors have different bytes and a different entry convention.
The driver sends a nonzero fill for B3.

## Caller evidence

The verifier checks the driver and child source digests and the syntax
of the generation loop, allocation and argument order. The dedicated
encoder trial separately calls the ordinary `build_seed` function,
compares its Core, object and linked-image digests and requires byte
equality of B0.so and compiler.so. The supplied trials use the original
linked bytes directly and perform no additional encoding.

The original `compile_stage` and `invoke` function bodies run with private
globals and a capture callback in place of the subprocess runner. The
callback stops at the B1 request. The verifier checks the serialized
request and its input files. It reproduces the reviewed child allocations
using ctypes and checks sizes, byte contents, disjointness and absence
of pointer overflow. This check uses neither the child process nor the
native loader. It does not execute a compiler entry.

The B1 source contains 468,872 bytes. Output and workspace each have
1,048,576 bytes. The output starts with byte 0xa5 throughout. The
workspace starts with byte zero throughout. The allocation check is
conditional on the reviewed Python semantics and unmodified private
transport. The caller still needs the live-buffer, loader, stack and
solver assumptions from the earlier verification.

## What the entry proof implies

The original public wrapper admits the B1 descriptors under the loan
assumptions. Normal execution reaches the first f30 interface with
header bytes 72, 248 and 432 equal to 0, 4 and 1 respectively. The f0
prefix preserves every byte of every protected table slot. A separate
satisfiable query shows a 0x5a arity word survives that same prefix.
Initialization of the tables therefore comes from the caller.

The zero-workspace ranks cover the B1 loops. Several outcomes remain
distinct.

| Outcome | Meaning |
| --- | --- |
| Wrapper rejection | ABI status 1 through 4 rejects an invalid descriptor before entering Core. |
| Core rejection | Eight local return blocks encode either 0xfffffffe or 0xffffffff with zero ABI status. The driver rejects both values as image lengths. |
| Count return | Block b65 returns the low 32 bits of the word at workspace offset 56. The driver also checks bounds, input identity and custody. |
| Matched abort | An abort is terminal and supplies no normal result. |

The block inventory describes possible local exits. It does not assert
that every exit is reachable from B1. Loop termination alone cannot
establish a successful return, a correct image, a wall-clock deadline,
whole-compiler refinement or release authority.

## Reproduction

Use fresh private outputs outside the checkout with the same pinned
manifest and supplied original pairs as in the table qualification.

```sh
tool=tools/qualify_hia_selfhost_seed_entry.py
head=$(git rev-parse HEAD)
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_seed_entry \
    tests.test_hia_selfhost_tables tests.test_hia_selfhost_progress \
    tests.test_hia_selfhost_parser tests.test_hia_selfhost_passes \
    tests.test_hia_selfhost_scanner tests.test_hia_selfhost_f0_calls \
    tests.test_hia_safe_core_compiler
```

Each run adds 17 solver replays to 6,278 prerequisite replays. The
`seed-entry.json` report binds `tables.json`, the reviewed sources, the
original Core, object and image, the request profile and all new queries.
Keep the private `entry-request` directory out of published evidence.
