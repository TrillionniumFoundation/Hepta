# Assembly to MCP workspaces with HIA command framing

[stream.sh](stream.sh) runs the complete byte production path without a
Python process. Bash and GNU utilities move data, operate the files,
read two cursor fields and check pinned digests. An installed Agent and
compiler each build the framing, reading and record commands. HIA
produces the following bytes.

| Stage | Output | Executions per run |
| --- | --- | ---: |
| Compiler and executable-profile Agent | Two identical copies of each of three commands | 6 |
| [Framer](frame.hepta) | Reader source profile, planner requests, assembly batches and workspace writer requests | 390 |
| [Planner](../hia_native_partition/README.md) | Function extents, call graph, component and module assignment | 62 |
| [Reader and record writer](../hia_workspace_frontend/README.md) | Core JSON followed by 2,112 length-prefixed functions | 71 each |
| [Workspace writer](../hia_workspace_writer/README.md) | 256 canonical workspace segments | 256 |

The framer accepts a small command tag. `R` selects the executable
profile of the original assembly frontend. `P` requests four parts.
`S` uses the graph's function ranges to return the next assembly
batch, bounded to 275,000 bytes. `F` consumes the same plan, module
index, source header and the next window of records. It determines how
many complete records fit a 900,000-byte writer request. Each module
starts at the first function, even if it needs multiple requests.
Bash forwards the rank and byte count returned by HIA. No record crosses
a batch boundary. The orchestrator requires every module to consume
all of the record stream before accepting the final workspace hash.

## Runs and independent checks

The [first run](first.json) used the f94386a assembly sources and the
[installed B profile](../hia_mcp_release/README.md). On a second Linux
x86-64 host the [repeat](second.json) used d4d84c5 sources with the same
assembly hashes and the 6b03eb1 third-generation commands. The latter
Agent also assembled fresh copies of the planner and writer. Both
traces show 856 HIA commands and the same set of shell and utility calls.
There were no connection attempts or external compiler or linker launches.

An independent Python [observer](observe.py) checked every original
writer request and response digest after each run, including both
multi-frame inputs. The traces, paths, buffers and executables stay in
private storage. The public receipts include per-source record digests,
lengths, process counts and trace identities. The two sets of 20,427,125
record bytes and 20,580,952 workspace bytes agree. [Direct checks](controls.json)
include seven successful boundary cases and 39 empty-output refusals.

The driver operates on the pinned [62-source set](domain.txt). It
does not generalize the parser or replace independent Core semantic
verification. Python still verifies the separately admitted compiler
requests, retains diagnostic reports and manages process ownership.
Neither workspace production nor hash agreement authorizes execution.

## Replay

Use absolute paths to the source root, the four reviewed commands,
and an unused directory on a private executable filesystem. Run under
Linux x86-64 with Bash, GNU coreutils and strace.

```sh
umask 077
exp="$PWD/experiments/hia_workspace_stream"
mkdir -m 700 "$BASE"
strace -o "$BASE/evidence" -f -qq -s 180 -e trace=execve,execveat,connect \
  /bin/bash "$exp/stream.sh" "$ROOT" "$TOOLS" "$BASE.out" > "$BASE/out.log" 2> "$BASE/out.err"
python3 -IB "$exp/observe.py" "$BASE" "$TOOLS" "$PWD/experiments/hia_workspace_writer/results.json"
python3 -IB "$exp/controls.py" "$BASE.out/frame"
python3 -IB "$exp/generate.py" "$ROOT" | cmp - "$exp/frame.hepta"
python3 -IB "$exp/audit.py"
```
