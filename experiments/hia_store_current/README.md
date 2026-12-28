# Current Agent and Worker with an HIA journal in a private fixture

At `c3c44092470b22cca50bf97e709bd76947d97232`, the current Agent uses a
SQLite connection and does not expose a native Store selector. A private
[test fixture](fixture.py) substitutes the Store constructor in that process.
It inherits current artifact, profile, reference and budget operations.
It imports the pinned transport under a separate package name from
`27549d17f7603646caacb91298291e1c3ff8c7e7` and uses the
[ten-file HIA release](../hia_direct_artifacts/README.md). The engine
and four modules persist records. The bridge maps the fixed Agent
statements to native operations. The Python audit hook raises on a SQLite
connection in the selected test process. Python still imports sqlite3.

## What was measured

* [Three unchanged Agent tests](suite.log) ran all discovered tools,
  the complete u8 workload, path capture and invocation of a leased
  generation after rollback. There were 1,900 native statement operations
  and 4,891 sends. The suite used the HIA transport codec. An Intel
  host and an AMD host both rebuilt the 466,538-byte codec and its
  manifest and passed [98 invalid inputs](codec.log) apiece. The
  [HIA manifest command](codec.hepta) validates three 32-byte inputs.
  Its result matched the original historical build API.
* The [current v4 bundle](products.json) uses the current cold compiler,
  v3 source builder, Worker request, report and JSON wire images plus
  the current 135,310-byte publisher. That publisher differs from the
  historical one. The v4 Worker controls its selector environment.
  It keeps the reference transport framing in the Store connection.
  Neither its v4 digest nor its source identity attests to the extra
  fixture or to the journal selection. The driver checks those separately.
* The [ordinary Worker](sqlite.json) ran six times with SQLite. A
  [second run](store.json) used ten fresh Worker processes with the
  fixture. Both refused a mismatched bundle pin before state creation.
  Both discovered, captured a file, replayed after the source changed,
  refused different arguments with the same key and replayed again.
  Full report bytes matched on replay within each run. The two
  installations have distinct artifact identifiers. The native trial
  also checked that the entire committed directory was byte-stable
  on the first replay. These are local process tests without SSH.
* The native run also terminated the Worker immediately after the real
  artifact effect and before journal completion. The test process
  exited 93 without a response. Two new processes reported UNKNOWN
  with `observe_original` and another rejected a changed request.
  The artifact effect entry was guarded against re-execution. After
  each refusal the original running request, empty response and all
  artifact bytes were unchanged. The journal gained exactly one
  matching rejection cost row and advanced exactly one generation.
  Power loss remains untested.

## Integration limits

The current slot observer asks for a deferred read transaction. The
fixture maps this to one serialized native transaction, rejects writes
and ends it with a rollback. A second connection submitted its actual
writer request before the second read. The observation kept generation
zero, then the next transaction read the committed row at generation one.
The [controls](controls.json) check the fixed ten-table catalog, ordinary
lease lookup, unsupported managed ownership, write attempts, unknown
statements, SQLite files and sidecars, aliasing and directory replacement.
The fixture has no managed lease tables. Creating a managed owner fails
without changing the journal. This design does not establish the
concurrency semantics of a deferred SQLite read or provide a production
route, migration or independent operator authorization for the new Store.

The first trial exposed the missing deferred read operation. The next
reached the managed-lease catalog query. The adapter now reports only
tables present in the fixed native protocol. An early interruption
check incorrectly expected an unchanged journal after rejection.
The original service explicitly charges these attempts, so the new
checker validates both the retained effect and the exact additional
row. One report writer then shadowed a digest variable and failed
during serialization. Only fresh zero-exit observers count. Initial
development used a cold record over the aggregate budget. Recorded
results use a fresh 142.42 second cold replay.

## Reproduce

Use absolute paths. ROOT contains this experiment, CURRENT and OLD are
the two clean checkouts above and RELEASE is the prior ten-file build
directory. COLD is the successful current cold JSON with its original
nested report and images. Set SEED to the reviewed native compiler,
and use an executable filesystem and a fresh private WORK. Run on
Linux x86-64 with the project's test dependencies.

```bash
set -euo pipefail
umask 077
mkdir "$WORK"
D=$ROOT/experiments/hia_store_current
cd "$WORK"
export TMPDIR=$PWD
mkdir generated
python3 -IB "$D/author.py" "$ROOT" "$WORK/generated"
cmp "$D/codec.hepta" generated/codec.hepta
bash "$D/codec.sh" "$OLD" "$RELEASE" "$WORK/codec"
bash "$D/compose.sh" "$CURRENT" "$SEED" "$COLD" "$WORK/products"
python3 -IB "$D/products.py" "$CURRENT" "$COLD" "$WORK/products"
base=("$CURRENT" "$OLD" "$RELEASE" "$WORK/codec")
python3 -IB "$D/fixture.py" "${base[@]}" "$WORK/agent"
python3 -IB "$D/controls.py" "${base[@]}" "$WORK/controls"
bundle=$WORK/products/artifact-bundle.json
expected=$(sha256sum "$bundle" | cut -d ' ' -f 1)
for mode in sqlite store; do
    python3 -IB "$D/worker.py" "$mode" "${base[@]}" "$WORK/trials" "$bundle" "$expected"
done
python3 -IB "$D/audit.py"
```

The local operator digest includes absolute paths and changes on a fresh
build. The offline audit binds the retained observations to their exact
operator digest. The shell computes a new pin only for this isolated
test of the freshly built package.
