# A Linux release built from the Android compiler export

The [physical Android run](../hia_a64_payloads/README.md) exported a
628,650-byte Linux x86-64 compiler. The file matched both the device
receipt and an independent Linux build. The exported file was the
initial seed for [the complete backend replay](../hia_seed_backend/README.md)
at [78d8901](https://github.com/TrillionniumFoundation/Hepta/commit/78d890106a7561b9e05050144b2415d98880ac5e).

| Stage | Observation |
| --- | --- |
| First build from the exported seed | 54 candidate roles, 74 additional machine and Core images, 133 manifests |
| Private installation | Two eight-file packages of 11,803,057 bytes each |
| Selections | Flat at 1, executable at 2, flat again at 3 |
| Second build from the selected compiler | 128 image files and 133 manifests matched, with separate file identities |
| Independent consumer tests | 95 passed using the first inventory |

Each image inventory totals 25,132,686 bytes. The digest of the dedicated
encoder manifest also matches the one used for the [checked SSH releases](../../docs/evidence/hia-mcp-e61e613/checked/README.md).
This run did not operate a live SSH or MCP service. Production state was
unchanged.

The Linux [process inventory](processes.json) contains 8,103 successful
exec calls in the rebuild trace. Of these, 2,329 target local project
programs and 5,774 target Bash and host utilities. There were no observed
connect or execveat calls. Host processes provide file management, digest
checks and supervision. Android generated the compiler. Linux ran the
two backend builds and the installed release. The separate Python driver
for the 95 tests ran outside the trace. These are the same test definitions
as in the backend experiment, repeated on a new build.

## Reproduction

Run `python3 -ISB verify.py` here to check the [saved summaries](observed.json)
against the original phone trace, cross-check and driver identities.

For an independent replay use the Linux checkout above. Set D to this
directory in the evidence checkout, S to an unused absolute private
directory, EXPORT to the original phone x86-m3 product and CHECK_PYTHON
to the offline project interpreter with Z3 4.15.4. Use GNU tools and
strace on x86-64 Linux. This audit is specific to the retained Android
trial and the recorded command paths. A new device trial has different
receipts.

```bash
set -euo pipefail
umask 077
mkdir -m700 "$S"
export CHECK_PYTHON LC_ALL=C
install -m400 "$D"/../hia_a64_payloads/result/phone/{results,trace}.json "$S/"
install -m500 "$EXPORT" "$S/seed"
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
printf '%s  %s\n' "$pin" "$S/seed" | sha256sum --check --strict --quiet -
p=experiments/hia_seed_backend
strace -qq -f -s 192 -e trace=execve,execveat,connect -o "$S/rebuild.trace" \
    /bin/bash "$p/run.sh" "$PWD" "$S/seed" "$S/init" > "$S/stdout" 2> "$S/err"
python3 -IB "$p/check.py" "$S/init/first" --compare "$S/init/second" > "$S/checked.json"
bash "$p/consumers.sh" "$PWD" "$S/init/first" "$S/test"
python3 -ISB "$D/verify.py" "$S" > "$S/observed.json"
```

The audit removes the private absolute path from local start counts.
Raw traces and transient release state remain private. PIDs and the
resulting full trace digests change on a new invocation.
