# Two and three borrowed ranges through the pinned encoder

[Commit 699955c](https://github.com/TrillionniumFoundation/Hepta/commit/699955c2a13b02a10aa0e8e15a3593f5abede054)
adds an explicit layout for two or three external ranges. This preserves
the original single-range and scalar profiles. The ABI checks empty,
invalid, adjacent and overlapping ranges in argument order. Two read-only
arguments can address the same bytes. Nonempty overlaps involving a
writable range require an alias refusal before caller memory access.
A word must fit in one range with the required permission.

The [matrix](matrix.jsonl) covers all four two-range and eight three-range
read/write orders. Each of the twelve final images passed the five
obligations. Each saved query was read back, checked by digest and solved
in a new Z3 context. The matrix observes supplied bytes without running
the twelve candidates. The two separate pinned Agent tests include
VM/native behavior and adoption. Nine pinned scalar tests passed with
both borrowed layouts absent from the scalar release configuration.

The [loaded and Worker trials](release_summary.json) preserved the selected
scalar encoder. Two local release evaluations each completed 23 Worker
calls, three owned children and nine retained query sets. Both returned
unchanged. The [compiler control](denial.json) ran the original 25-call
lifecycle, six cold consumers and five supplemental calls. The compiler
is multi-function and the new proof still requires one acyclic function.
No execution authority or production promotion resulted from these proofs.

## Reproduce

Use the setup for the [single-range run](../hia_pinned_word/README.md).
E names this evidence directory, M the matching machine-encoding manifest
and OUT a new private directory. Run from the clean source revision above.
The clean checkout used Python 3.12.16 and Z3 4.15.4. Reference qualification
digests include local paths and timing. Compare each fresh run by its
observations and keep its own digests.

```sh
set -eu
umask 077
mkdir -p "$OUT/tmp"
export TMPDIR="$OUT/tmp" TMP="$OUT/tmp" TEMP="$OUT/tmp"
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
head=699955c2a13b02a10aa0e8e15a3593f5abede054
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
python -B tools/generate_hia_selfhost_contract.py --check
python -B - "$M" < "$E/pinned_gate.py"
python -B - "$M" < "$E/checked_release_gate.py"
python -B - "$M" "$OUT/word-matrix" < "$E/range_matrix.py" > "$OUT/matrix.jsonl"
cmp "$OUT/matrix.jsonl" "$E/matrix.jsonl"
python -B tools/qualify_hia_scalar_calls_loaded.py --expected-head "$head" --output "$OUT/loaded" --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for example in repeated depth4
do
    python -B tools/qualify_hia_agent_scalar_call_execution.py --expected-head "$head" --case "$example" --transport worker --output "$OUT/agent-$example" --scalar-call-encoding-manifest "$M" --scalar-call-encoding-manifest-sha256 "$pin"
done
python -IB "$E/report_summary.py" "$OUT" > "$OUT/release_summary.json"
python -B tools/qualify_hia_agent_buffer_lifecycle.py --compiler-source examples/hia_bootstrap/selfhost.hepta --expected-source-sha256 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35 --output "$OUT/f0final"
python -B - "$OUT/f0final" < "$E/compiler_refusal.py" > "$OUT/denial.json"
cmp "$OUT/denial.json" "$E/denial.json"
```
