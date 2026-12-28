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
