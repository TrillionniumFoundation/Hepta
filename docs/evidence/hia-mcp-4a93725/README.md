# Independent hosts with the ordinary Worker

The [Rust controller](cross_4a.json) on macOS arm64 sent 42 Assembly v2
requests to a private Linux x86-64 Worker over SSH. The source revisions
were [Hepta 4a93725](https://github.com/TrillionniumFoundation/Hepta/commit/4a937257d1763cead7844c905743bd5203fd2ba9)
and Runtime ea03612e3814a02c0121e68dab66cd26e2eca0d1. The
[ordered receipts](cross_4a_receipts.json) cover 12 tools in 94.837 seconds.
All 42 original jobs had terminal results. Forty-one completed normally.
The remaining request attempted a stale adoption and was refused as expected.

The run checked all 256 byte inputs, adopted generation 1 at epoch 1
and restored the original slot at generation 0, epoch 2. After restarting
the controller, five repeated calls reproduced their retained responses.
The owner records for the original jobs were unchanged. The private
[replay observer](../hia-mcp-e3566b1/replay_private.py) is shared with the
earlier two-host study.

Run `python3 -ISB check_cross_4a.py` in this directory to check public
consistency. With the original private trial, supply `--private-root` to
reconstruct the request bindings and compare all 42 Worker logs.

The ordinary Worker used a private home directory and no native helper
selection. The [local M3 installation](../hia-native-4a93725/README.md)
was a different run. This trial does not establish an active server
upgrade or execution of the module compiler objects.

## Module selections

[The three two-host runs](MODULE_SSH.md) exercised the M3, Core and
JSON selections from the same source pair. Each had its own controller
and Worker observations. All 123 original jobs in the completed runs
had terminal responses. Six replays reproduced the two emitted objects
for each installation. An earlier incomplete JSON trial is retained
separately. Run the two module checks from this directory.

```sh
python3 -IB module_ssh_check.py
python3 -IB module_ssh_controls.py
```
