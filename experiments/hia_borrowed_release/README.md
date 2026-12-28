# Checked release of a borrowed-word function

The [clean e61e613 checkout](https://github.com/TrillionniumFoundation/Hepta/commit/e61e6136b1751c7b596dfb9021fe8b3c0c75f43e)
passed the original single-buffer and two-buffer release gates using the
same dedicated machine encoder. Both use [checked release](../../docs/HIA_CHECKED_RELEASE.md)
with distinct profile and backend identities. Their objective compares
the same frozen Core with itself. Evaluation returned `unchanged`.

| Explicit profile | Worker requests | Native children | Slowest child | Solver replays |
| --- | ---: | ---: | ---: | ---: |
| borrowed-word-loaded-execution-v1 | 27 | 3 | 1.109 s | 50 |
| borrowed-ranges-loaded-execution-v1 | 27 | 3 | 2.440 s | 50 |

Each trial rejected a missing proof, adopted generation 1 and restored
generation 0 at epoch 2 with a lease held. The durable lease reopened
and executed with a fresh proof. Calling after release failed. Baseline,
candidate and lease execution each used a different process under the
original 10 s and 512 MiB limits. The [independent replay](replay.py)
read the original outputs and query bytes from a private copy of each
Store. It checked the exact subject, loaded bytes, before/after bindings
and output buffers. It repeated five issuance queries and five queries at
each of three phases for each of the three children. Counts include
repeated queries. See [replay.json](replay.json).

[Three other Agent trials](dynamic.jsonl) used unaligned big-endian
loads, big-endian stores and big-endian to little-endian copies. All
preserved the surrounding sentinels and checked the full-width value.
The [fixture gate](checked_gate.py) passed nine checks per buffer profile
and eight for the existing scalar owner. Both original scalar Worker
cases also completed.

This covers Linux x86-64, one acyclic primitive, one or two borrowed
regions, one workload export and a packed u32 result. It grants no
authority to execute arbitrary functions. The three-region result is
[static only](../hia_pinned_ranges/README.md). These Worker trials ran
locally. The [SSH compiler lifecycle](../../docs/evidence/hia-mcp-e61e613/compiler/README.md)
is a separate experiment with a different proof boundary.

## Verification

Use `python3 -ISB verify.py` here for the retained summaries. Raw process
logs, databases and binaries stay private. To reproduce the solver and
execution checks, set E to this directory, OUT to an unused private path,
and M to the machine-encoding manifest built by
[the 54-role driver](../hia_native_candidates/README.md). Use absolute paths.
Run the following from the clean e61e613 checkout with its dependencies
and Z3 4.15.4. The replay binds the checkout, so keep the evidence
directory separate.

```bash
set -euo pipefail
umask 077
mkdir "$OUT" "$OUT/tmp"
export TMPDIR="$OUT/tmp" TMP="$OUT/tmp" TEMP="$OUT/tmp"
head=e61e6136b1751c7b596dfb9021fe8b3c0c75f43e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
python -B tools/generate_hia_selfhost_contract.py --check
python -B - "$M" < "$E/checked_gate.py"
for k in word ranges
do
    python -B tools/qualify_hia_agent_borrowed_execution.py \
        --expected-head "$head" --output "$OUT/$k" \
        --borrowed-word-execution-profile "borrowed-$k-loaded-execution-v1" \
        --borrowed-word-encoding-manifest "$M" --borrowed-word-encoding-manifest-sha256 "$pin"
done
python -B - "$OUT/word" "$OUT/ranges" < "$E/replay.py"
python -B - "$M" "$OUT/dynamic" < "$E/dynamic.py"
for k in repeated depth4
do
    python -B tools/qualify_hia_agent_scalar_call_execution.py \
        --case "$k" --transport worker --output "$OUT/old-$k" --expected-head "$head" \
        --scalar-call-encoding-manifest "$M" --scalar-call-encoding-manifest-sha256 "$pin"
done
```
