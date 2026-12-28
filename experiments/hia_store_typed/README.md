# Ten Store tests with HIA request admission

Two builds extended [the Store companions](../hia_store_companions/README.md)
with a 40,960-byte capture program and a 144,500-byte publisher.
Both produced identical 6,191,820-byte releases containing six executables
and four modules. The ten members were read-only for both tests. All
48 files in each build directory and all 14 files in the separate
request build matched between runs. The [observer](verify.py) checked
the original test names, exit status, owner modes, trace inventories
and before/after file digests.

| Trial | Native build launches | Valid frames | Refusals | Original tests | Suite time |
| --- | ---: | ---: | ---: | ---: | ---: |
| First | 17 + 8 | 5 | 186 | 10/10 | 75.097 s |
| Second | 17 + 8 | 5 | 186 | 10/10 | 65.849 s |

The [original Python host](https://github.com/TrillionniumFoundation/Hepta/commit/33c3a026adbe7e2c163dce1897e73e898da5aade)
exercises no-SQLite public tools, typed operation dispatch, file capture,
restart and exact replay, ambient selection refusal, initialization races,
namespace replacement and explicit helper selection. Its Worker request
source is 396,089 bytes. [request.sh](request.sh) uses the recovered
compiler and [role 54](../hia_native_candidates/README.md) to produce the
496,871-byte image and its manifest. The manifest identifies the flat
compiler body. The separate request image stays outside the release.
The [other compatibility build](../hia_direct_artifacts/README.md) targets
a different host and source set.

[The HIA frame program](typed_frame.hepta) produces the publisher,
embedding, adapter and linker inputs from checked components. Negative
controls include each of the 144 adapter header bytes, 24 ELF header
bytes and both sides of the command size limit. Bash and GNU tools
supervise files, timeouts and digest checks. The two traced builds
include no host compiler, external assembler, Python, execveat or
network connections. The adapter objects use the pinned templates.
Python runs the original service and independent checks outside those traces.

## Earlier observations and limits

* A publisher for a different ABI failed three of the original nine
  cases. Rebuilding from the matching host sources fixed all three.
* Adding the tenth test with a newer request source triggered the
  original source identity check. A rebuild of the matching image
  with a host-authored manifest passed 10/10. The reported pair uses
  the native manifest path instead.
* The first disk-backed native-manifest run passed all ten cases in
  96.187 s. Its repeat and a separate attempt exceeded the nested
  public-tools deadline of 90 s on a shared machine. The final runs
  used disk for both builds and a private tmpfs for transient test
  state. The same nested deadline applied. These observations establish
  process restart behavior on this host. They provide no power-loss
  durability or disk latency guarantee.

The normal Agent still defaults to SQLite. These private development
installations grant no production authority. Only [summary data](observed.json)
is retained here. Paths, original raw logs and state remain private.

## Reproduction

Use Linux x86-64, Bash, GNU utilities, strace, Clang 20 and the original
host's Python environment. HOST points to a clean checkout of the
historical revision above. ROOT is [439ec91](https://github.com/TrillionniumFoundation/Hepta/commit/439ec91e217a13deec50d91043088c2dd1ffaeb1),
STORE is the direct engine output, AUX contains the two builds from
the companion experiment, D is this directory, and PY is the full
interpreter path. W and TEMP are new private paths on disk and an
executable tmpfs respectively. Use absolute paths.

```bash
set -euo pipefail
umask 077
mkdir -m700 "$W" "$TEMP"
mkdir "$W/driver"
cp "$D"/{generate.py,controls.py,typed_frame.hepta,build.sh,request.sh,verify.py} "$W/driver/"
cd "$W/driver"
python3 -IB generate.py "$ROOT" "$W/typed_frame.hepta"
cmp typed_frame.hepta "$W/typed_frame.hepta"
for k in first second
do
    work="$W/$k"
    mkdir "$work" "$work/home" "$TEMP/$k"
    strace -f -qq -s192 -e trace=execve,execveat,connect -o "$work/processes.log" \
        /bin/bash build.sh "$HOST" "$STORE" "$AUX/$k" "$work/out" > "$work/before" 2> "$work/err"
    strace -f -qq -s192 -e trace=execve,execveat,connect -o "$work/req.log" \
        /bin/bash request.sh "$HOST" "$ROOT" "$AUX/$k/seed" "$work/request" > "$work/req.out" 2> "$work/req.err"
    python3 -ISB controls.py "$work/out" > "$work/controls.json"
    R="$work/out/release"
    cd "$HOST"
    rc=0
    env -i PATH=/usr/lib/llvm-20/bin:/usr/bin:/bin TMPDIR="$TEMP/$k" HOME="$work/home" \
        LANG=C.UTF-8 HEPTA_CLANG=/usr/bin/clang-20 "$PY" -B -m tests.test_hia_agent_store_runtime \
        --executable "$R/hia-agent-store" --module-root "$R" --initializer "$R/hia-agent-store-init" \
        --batch "$R/hia-agent-batch-commit" --cost-sequence "$R/hia-sqlite-agent-cost-sequence" \
        --worker-request-manifest "$work/request/manifest.json" --test-root "$TEMP/$k" \
        > "$work/stdout" 2> "$work/stderr" || rc=$?
    echo "$rc" > "$work/result"
    test "$rc" = 0
    (cd "$R" && sha256sum *) > "$work/after"
    cd "$W/driver"
done
python3 -ISB verify.py "$W" "$HOST" > "$W/observed.json"
```

Run `python3 -ISB verify.py` in this directory for the retained record.
Fresh trace hashes and elapsed times will vary.
