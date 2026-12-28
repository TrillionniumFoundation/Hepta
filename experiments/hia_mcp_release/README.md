# Private MCP release with eight HIA-built programs

[produce.sh](produce.sh) builds [the HIA writer](pack.hepta) with the
third-generation Agent and compiler. Both outputs must match a fixed
digest. The writer emits all HIAREL01 bytes for the compiler, service,
Agent, writer itself, planner, installer, selector and workspace writer.
Bash reads file sizes and transports the slices in order. A and B each
occupy 12,873,038 bytes. They differ only in the Agent's output profile.

A request contains the zero-based role, byte offset and eight payload sizes.
Each is an eight-digit decimal field. The payload is one 512 KiB slice or
the exact remaining tail. The writer checks numeric syntax, alignment, ELF
prefix on first slices, role, length and total capacity before emission.
It emits the package header only for role 0 at offset 0. Member metadata
appears once per role at offset 0. Every member is mode 0500. A single
slice cannot attest to ordering or completeness. Both streams require a
preselected whole-package digest. The observer independently builds both
reference streams with Python struct and compares every byte.

## Measured transitions

The [Linux x86-64 run](report.json) used the [re-admitted service](../../docs/evidence/hia-native-f94386a/package.json)
and separate 19-role controller. It installed A with G3 tools, installed B
with A's tools and rolled back with B's tools in a new private directory.
Incorrect package identity, stale selection and wrong rollback bytes
were refused. Each transition rechecked selection and contents, reproduced
all 30 slices with the installed writer, and launched the service directly
from the selected installation. The checker compared each full MCP response
to [the seven original observations](../../docs/evidence/hia-native-f94386a/discovery.json).
Across 21 process starts, the 12 successful sessions each launched the
native request audit once. Nine invalid configurations returned no output.
No connection calls were observed.

The installed compiler rebuilt three executable and three flat images
at every step. Agent A initially rejected an executable-profile input
during test development. The replay retains that refusal for all three
programs. It compares A's flat output with the corresponding installed
image after the 542-byte executable prefix. B must reproduce each entire
executable. The [97 positive and 51 negative cases](controls.json)
also check exact total capacity, chunk boundaries and empty refusal output.

The observer uses Python for independent checks, private state setup,
process sequencing and tracing. Only discovery and local read-only tools
on empty state are covered. The run left the default entry and live Worker
unchanged and used no SSH transport.

## Replay

Use the original clean f94386a checkout for configuration, an unused
external directory, the retained G3 release build, the controller and
the planner and writer from the [workspace run](../hia_workspace_writer/README.md).
The service must match the digest fixed in the producer. Run on a private
executable filesystem with Bash, strace, GNU coreutils and Python.

```sh
exp=experiments/hia_mcp_release
python3 -IB "$exp/generate.py" "$ROOT" | cmp - "$exp/pack.hepta"
python3 -IB "$exp/qualify.py" --root "$ROOT" --generation "$G3" \
  --service "$SERVICE" --controller "$CONTROLLER" --planner "$PLANNER" \
  --writer "$WRITER" --output "$OUT"
python3 -IB "$exp/controls.py" "$OUT/bundle/pack"
python3 -IB "$exp/audit.py"
```
