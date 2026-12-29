# Progress from a zero-initialized compiler workspace

[The progress verifier](HIA_SELFHOST_PROGRESS.md) proves the remaining
three parser ranks and both caller progress facts under two table
conditions. The table verifier derives both conditions from a specific
entry profile. The caller must provide a 1 MiB workspace initialized to
zero. The parser assumptions, including a disjoint 64 KiB caller stack,
still apply.

The result covers f0 loops and the f1 calls reached from that f0 entry.
It includes matched traps as terminal outcomes. It does not claim
termination of standalone f1 calls, correctness of emitted code or
progress for arbitrary initial contents. Some qualification paths use
nonzero workspace fills and remain outside this profile. The verifier
does not load the compiler, run a compiler entry or grant execution
authority.

## Induction

The invariant requires the current function byte at 72 to be below 128.
It also constrains the following 64-bit little-endian words. Offsets
are relative to the start of the workspace.

| Table | Offset | Index ranges | Maximum |
| --- | --- | --- | ---: |
| Result arity | `4096 + 320*r + 184` | `0 <= r < 128` | 3 |
| Parameter identifier | `45056 + 320*r + 32 + 16*i` | `0 <= r < 1536`, `0 <= i < 16` | 4,294,967,295 |

A symbolic slot represents any one of the 24,704 words. The zero array
establishes the base case. A separate satisfiable query demonstrates
that an arbitrary initialized array need not satisfy the invariant.

The proof checks the f0 writes between calls, all 115 nonleaf bodies
below it and the additional helper frame facts. The earlier verifier
checks both the byte effects of the word helpers and the disjoint
output loan. Each workspace write must either miss a selected slot or
replace the entire aligned word with another bounded value. The verifier
checks the range calculation and the full aligned update separately.
Current-function stores at f1.b4 stay below 128. The three parser fills
are above the two tables.

The row number is carried as a separate proof variable from address
construction through every transfer that retains the row. This includes
the block index checked at f3.b3, copied at f3.b6 and passed to f59.
The parameter writer at f2.b15 uses an identifier parsed by f27 with
token 256. The arity writer at f93.b18 uses a counter capped at three.
The same invariant covers later passes that skip these stores.

The first f37 at f59.b23 reads a parameter identifier. The first f37 at
f94.b4 reads a result arity. The signature reader at f103.b0 also needs
the arity bound to keep later writes in the correct row. Each lookup
query establishes the loan, address and index bounds before applying
any bound on the returned value. This gives an induction on finite
prefixes of the original steps. It uses the parser progress facts only
after the corresponding lookup condition holds.

## Reproduction

Use the pinned manifest and supplied original pairs described in the
progress verification. Keep private outputs outside a clean checkout.

```sh
tool=tools/qualify_hia_selfhost_tables.py
head=$(git rev-parse HEAD)
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_tables \
    tests.test_hia_selfhost_progress tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```

Each run adds 492 solver replays to 5,786 prerequisite replays.
`tables.json` records the entry profile and binds `progress.json`, Core,
the original object and image and every new query. Only the scoped
zero-workspace termination flags can be true.
