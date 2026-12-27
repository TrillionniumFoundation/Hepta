# Capacity v97 on two Linux x86-64 development hosts

Both ran clean checkouts of [Hepta 0ef53ce](https://github.com/TrillionniumFoundation/Hepta/tree/0ef53ce37e3faf910b85c13d7d74c731cc16f481)
and [Runtime 69204b8](https://github.com/TrillionniumFoundation/hepta-runtime/tree/69204b81f1cbf0a3cb40ec60a556a1cf44401a2c).
These are two separate installations with different binary and manifest hashes.
They use the same sources, catalog and default Worker identity. The compiler
builds objects only. The tests leave the installed service and default profile
unchanged. No issued object was run. The authorization checks include refused
actions.

## What passed on each host

| Opt-in profile | Worker checks | Worker tool requests | MCP calls | MCP checks | Offline CLI refusals |
| --- | ---: | ---: | ---: | ---: | ---: |
| M0 | 15 | 47 | 106 | 19 | — |
| M0 + native Core | 17 | 49 | 109 | 23 | — |
| M3 | 16 | 47 | 106 | 21 | 9 |
| M3 + native Core | 18 | 49 | 109 | 26 | 11 |
| M3 + native JSON/Core | 19 | 71 | 155 | 30 | 13 |

Each official transport run has three sessions with the real Rust program and
a private loopback SSH fixture. All emitted the same 7,496-byte word object and
629,272-byte compiler object. The full compiler input had 126 functions, 1,520
blocks, 8,057 operations and 1,170,912 canonical bytes. The 66 combined CLI
refusals create no MCP requests. Counts describe the successful cohorts.
[attempts.json](attempts.json) also preserves the failed and incomplete cohorts.

Per host, the independent source-only cold replay passed 11 checks and matched
all three generation digests. The modified input converged to a different
digest. M0 completed 38 calls. The three-generation experiment ran 19 stages,
175 native calls and 30 owner invocations including controlled interruption.
The M3, Core and JSON/Core installation passes reconciled 16, 1 and 2 native
calls respectively. Three additional interrupted installations each ended
in HOLD, reconciled child termination and published no manifest. The Core and
JSON/Core control suites each observed 2 positive packages and 12 rejections.
The generations do not inherit full cold qualification. These results cover
specific compiler products. Hosted orchestration, package handling, service
state and some validation remain.

## Failed and incomplete attempts

- [Earlier Hepta f74fb4b](https://github.com/TrillionniumFoundation/Hepta/commit/f74fb4b15a27d3e00cac375f03d6076f6af42a24)
  rejected both complete-compiler controls on both hosts before the deadline.
  The harness still expected v95 compiler bodies and used the older validator
  for some negative controls. The replacement uses the v97 reference and
  validator. The original aggregate status obscured the child failure.
- On host B a JSON Worker attempt and an M3 Direct transport attempt left
  empty reports during storage pressure. The last Direct read has no conclusive
  terminal evidence. An independent attempt in temporary storage failed an SSH
  prerequisite before any MCP call. All three remain excluded. The successful
  assessments used fresh outputs. No inference was made about a missing result.
- The M0 wrapper initially read the wrong filename on both hosts. All six child
  commands exited zero. Reading the actual bridge reports and repeating that
  step in new directories agreed on ten fields including the two packer and
  five observer calls. The wrapper in this kit uses the correct name.
- A subsequent M0 Direct attempt on B exited 120 with incomplete JSON. At a
  later observation about 24 MB was available on that volume. The 25 retained
  child exits had witnesses and the last adoption request was explicitly
  rejected. The partial transport remains unqualified. No root cause is
  attributed. An independent new private fixture passed after storage recovery.

## Review or reproduce

Run `python3 -I -S -B check.py` here to cross-check the four summaries, the
ten installation bindings and the object digests without executing a target.
The source reports and SSH administrative files remain private. The redacted
summaries allow a consistency audit. They are operator observations without
third-party attestation.

For a fresh native run use the pinned repositories above, their own
prerequisites and an ordinary non-root Linux x86-64 account with user systemd,
Python 3.14 and Worker dependencies. Use an empty private workspace with
adequate free storage, owned by that account, mode 0700. Set ROOT to the
absolute canonical directory and put clean sources under Hepta and
hepta-runtime. Run from this kit outside both source trees.

```sh
python3 -I -B replay_installations.py "$ROOT" generation
python3 -I -B replay_installations.py "$ROOT" module
```

These calls execute the checkout's trusted compiler and installation tools.
The second consumes the first run's M0 installation. Do not reuse output
locations. For transport follow the pinned Runtime instructions for the v97 M3
source-pair check with `--observe-default-worker`, and use the pinned Hepta
`experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py` once for
each selected profile. Use the original manifest and the two full object
identities from that run, the private-local-ssh-v1 development profile and new
output paths for every invocation. No server installation is necessary.
The extractors expect the observed source pair as source-pair.log and the
built binary at runtime-target/debug/hepta-runtime under ROOT.

```sh
python3 -I -B extract.py "$ROOT" --transport "$D3" "$C3" "$J3"
python3 -I -B extract_module.py "$ROOT" --transport "$D0" "$C0"
```

The transport arguments are the successful output directories in table order
within their generation. Host B's JSON Worker used a separate private volume,
so its extractor used `--json-worker-root` as well. New time, owner, binary and
manifest digests are expected. The archival checker pins the original run.
