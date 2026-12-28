# A native HIA client for 56 retained SSH jobs

[The HIA program](journal.hepta) writes typed Store transactions and checks
the bytes returned by the reopened Store. It exercised the
[ten-file release](../hia_store_typed/README.md) with 56 distinct jobs from
[two SSH trials](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
The inputs are public, redacted results. The journal uses each report
digest as the key, the digest of the canonical row as the request field
and a per-route ordinal as the tick. This checks completed-record handling.
It does not replay a live SSH session or measure a production clock.

| Decision | Count per trial | Checked effect |
| --- | ---: | --- |
| Insert | 56 | Generation advances once |
| Exact duplicate | 2 | Generation unchanged |
| Rollback | 1 | The following lookup still misses |
| Missing | 2 | No record returned |
| Found | 60 | All 56 records plus four original values after conflicting requests |
| Conflict | 4 | The client exits with status 2 and empty output |

The four conflicts independently change the request, tool, response and
tick. The trial compares regular files directly in the Store directory
before and after each exchange. Only new inserts change that snapshot.
A separate boundary suite passes six valid extremes and requires 373
malformed inputs or responses to fail. The check covers selected fields
and lengths. It does not authenticate arbitrary Store receipts.

## Observations

Two independent native builds each started the compiler once, initialized
the private Store once, reopened the Store 125 times, and invoked the HIA
client 250 times. The compiled clients were identical at 85,561 bytes.
The process traces contain the expected 377 native starts per build, one
Bash supervisor and the listed GNU utilities. They contain no Python,
external compiler, execveat or connect calls. Python prepares the inputs
and runs two separate oracle trials outside these traces.

All 125 request and verdict pairs match in all four runs. An initial raw
reply comparison failed. The [observer](verify.py) retains all four raw
stream digests and compares every other byte after separating only the
following fields, with offsets relative to their own record starts.

| Record | Half-open byte interval | Occurrences per run |
| --- | --- | ---: |
| HIAQRF01 kind 4 | [224, 240) | 125 |
| HIAWTA01 | [192, 208) | 56 |

The projected digests agree. The two fields are opaque here, so the
claim excludes their semantics and full reply byte identity. An initial
trace invocation put its output beneath the source directory and stopped
at the path guard before the build. Separate directories fixed the
invocation with the guard unchanged. All four final trials used fresh
disk-backed state. This measures reopening across processes. It makes
no power-loss or deployment claim.

## Reproduction

Run `python3 -ISB verify.py` here for the [saved observations](observed.json).
For the full experiment, start in a checkout with this directory and
the SSH evidence, using Linux x86-64, Bash, GNU tools and strace. T points
to the two completed builds from the ten-file release experiment. W is a
fresh private directory outside this checkout. Use absolute paths. The
original independent oracle imported the test helpers from
[b7ffc7b](https://github.com/TrillionniumFoundation/Hepta/commit/b7ffc7be7a83a0d45746ddc1e66b8e8360f009ad).

```bash
set -euo pipefail
umask 077
D=$PWD/experiments/hia_store_journal
C=$PWD/docs/evidence/hia-mcp-e61e613/compiler
mkdir "$W" "$W/cold"
python3 -IB "$D/generate.py" "$PWD" "$W/authored.hepta"
cmp "$W/authored.hepta" "$D/journal.hepta"
python3 -IB "$D/prepare.py" "$W/cold/inputs"
for k in first second
do
    built="$T/$k/out"
    timeout 35 "$built/direct" < "$D/journal.hepta" > "$W/build3-$k"
    chmod 500 "$W/build3-$k"
    python3 -B - "$W/build3-$k" "$built/release" "$C" "$W/check3-$k" \
        < "$D/trial.py" > "$W/fresh3-$k.json"
    (
        cd "$W/cold"
        strace -qq -f -s192 -e trace=execve,execveat,connect -o "$k.log" \
            /bin/bash "$D/run.sh" "$built" "$PWD/inputs" "$PWD/$k" > "$k.pins" 2> "$k.err"
    )
done
cmp "$W/build3-first" "$W/build3-second"
cmp "$W/cold/first.pins" "$W/cold/second.pins"
python3 -ISB "$D/verify.py" "$W" > "$W/observed.json"
```

The independent oracle uses the repository packet helpers. The native
script takes the precomputed inputs and produces its own requests and
verdicts. Raw receipt bytes and process identifiers vary between runs.
