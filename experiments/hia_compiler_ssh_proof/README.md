# Eight scalar entries in two SSH compiler builds

Four independent static passes with [b7ffc7b](https://github.com/TrillionniumFoundation/Hepta/commit/b7ffc7be7a83a0d45746ddc1e66b8e8360f009ad)
verified the same eight wrappers in the full 719,784-byte compiler image.
The original 753,968-byte relocatable objects matched across the build and
the [two prior SSH trials](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
All four passes yielded the same ordered set of 48 query digests.
Each pass replayed every query in a new Z3 context. The 192 replays count
occurrences of 48 obligations.

| Input | Rebuilt by this pass | Scalar entries | Obligations | Replays |
| --- | --- | ---: | ---: | ---: |
| Dedicated machine encoder and linker | Yes | 8 | 48 | 48 |
| Same build supplied as immutable bytes | No | 8 | 48 | 48 |
| macOS controller to Linux Worker | No | 8 | 48 | 48 |
| Linux loopback controller and Worker | No | 8 | 48 | 48 |

[The proof scope](../../docs/HIA_SELFHOST_SCALAR_FRAGMENTS.md) includes
151 distinct Core operations in the original bodies, the nested call
from f98 to f96 and the checked shifts in f32 and f92. All 1,956 call
relocations were checked. This does not prove f0. The original SSH
reports retain their unsupported whole-compiler refinement result.
The proof processes neither loaded the compiler nor authorized release.

[The reports](reports.json) preserve distinct report and build receipt
identities for the two SSH runs. The validation record digests differed.
[Full record reconciliation](reconcile.py) checked the digests against
all 32 original records and 192 query files. The only differences came
from elapsed times and the solver time remaining before each check.
[The normalized digests](fields.json) match for each entry after validating
and removing those timing fields. The solver limit remained 15 seconds.

The integrated source passed 87 Core and loaded-image, 45 memory and
partition, 65 Agent and 26 pinned release tests. The clean commit
repeated all eight compiler-specific tests. Those eight are also part
of the 87 above.

## Recheck

Run `python3 -ISB verify.py` here for the public summaries. Run the
[SSH audit](../../docs/evidence/hia-mcp-e61e613/compiler/check.py) separately.
Full reconstruction requires the original private state and retained
reports on Linux x86-64. Use the checkout at b7ffc7b with its pinned
dependencies, GNU ld and Z3 4.15.4. D is this script directory in
a separate checkout, M is the manifest from the
[54-role build](../hia_native_candidates/README.md), OUT is an unused
private path and SSH contains the original cross and local directories.

```bash
set -euo pipefail
umask 077
mkdir "$OUT" "$OUT/tmp"
export TMPDIR="$OUT/tmp"
head=b7ffc7be7a83a0d45746ddc1e66b8e8360f009ad
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
for k in cross local
do
    python -B - "$SSH/$k" "$OUT/$k" < "$D/original.py" > "$OUT/$k.json"
done
python -B tools/qualify_hia_selfhost_scalar_fragments.py --expected-head "$head" \
    --output "$OUT/first" --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    for suffix in o so
    do
        cmp "$OUT/first/compiler.$suffix" "$OUT/$k/compiler.$suffix"
    done
    python -B tools/qualify_hia_selfhost_scalar_fragments.py --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -ISB "$D/reconcile.py" "$OUT" | cmp - "$D/fields.json"
```

Without private state, run just the first build and the supplied-byte
replay on that build as described in the proof scope document.
