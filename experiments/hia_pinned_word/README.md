# Pinned encoder with Agent word proofs and scalar releases

All three release reports identify the same [clean source](https://github.com/TrillionniumFoundation/Hepta/commit/3d7719fa9f3882b9150bcea88d1d6cfda9658239).
The encoder came from the second [backend build](../hia_seed_backend/README.md)
at `candidates/roles/machine-encoding/manifest.json`.

* [Four proofs](word_matrix.json) each checked one nonvacuous caller
  contract and four further obligations. An unaligned success and a
  one-byte-short trap agreed in the VM and on the machine, including
  caller bytes. Big-endian loads and stores each recorded four BSWAP
  calls. Little-endian cases recorded zero. Verification did not call
  the encoder. Five pinned Agent tests and nine scalar tests passed.
* [Two scalar releases](release_summary.json) each preserved the loaded
  binding and passed 15 solver queries. Each ran 23 local Worker calls
  and three child processes, retained nine query sets, replayed receipts,
  reopened a lease and rejected use after release. Both decisions were
  unchanged. These Worker tests exclude Runtime MCP.
* [The compiler control](denial.json) ran 25 Worker calls and six cold
  consumer processes. Five further calls rechecked the same retained
  build. Both profiles declined the multi-function compiler. The proof
  gives no execution authority. No production release was selected.

## Reproduce

Run on Linux x86-64 in the exact source checkout above. This trial used
CPython 3.12.16 and Z3 4.15.4. E names this evidence directory in a
separate checkout, M the pinned manifest path and OUT a fresh private
directory. Use absolute paths and an executable filesystem.

```sh
set -eu
umask 077
mkdir -p "$OUT/tmp"
export TMPDIR="$OUT/tmp" TMP="$OUT/tmp" TEMP="$OUT/tmp"
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
head=3d7719fa9f3882b9150bcea88d1d6cfda9658239
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
python -B tools/generate_hia_selfhost_contract.py --check
python -B - "$M" < "$E/pinned_gate.py"
python -B - "$M" < "$E/checked_release_gate.py"
python -B - "$M" < "$E/word_matrix.py" > "$OUT/matrix.json"
cmp "$OUT/matrix.json" "$E/word_matrix.json"
python -B tools/qualify_hia_scalar_calls_loaded.py --expected-head "$head" --output "$OUT/loaded" --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for example in repeated depth4
do
    python -B tools/qualify_hia_agent_scalar_call_execution.py --expected-head "$head" --case "$example" --transport worker --output "$OUT/agent-$example" --scalar-call-encoding-manifest "$M" --scalar-call-encoding-manifest-sha256 "$pin"
done
python -IB "$E/report_summary.py" "$OUT" > "$OUT/release_summary.json"
python -B tools/qualify_hia_agent_buffer_lifecycle.py --compiler-source examples/hia_bootstrap/selfhost.hepta --expected-source-sha256 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35 --output "$OUT/f0final"
python -B - "$OUT/f0final" < "$E/compiler_refusal_final.py" > "$OUT/denial.json"
cmp "$OUT/denial.json" "$E/denial.json"
```

Private reports contain timing and paths. Their digests distinguish
individual runs. The [observer](report_summary.py) checks the checkout,
source inventory, encoder, loaded binding, queries and Worker outcomes
before projecting each fresh report.
