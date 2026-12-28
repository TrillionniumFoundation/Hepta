# Four Rust MCP controllers sharing one HIA Worker state directory

Three development runs exercised [Hepta 0833b58](https://github.com/TrillionniumFoundation/Hepta/commit/0833b58fbced0cbeac2c45b3349ad9474f9aa81d) and [hepta-runtime ea03612](https://github.com/TrillionniumFoundation/hepta-runtime/commit/ea03612e3814a02c0121e68dab66cd26e2eca0d1). The [observations](observed.json) pin the measured source trees, Runtime binary, Worker, helper image, official cold report and SSH fixture.

Each run started a private OpenSSH daemon on Linux x86-64 loopback, four independent Rust stdio controllers and one client per controller. All four controllers used the same Worker configuration and application state. Each owned a distinct controller directory and remote job directory. Each request launched or observed a Worker through the original Runtime tools. Calls were limited to discovery and job observation. The experiment covers local SSH, controller restart, contention and admission. It makes no claim about an independent physical host, concurrent adoption or loss of a machine.

## Measured outcomes

| Run | Minimum common call overlap | First-use responses completed | First-use responses uncertain | Pipeline reply order |
| --- | ---: | ---: | ---: | --- |
| 1 | 415.0 ms | 1 | 3 | 7004, 7003, 7001, 7002 |
| 2 | 422.4 ms | 2 | 2 | 7001, 7002, 7004, 7003 |
| 3 | 406.6 ms | 1 | 3 | 7004, 7001, 7003, 7002 |

The overlap measures the intersection of four client call intervals. Each of the nine barrier rounds per run had positive overlap. These durations include transport and observation time. They cannot establish simultaneous CPU execution or throughput.

**A new shared key can return an uncertain result to another controller.** In a preliminary attempt we expected four completions and stopped on the first uncertainty. The Worker journal records intent before a terminal result exists. A concurrent reader of that intent can receive `E_HIA_REQUEST_UNKNOWN`. Rust then returns `HIA_REQUEST_UNKNOWN` with the original job ID, request digest and `observe_original`. The measured runs check the raw rejection and its binding to the controller response. An unrelated failure fails the gate. Four of the twelve initial observations completed. The remaining eight stayed uncertain on exact retries and after restart. Each race required at least one confirmed response, and all confirmed responses had to agree.

For a key committed before concurrent reads, all four controllers returned identical Worker report bytes. Changing the section with the same key produced four bound conflicts per run. Repeating the original arguments recovered the original responses. Four same-key RPC frames sent to a single controller before reading replies all returned accepted handles for one job. Their out-of-order replies were matched by RPC ID. A separate request deliberately left its response unread. Its original owner record was observed before all four controllers closed. The four newly started controllers recovered that job and the original receipts without creating replacement jobs.

Each run checked 14 distinct jobs and 27 terminal receipts. Thirteen jobs were observed before and after restart. The unread request supplied the fourteenth original job, observed through its stored ID and its receipt after restart. The 42 jobs across the three runs all reported successful process exit and durable terminal publication. This includes Worker processes which correctly returned an uncertain domain outcome. Those outcomes remain separate from confirmed discoveries.

## Resource and cleanup controls

A second writer to an already owned controller directory was rejected. An earlier attempt to share that directory also failed the same lock. Separate states let independent controllers operate against one Worker journal.

The admission checks started the controller at both inclusive endpoints of the profile, 64 MiB with 1 second and 16 GiB with 3,600 seconds. They initialized MCP, listed tools and checked an empty job inventory. Four additional configurations at one byte below or above the memory range and one second below or above the time range failed for the exact resource policy reason. Endpoint checks launched no HIA workload. The discovery runs used the original 1 GiB and 120-second Worker limits and 180-second MCP timeout. Memory exhaustion and forced timeout were outside this test.

The three private daemons exited normally. The original fixture removed its ephemeral credentials and reported no changes to existing SSH configuration. After archive verification the temporary experiment workspaces were removed. The raw archive remained private because it contains local paths and operation identifiers. All 154 indexed files verified, including the preliminary reports. The archive index SHA-256 was `24b4412a1d6d472b4e29e302320f46b058c9c59d796d24c413953462f2f90c7b`. Twelve in-memory substitutions in each measured report were rejected, and the originals passed again.

## Reproduction

Run from a clean, non-root Linux x86-64 development account with the same prerequisites as the [paired SSH qualification](../../docs/evidence/hia-mcp-20261228/README.md#reproduction). Use the exact source revisions above. Set `H`, `R`, `BIN` and `P` to canonical absolute paths for Hepta, Runtime, the built Runtime executable and the isolated Python 3.12 interpreter. Use the original cold report at `COLD` and retain its sibling cold directory. A detached copy of the report alone was correctly refused. Keep these experiment scripts outside both measured checkouts. The commands below run inside the experiment directory.

```bash
set -euo pipefail
umask 077
root=$(mktemp -d "$XDG_RUNTIME_DIR/hia-parallel-XXXXXXXX")
for run in one two three
do
  "$P" -I -B qualify.py --hepta "$H" --runtime-source "$R" --runtime "$BIN" \
    --expected-binary-sha256 "$(sha256sum "$BIN" | cut -d' ' -f1)" \
    --cold-report "$COLD" --private-local-root "$root" --allow-private-local-sshd \
    --output "$root/$run"
done
"$P" -I -B review.py "$root/one" "$root/two" "$root/three"
```

The [private reader](review.py) checks the raw captures, committed and uncertain outcomes, original owner identities, restart, RPC bindings, resource controls and cleanup. Repeated runs will differ in timing, reply order and the number of uncertain first-use observations. Run `python3 -I -B check.py` to verify the published summary against the checked-in script. Run `python3 -I -B test_parallel.py` for seven offline rejection tests.
