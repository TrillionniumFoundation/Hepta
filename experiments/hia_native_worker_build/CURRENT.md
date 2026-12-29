# Fresh Worker and private HIASET01 qualification

The current builder has eleven roles. The archived ten-role comparison in
[original.json](original.json) stays intact. The separate
[owned_lease.json](owned_lease.json) pins the transition image and manifest
from the ordinary cold compiler. Their bytes also matched the selected CLI
and the instrumented API. Tag `0x8c` is the transition request. The adjacent
`0x8d` value exercises rejection.

The operator binds twelve native helper images including the separate request
helper. These are implementation components. The twelve public HIA methods
are counted independently from the issued tool catalog.

## Historical evidence

Keep the ten-role reports, `products.sha256` and `original.json` with their
original source generation. To check a retained historical log directory, run
the unmodified `experiments/hia_native_worker_build/test_report.py` from a
separate checkout of `d458514b6da89bdd1bdbee4576d32af46f5fbaae` on that
directory. The [original measurements](README.md) identify the product
tree `6f21467e0d01d10db329e00a95acd2602fa11d73` for a historical rebuild.
The archived checker expects 347 test IDs and 175 replays. The current
checker requires the lease inputs and their own original and selected
test IDs. Neither checker converts evidence between the two generations.

## Rebuild the Worker

Use a clean Linux x86-64 checkout and a fresh private executable filesystem
with enough space for the test outputs. The reviewed input is a selfhost
compiler executable with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
Keep Python isolated from any active Worker. The ordinary and selected tests
need jsonschema, setuptools, wheel and z3-solver 4.15.4.0, plus a compatible
Clang 20 or newer for independent LLVM checks. Use an interpreter whose
SQLite build passes the original effect deadlines.

Set `SEED`, `CHECK_PYTHON`, `EFFECTS_PYTHON`, `HEPTA_CLANG` and `TMPDIR` to
absolute paths. Both interpreter variables may point to the same environment.
Run these commands at the checkout root.

```bash
set -eu
export SEED CHECK_PYTHON EFFECTS_PYTHON HEPTA_CLANG TMPDIR
E="$PWD/experiments/hia_native_worker_build"
"$CHECK_PYTHON" -IB "$E/test_worker_collection.py" -v
bash "$E/run.sh"
```

Set `WORK` to the output directory printed by the build. The final checker
requires 25 product files, 119 sealed child calls, 451 negative controls,
191 command cases, 366 distinct test IDs and 182 selected replays.
It rejects missing IDs, incomplete groups and skips. The installed wheel
test must observe the real entry point and reject source drift. Keep
the generated manifests inside the original work directory. The operator
identity includes local paths.

## Rebuild the two collection programs

The current checkout needs the historical HIASET01 packer and installer
for this experiment. Use a separate clean Hepta checkout at
`33c3a026adbe7e2c163dce1897e73e898da5aade` as `HISTORY`. Supply an unused
absolute path `COLLECTION` on an executable private filesystem. Keep it
outside the source trees. The historical observer passed the argument
`compile`. The reviewed compiler reads standard input with no argument.
The following command changes that call in an in-memory copy, checks the
two observer digests and keeps the original 17 tests and deadlines.

```bash
set -eu
test "$(git -C "$HISTORY" rev-parse HEAD)" = 33c3a026adbe7e2c163dce1897e73e898da5aade
test -z "$(git -C "$HISTORY" status --porcelain)"
"$CHECK_PYTHON" -IB - "$HISTORY" "$SEED" "$COLLECTION" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
root, seed, dest = (Path(p).resolve() for p in sys.argv[1:])
assert sha256(seed.read_bytes()).hexdigest() == '763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60'
driver = root / 'tools/qualify_hia_release_collection.py'
raw = driver.read_bytes()
assert sha256(raw).hexdigest() == 'e56733dbb43ff78a047f0e1ec5c44429f8fae71e3723c88e3656d0a5a6833e02'
body = raw.replace(b'[str(compiler),"compile"]', b'[str(compiler)]')
assert sha256(body).hexdigest() == '69d47b72ce44c1879c3503e98a7d825dc113e118faea4fa14c4406fd3344d047'
sys.path.insert(0, str(root))
sys.argv = [str(driver), '--compiler', str(seed), '--output', str(dest)]
exec(compile(body, str(driver), 'exec'), {'__file__': str(driver), '__name__': '__main__'})
PY
```

The original observer compares complete native products with independently
assembled host adapters. The 384-member private installation test was
sensitive to durable-storage latency on one host. A private executable memory
filesystem passed the same deadline. That result does not measure persistence
across machine failure.

## Install and exercise the relocatable collection

Set `DEST` to a new private directory name outside all inputs. The digest
variables below are local observations for a test. A production operator
would supply independently trusted identities. The driver refuses changed
tools before launching either native program.

```bash
set -eu
BUNDLE=$(sha256sum "$WORK/operator/report/worker-bundle.json" | cut -d' ' -f1)
WHEEL=$(sha256sum "$WORK"/operator/wheel-case/wheels/*.whl | cut -d' ' -f1)
"$CHECK_PYTHON" -IB "$E/worker_collection.py" --root "$PWD" --work "$WORK" \
    --tools "$COLLECTION/transport" --output "$DEST" \
    --bundle-sha256 "$BUNDLE" --wheel-sha256 "$WHEEL"
```

The 29 members comprise the wheel, the catalog, twelve individual manifests,
twelve flat images and three aggregate indexes. Only those three indexes
change to relative locators. The native collection programs pack, install,
verify, attest the source inventory, reject a changed inventory and repack
identical bytes. Python then reads the authenticated wheel and starts a
separate Worker for each request through `-B -E -s -m hepta.hia_agent_worker`.
The observer compares source and installed identities, correlates every reply,
checks 42 calls across all twelve tools, rejects stale adoption and verifies
the restored baseline. The output directory contains `worker.hiapack` and
`summary.json`. Use the summary for review and keep the private state local.

This is a hosted Python and SQLite Worker with selected native helpers.
The observer creates no installed-release subject, grants no release lease
and contacts no remote Worker. The source checkout, wheel and collection
must be qualified separately from a production Runtime selection.
