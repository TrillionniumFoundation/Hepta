# Thirteen direct f0 calls remain open

The [scanner proof](../../docs/HIA_SELFHOST_SCANNER.md) at
[a085fda](https://github.com/TrillionniumFoundation/Hepta/commit/a085fda7151d4a72774f8d9bdf13d1e5ea47fcc5)
checked 11 of the 24 open sites in the [previous caller proof](../hia_compiler_caller/README.md).
It covers six functions, 920 Core operations, 112 blocks and 8,138
machine instructions. Four scanner loops have a checked decreasing
measure. The deepest modeled call chain requires 27,168 of the assumed
32,768 stack bytes including the leaf reservation.

| Direct calls from f0 | Result |
| --- | --- |
| 26 previously checked helpers | Same targets and contracts as the earlier caller proof |
| f30 at b8 and two calls to f110 | Normal return under the stated input conditions |
| f30 at b16 | Matching return or abort. A block-local out-of-range cursor is possible in the abstraction |
| Seven f27 calls | Matching behavior for tokens 0, 10, 300, 301, 359, 396 and 402 |
| 13 remaining calls | Callee behavior is still assumed |
| Three memset calls | Checked interface with the original libc assumption |

These figures cover 50 internal calls and three external fills. The
four ranked loops are inside the scanner. Termination of the three f0
backedges and whole-compiler refinement remain open. The original SSH
execution records keep their earlier status. This static checker does
not load the compiler or grant release authority.

## Four passes

The dedicated encoder, a repeat from immutable bytes and the two
[original SSH builds](../../docs/evidence/hia-mcp-e61e613/compiler/README.md)
produced identical query digests and call intervals. Each pass replayed
95 helper, 115 caller and 457 scanner queries in fresh contexts, giving
2,668 replays of 667 obligations. The [checker](verify.py) reconstructs
the twelve original JSON reports from the [shared payloads](summary.json)
and their per-run bindings. It requires the earlier caller queries to
match, checks the block, address and target of every additional site and
recomputes the remaining set. With the original files available it also
compares all 2,668 stored solver inputs.

## Reproduce

Run `python3 -ISB verify.py` for the stored reports. A fresh run uses
Linux x86-64, Z3 4.15.4 and the same encoder and private originals as
the [buffer checks](../hia_compiler_buffer_proof/README.md). Prepare the
two original object/image directories as described there. Use the
checkout below, keeping D pointed at this experiment in a separate
checkout. M is the original machine-encoding manifest.

```bash
set -euo pipefail
head=a085fda7151d4a72774f8d9bdf13d1e5ea47fcc5
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
tool=tools/qualify_hia_selfhost_scanner.py
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -ISB "$D/verify.py" "$OUT"
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```

All 27 selected tests passed. The separate language and MCP author
projections were stale at this revision. The [projection refresh](https://github.com/TrillionniumFoundation/Hepta/commit/c2e3ac8b1ed335c5fb2eaf2eb4afa3226bac8685)
regenerated the three affected identities. Its source checks and
52 general tests passed. The solver results above identify the exact
earlier source tree.
