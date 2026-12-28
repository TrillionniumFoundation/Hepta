# Three Store companions built with HIA

Both [direct Store](../hia_direct_store/README.md) trials ran the original
tests with all three reference companions replaced by HIA-built products.
The clean source was [439ec91](https://github.com/TrillionniumFoundation/Hepta/commit/439ec91e217a13deec50d91043088c2dd1ffaeb1).
The v26 build came from the [recovered compiler](../hia_seed_keyword/release/README.md).
The historical-v95-source qualification provided the independent test oracle.

| Program | Bytes | Native production path |
| --- | ---: | --- |
| hia-agent-store-init | 147,614 | Namespace initialization and the original packer |
| hia-agent-batch-commit | 659,932 | Writer, stager and producer with the three-part packer |
| hia-sqlite-agent-cost-sequence | 49,152 | Two parameterized adapters, an embedded image and the static linker |

Both builds reproduced all 55 files including the three original executables
and the 50,382-byte linker input. The [summary](observed.json) records 34
native tool launches per build. There were no connect or execveat calls.
Bash and GNU tools handled supervision, files, deadlines and digest checks.
Python separately authored the checked-in HIA and observed the results.

The [frame writer](companion_frame.hepta) handles initialization, commit,
embedding, two adapter requests and static linking. It removes the 72-byte
header on each adapter record before linking. The [link filter](link_filter.hepta)
provides 8 MiB of output and 16 MiB of workspace. The frame writer checks
shapes. The driver pins the materials, templates and products by digest.

Each build passed six frame comparisons and 31 refusals, including truncated,
extended, swapped and malformed inputs. The first harness expected a generic
refusal above 1 MiB. The final test checks status 3 at one byte over the
resource limit and status 2 for a malformed frame exactly at the limit.
Both require empty stdout and stderr.

Each replay passed three original Store tests and verified 33 calls,
with 12 successes and 21 expected errors. Runtime bytes can differ between
independent trials. This covers a private Linux x86-64 Store on one host.
The SQLite default and production service remained unchanged.

## Reproduction

Run `python3 -ISB verify.py` here to check the public records. For the
full trial, start with the [Store build](../hia_direct_store/README.md#reproduction).
ROOT names the clean original checkout, STORE its direct output and REF the
independent original historical-v95-source qualification. D names this
directory in a checkout with the new HIA programs. W is a new private path
on an executable filesystem. Use absolute paths.

```bash
set -euo pipefail
mkdir -m 700 "$W"
mkdir -m 700 "$W/driver" "$W/authored"
cp "$D"/{build.sh,companion_frame.hepta,link_filter.hepta,controls.py,generate.py} "$W/driver/"
cd "$W/driver"
python3 -IB generate.py "$ROOT" "$W/authored"
cmp companion_frame.hepta "$W/authored/companion_frame.hepta"
cmp link_filter.hepta "$W/authored/link_filter.hepta"
for k in first second
do
    strace -f -qq -s 192 -e trace=execve,execveat,connect -o "$W/$k.log" \
        /bin/bash build.sh "$ROOT" "$STORE" "$W/$k" > "$W/$k.pins" 2> "$W/$k.err"
    python3 -ISB controls.py "$W/$k" > "$W/$k.ctrl"
    python3 -IB "$ROOT/experiments/hia_direct_store/runtime.py" \
        "$ROOT" "$STORE" "$REF" "$W/$k.runtime" "$W/$k" > "$W/$k.json"
done
python3 -ISB "$D/verify.py" "$W" "$REF" > "$W/observed.json"
```

Private traces contain local paths. The summary retains digests and process
counts. New trace and qualification digests will differ.
