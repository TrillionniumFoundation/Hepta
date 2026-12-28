# Buffer proofs on the complete compiler image

Ten functions in the [original compiler](../../docs/evidence/hia-mcp-e61e613/compiler/README.md)
passed the [bounded buffer checks](../../docs/HIA_SELFHOST_SCALAR_FRAGMENTS.md)
on [78d8901](https://github.com/TrillionniumFoundation/Hepta/commit/78d890106a7561b9e05050144b2415d98880ac5e).
A new build from the dedicated machine encoder and a repeat from its immutable
bytes matched both SSH originals. The four runs checked 95 obligations each,
with 380 independent solver replays. The ordered queries match across runs.

| Function group | Checks per function | Maximum machine backedges |
| --- | ---: | --- |
| f15, f37, f39, f44, f91 | 9 | 0 |
| f35, f38 | 10 | 0 |
| f26, f36, f55 | 10 | 4, 8, 24 respectively |

The selection covers 175 distinct Core operations. Its 801 incoming static
calls include 26 from f0. Discharging the ten function contracts leaves
the actual caller arguments to check separately. The [eight scalar
entries](../hia_compiler_ssh_proof/README.md) cover a separate set of 151
operations. Neither result is a whole-compiler refinement. This experiment
does not execute the compiler or authorize an installation.

The [combined report](combined.json) links each input to the same original
Core, object and shared image. [Reconciliation](reconcile.py) compared 40
individual validations and checked the bytes of all 380 stored queries.
Only elapsed times and remaining solver budgets were removed after
checking their bounds. The deadline was 60 seconds per validation.
The source passed 14 compiler tests in a clean checkout.

## Separate fill check

[fill.py](fill.py) decodes the original 3,276 instructions of the hidden
f0 body. It compares two prefixes of blocks b6 and b8 covering 66 instructions
and three calls to memset. It checks fallthrough and abort, completed fills,
stack and range bounds, and the value of an arbitrary caller data byte. In
the local model the second fill can fail after the first changed memory.
It would be unsound to specify that all aborts preserve all bytes. The
example starts from a block-local hypothesis. It does not establish the
reachability of that failure from the public entry.

Each of the four inputs passed eleven additional checks with eleven
fresh replays. The model assumes the stated live-in and scratch slots,
a valid mutable loan, SysV stack conventions, conforming memset and
nonreturning abort.

## Reproduction

Run `python3 -ISB verify.py` here to check the retained evidence.
For a fresh solver run use Linux x86-64, GNU ld and Z3 4.15.4 in the
checkout above. D is the absolute path to this directory in a separate
checkout. M is the pinned machine-encoding manifest. SSH points to
the original private cross and local Worker trials. OUT must be unused.

```bash
set -euo pipefail
umask 077
mkdir "$OUT" "$OUT/tmp"
export TMPDIR="$OUT/tmp"
head=78d890106a7561b9e05050144b2415d98880ac5e
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
for k in cross local
do
    python -B - "$SSH/$k" "$OUT/$k" < "$D/../hia_compiler_ssh_proof/original.py" > "$OUT/$k.json"
done
tool=tools/qualify_hia_selfhost_scalar_fragments.py
python -B "$tool" --internal-buffers --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --internal-buffers --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -B "$D/fill.py" "$OUT" "$OUT/slices" > "$OUT/prefix.json"
python -ISB "$D/reconcile.py" "$OUT" > "$OUT/fields.json"
python -ISB - "$D" "$OUT" <<'PY'
import json, pathlib, sys
d, out = map(pathlib.Path, sys.argv[1:])
saved = json.loads((d / "combined.json").read_bytes())
for key in ("prefix", "fields"):
    if json.loads((out / (key + ".json")).read_bytes()) != saved[key]:
        raise ValueError(key)
PY
```

The dedicated build and its supplied-byte repeat also work without SSH
state. Both private originals are required for the four-way comparison.
