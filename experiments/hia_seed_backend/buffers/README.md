# Running the compiler through an explicit borrowed-buffer workload

The existing Agent lifecycle qualified the unmodified selfhost.hepta compiler
in a fresh nonproduction state for each revision. The inputs were
[4a93725](4a93725.json), [b348e7a](b348e7a.json) and [6234595](6234595.json).
Each run used 25 local Worker calls and six separate consumer processes.

Each frozen workload used hepta.hia.agent.workload.v2 with f0 declared in
foreign_buffer_exports, bounded at 1 MiB per buffer. The ordinary direct
backend and linker produced a new 719,784-byte shared compiler. The original
scalar-export Worker object retained its existing scope and was never used.
The baseline and candidate were the same frozen compiler. Evaluation returned
unchanged. No optimization claim follows from activation.

| Frozen input | f0 return | Observation |
| --- | ---: | --- |
| [Valid dynamic select](sample.hepta) | 361 | 361 bytes of native code |
| Malformed condition | 4294967295 | Output unchanged |
| 1,024-byte workspace | 4294967294 | Output unchanged |

For each input, the baseline and candidate VM and native results agreed on
the return and the full input, output and workspace digests. The adoption
request was reproduced exactly with the same resulting receipt. Activation
selected generation 1 at epoch 1. Rollback restored generation 0 at epoch 2.
The earlier generation-1 lease still compiled the valid program after rollback,
and a fresh lease observed generation 0. Both leases were released. Repeating
the original invocation with the released lease returned E_HIA_LEASE.

The private invocation returned all 8,192 output bytes. The final 7,831 bytes
retained the 0xa5 fill. The first 361 bytes matched a [separate stdin compiler](cli.json)
byte for byte, with SHA-256
f8d84b4da959e70490bd246d66bbbec650201407e42e6316d88c4377ef7fe048.
Executing the generated program on 0, 1 and 255 returned 4000000007, 700000001
and 700000001 respectively, with each input byte copied to the output.

Core admission, exact Core identity and encoding rederivation passed.
Independent lowering_refinement remained unsupported for the compiler.
[The 12 existing lifecycle tests](tests-6234595.txt) include required-proof
refusal, changed buffers, invalid extents, abort snapshots and timeout behavior.
These results cover isolated local processes. They confer no production
authority or remote MCP qualification.

## Reproduce

Use an exact clean checkout at each indicated commit for ROOT. Set HEAD to its
40-character commit, PYTHON to a compatible Python interpreter with the project
dependencies and OBS to this evidence directory. Set OUT to a new private path
outside the checkout on an executable Linux x86-64 filesystem. Allocate separate
paths for each revision. Keep the private state, requests, responses and leases
local. The observer writes a summary with no service locations or lease handles.

```sh
umask 077
mkdir -m 700 "$OUT" "$OUT/home" "$OUT/tmp"
cd "$ROOT"
env -i PATH=/usr/bin:/bin HOME="$OUT/home" TMPDIR="$OUT/tmp" TMP="$OUT/tmp" \
  TEMP="$OUT/tmp" LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC "$PYTHON" -I -B \
  tools/qualify_hia_agent_buffer_lifecycle.py \
  --compiler-source examples/hia_bootstrap/selfhost.hepta \
  --expected-source-sha256 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35 \
  --output "$OUT/run"
"$PYTHON" -I -B -S "$OBS/audit.py" --root "$ROOT" --head "$HEAD" --run "$OUT/run"
```

For the independent comparison, supply the reviewed standalone compiler at CLI.
Its expected digest is pinned by the observer. The observer uses the original
CLI process owner with an empty PATH.

```sh
"$PYTHON" -I -B -S "$OBS/check_cli.py" --root "$ROOT" --compiler "$CLI" \
  --source "$OBS/sample.hepta" --output "$OUT/cli"
cmp "$OUT/cli/select/stdout.raw" "$OUT/run/consumer-program.image.bin"
"$PYTHON" -B -E -s -m unittest tests.test_hia_agent_buffer_lifecycle -v
```

Run `python3 -IB verify.py` here to compare the retained public projections
and the CLI control without access to the private state.
