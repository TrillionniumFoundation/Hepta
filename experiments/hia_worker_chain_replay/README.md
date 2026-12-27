# Cold compiler, installed generations and the object-only Worker

This evidence refers to the clean [e34644b tree](https://github.com/TrillionniumFoundation/Hepta/tree/e34644b877621cb6e549c15f2cfd2f894d1b24ae).
Later experiment drivers read those inputs without switching the selected installation.

## Cold observations

The [three local reports](repeats.json) came from separate source exports
on one shared Linux x86-64 host with CPUs 2–5 selected. No previously
built seed or successor was passed to these runs. The fixed qualification
allows 180 seconds followed by up to three seconds for cleanup.

| Run | Observed wall seconds | Outer checks | Inner checks | Native phases |
| --- | ---: | ---: | ---: | ---: |
| 1 | 177.620064 | 11 | 5,157 | 38 |
| 2 | 168.346797 | 11 | 5,157 | 38 |
| 3 | 161.971420 | 11 | 5,157 | 38 |

Each run has the same 2,098 support entries and the same two chains of
three images. B1, B2 and B3 are identical. On modified compiler source
the first successor changes, the next two agree and differ from B3.
These are three observations on one host. They give little margin on the
slowest run and do not establish a time bound. The preceding f2d5f3c
attempts timed out with 12, 16 and 20 of 38 phases complete. Concurrent
load differed, so the entire timing difference cannot be attributed to
the observer transport change.

## Installed profile

Only run 1 supplied the compiler for the [installation chain](chain.json).
The initial installation completed 38 native calls. Three generation
transitions completed 175. Separate installation attempts interrupted
after native work at generation, Core and JSON/Core stages all withheld
publication. Fresh installations passed. Each installation has a distinct
manifest. Their 225 file entries include repeated content across stages.

The Worker passed 19 checks in 73 owned processes, including installation
discovery, 71 tool records and a repeated emission. The longest interval
from qualification start to observed exit was 32.831484 seconds in process
37, against an unchanged 45-second allowance. All 73 owner receipts confirm
normal exit, cleanup and no remaining child. Processes 36 and 38 have
identical request and output hashes.

The [static comparison](OBJECT_ZH.md) found 628,030 identical bytes in
the flat B3 image and the emitted compiler object. The object omits a
public f0. The Worker did not load or execute this object. Separate
re-emission checked encoding. Shared output and all four execution or
slot operations remained unavailable. This private installation has no
inherited cold qualification. The host still participates in supervision
and admission. No Rust provider, SSH, deployment or device was tested
in this chain.

## Rechecking retained local evidence

Use the [original cold layout](../hia_pair_select8/COLD_NATIVE.md) and
[installed generation tools](../hia_compiler_modules_v9_generations/README.md).
Retain the exact outputs and paths, including raw process receipts.
Use a separate checkout with these consumers and the same support
manifest. Supply independently recorded digests from the trusted local
run. The reports contain summaries and digests. They cannot replace the
original files or establish the identity of their operator.

```sh
d=experiments/hia_worker_chain_replay
python -I -B "$d/check_repeats.py" --cold "$COLD" "$PIN" \
  --cold "$COLD2" "$PIN2" --cold "$COLD3" "$PIN3"
python -I -B "$d/check_chain.py" --work "$WORK" --cold "$COLD" \
  --cold-sha256 "$PIN" --worker-sha256 "$WORKER_PIN"
python -I -B "$d/compare_m3_b3.py" --worker "$WORK/m3-json-core-worker" \
  --cold "$COLD" --cold-sha256 "$PIN" --worker-sha256 "$WORKER_PIN"
```

The work directory holds m3-m0, m3-gen, m3-install, m3-core and
m3-json-core. The three interrupt outputs add -interrupted to their
installation names. The two controls append -controls and the final
Worker appends -worker to m3-json-core. No programs inside these directories
are executed by these three checks. They inspect trusted local data,
not arbitrary archives. A fresh run produces new receipt identities.
