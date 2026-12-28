# From MCP assembly to workspace bytes

The reviewed [assembly frontend](../../examples/hia_bootstrap/assembly_core_frontend.hepta)
builds a native executable by changing just the module name in its header.
[The new HIA record writer](batch.hepta) converts the resulting function
objects to canonical key order and emits each length and body. The
[producer](producer.py) sends the original assembly to the native planner,
uses its function boundaries to frame source batches, and forwards the
resulting records to the native workspace writer. It never calls a host
assembly parser or JSON serializer. Python transports bytes, forms command
headers, sequences the four tools and checks limits and identities.

The [Word64 owner](../hia_word64_consumers/run_word64_consumer.py) has an
explicit four-command route. It supplies the bytes produced by these
commands to the original owner only after comparing the full workspace
against the independent reference partition, and every writer request
and response digest against the prior two-command path. Host semantic
verification and independent partition facts remain required. No new
path is selected by default. The [earlier pilot](../hia_workspace_writer/owners.json)
remains bound to [its original driver](https://github.com/TrillionniumFoundation/Hepta/blob/7fe6c724619abf9ec8c1381ce0dda2b28d25b57d/experiments/hia_word64_consumers/run_word64_consumer.py).

## Measured scope

The original compiler and the installed executable-profile Agent
independently reproduced both new executables. The [recorded run](results.json)
used the 62 complete MCP assembly sources from f94386a. There were 71
reader invocations, 71 record writer invocations and 2,112 functions.
The 20,427,125 bytes of framed records generated 20,580,952 bytes of
workspace output. All 256 writer segments, graphs and workspace digests
match [the earlier run](../hia_workspace_writer/results.json).

The writer consumes the compact ASCII subset produced by this reader
for these inputs. It supports versions 8 and 9, at most 256 function
objects per batch, depth 32, up to eight distinct keys per object, simple
unescaped strings, booleans and unsigned decimal integers. Source batches
are capped at 275,000 bytes and reader output at 900,000 bytes. The
command returns no bytes on refusal. It does not establish that input
is valid HIA. The [controls](controls.json) include the 24 permutations
of four fields, the exact capacity and 44 rejected frames.

## Reproduction

Use a clean f94386a source checkout, the [installed B profile](../hia_mcp_release/README.md)
and a fresh output directory outside both trees. The observer verifies all
tool identities and original inputs. It does not need a service connection.

```sh
dir=experiments/hia_workspace_frontend
python3 -IB "$dir/qualify.py" --root "$ROOT" --compiler "$B/hia-compiler" \
  --agent "$B/hia-native" --planner "$B/hia-planner" --writer "$B/hia-writer" --work "$OUT"
python3 -IB "$dir/controls.py" "$OUT/batch"
python3 -IB "$dir/audit.py"
```

Add the following to the existing [package invocation](../hia_workspace_writer/README.md)
to select the new record producer.

```sh
--reader "$OUT/reader" --records "$OUT/batch"
```

For an individual Word64 compilation, pass both existing planner and
writer flags together with `--native-reader "$OUT/reader"` and
`--native-records "$OUT/batch"`. Use four parts. Rebuild the Word64
object and slot packer under the chosen driver directory. The original
receipt admission binds their provenance to that directory.

## Complete package comparison

Two independent builds used the original compiler, G3 and application
reference at [f94386a](../../docs/evidence/hia-native-f94386a/package.json).
The [segments run](segments.json) used the native planner and writer. The
[records run](records.json) also used the HIA reader and record producer.
Both completed 620 compiler calls, 1,550 bridge calls and 35 packer calls.
Each included all 62 complete sources for the 64 roles. Reopening the
physical work directories rechecked the original workspaces, component
graphs, frame streams, compilation and bridge observations, publication
records, and bytes of all three native products.

| Native ELF | Bytes in both runs |
| --- | ---: |
| Job bridge | 2,625,510 |
| Request audit | 2,528,219 |
| MCP service | 10,656,506 |

Admission did not start the applications. A subsequent isolated
[release check](../hia_mcp_release/README.md) selected each rebuilt
service in a separate run. Each reproduced the original release report
`ecb18d94a12699d733e6441a4a2238c9b27a1fc92ae0d59a270e52f376f9af98`.
Each run covered two installations and a rollback, with 21 service
launches. This checks discovery, refusals and empty-state readbacks.
It leaves Worker execution and persistent-state migration open.

Run `python3 -IB experiments/hia_workspace_frontend/check_readmission.py`
to verify the published receipts. For a new physical build, keep the
exact driver directories and the `build.json` digest printed by the
package command. For the records profile use the current package and
consumer drivers. The segment-only profile uses the corresponding
earlier drivers with the digests specified in [readmit.py](readmit.py).
Use absolute paths for the following invocation.

~~~sh
python3 -IB "$dir/readmit.py" --profile records --build-sha256 "$BUILD_SHA" \
  --root "$COMPILER" --build "$DEST" --drivers "$DRIVERS" --output "$FRESH_RECHECK" \
  --reference "$PWD/docs/evidence/hia-native-f94386a/package.json" \
  --records "$PWD/experiments/hia_workspace_frontend/results.json"
~~~
