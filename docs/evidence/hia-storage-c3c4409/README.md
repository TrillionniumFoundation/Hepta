# Durable HIA reads on physical Android 36

Two fresh USB trials used the [read fixture](../../../experiments/hia_a64_read/README.md)
and the [paged store](../../../experiments/hia_a64_store/README.md)
from `c3c44092470b22cca50bf97e709bd76947d97232`. Both used the original
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4` checkout for historical HIA
input. The phone ran ARM64, started each trial from four text files,
reproduced three native compiler generations and built each service
on the device. The host supplied source, layout and test data. Each
trial rechecked the private physical binding and removed its fresh
device directory. No application was installed.

| Measured interval or observation | [Read](read/results.json) | [Paged store](store/results.json) |
| --- | ---: | ---: |
| Source bootstrap, wall time | 26.163 s | 25.651 s |
| Suite upload, controls, execution and readback, wall time | 30.833 s | 55.832 s |
| Service processes | 10 | 21 |
| Sum of native service intervals within the suite | 5,992.840 ms | 14,288.880 ms |
| Complete suite stream reconstructed, bytes | 131,681,821 | 250,577,612 |
| Static service executable, bytes | 5,308,416 | 5,373,952 |
| ADB launches | 70 | 71 |

In the first trial three reads succeeded. A one-byte edit caused
a typed refusal without source disclosure. Restoring the file
reproduced the initial payload. In the second trial a process was
stopped between staging-file sync and rename. A request using the
unpublished cursor failed. Retrying the first page published it,
and the same second-page request succeeded. The interrupted record
remained unknown. These 15 paged requests ended with ten completions,
four typed refusals and that one unknown record. Both trials ran six
additional owner-scoped history, archive and usage queries.

[The first trace](read/trace.json) and [the second trace](store/trace.json)
each contain one Python and 60 Git launches. The binaries, order
digests, transfer order and manifest key sets match the corresponding
traced originals. Only the results digests differ. The [combined
check](verify_pair.py) verifies both original contracts and requires
91 distinct native audit IDs across the two new trials and seven
references. Each suite includes two Android and one Linux reference.
The paged suite adds a second Linux CPU. The new runs contribute 19 IDs.
The optional source check reconstructs all six Android streams.

These are single trials with a local test owner, synthetic identities
and isolated files. No production storage, authenticated transport,
remote Worker or power-loss recovery was exercised. Timings include
device storage costs and do not establish architecture speed rankings.

## Check retained observations

From a checkout containing the experiments and these receipts, run
the first three checks offline. The final command additionally
uses a clean checkout at the historical input revision as `ROOT`.

```sh
E=docs/evidence/hia-storage-c3c4409
python3 -IB "$E/verify_pair.py"
python3 -IB experiments/hia_a64_read/test_read.py
python3 -IB experiments/hia_a64_store/test_store.py
python3 -IB "$E/verify_pair.py" --root "$ROOT"
```

The original negative suites rejected 564 read and 2,742 paged-store
mutations. Six additional substitutions of host counts, trace bindings
and device receipts were rejected by the combined check.

## Fresh Android run

The recorded selection used the following isolated export in Bash.
Keep the authorized manifest on the Linux host. It binds the ADB
binary and one physical phone to its existing boot and transport.
Use a private executable temporary directory with space for stream
reconstruction. The traced entry points require Linux strace.

```bash
set -euo pipefail
umask 077
REF=c3c44092470b22cca50bf97e709bd76947d97232
test "$(git -C "$ROOT" rev-parse HEAD)" = c462f377d6c8da77b61e2f1ede73a70ddd1b59a4
WORK=$(mktemp -d)
S=$WORK/export
mkdir "$S"
git -C "$ROOT" archive HEAD hepta tools examples/hia_bootstrap docs/HIA_SELFHOST_CORE_SUPPORT.json |
    tar xf - -C "$S"
git archive "$REF" hepta/hia_v9_aarch64.py \
    experiments/hia_native_partition/{partition.hepta,native_partition.py,controls.py,records.json} \
    experiments/{hia_v9_arm64,hia_compiler_android,hia_a64_self,hia_a64_static,hia_a64_native} \
    experiments/{hia_a64_arena,hia_a64_cold,hia_a64_awk,hia_a64_resident,hia_a64_service} \
    experiments/{hia_a64_persistence,hia_a64_rpc,hia_a64_live,hia_a64_read,hia_a64_store} \
    experiments/{hia_rpc_x86,hia_wide_direct} |
    tar xf - -C "$S"
for key in store read; do
    D="$S/experiments/hia_a64_$key"
    python3 -IB "$D/trace_$key.py" --root "$ROOT" --manifest "$MANIFEST" --output "$WORK/$key"
    python3 -IB "$D/verify_$key.py" --root "$ROOT" --compare "$WORK/$key/results.json"
done
```
