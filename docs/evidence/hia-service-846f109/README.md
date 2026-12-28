# Android ARM64 service replay

[android.json](android.json) records another physical Android 36
arm64-v8a run of the [HIA service fixture](../../../experiments/hia_a64_service/README.md)
from `846f109c96667ba9c934749b6366ffe4f88e41ed`. The receipt's
`commit` field identifies the historical HIA input tree
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`.

The phone bootstrapped from four text files using the system shell
and awk, then completed three native self-generations. Generation 3
compiled 12 HIA bodies from 2,088,030 source bytes. The resulting
2,359,296-byte static ELF matched the retained digest
`a7b5a770e2bb0c19d4a32ec2f0b84730fcabf15d750d1c2daa5d2bf1686a934c`.
The host prepared the layout, fixture and comparison reference.
Compilation and assembly of the executable ran on the phone.

| Interval | Observation |
| --- | ---: |
| Source bootstrap and three generations, wall time | 26.246 s |
| Service upload, controls, execution and readback, wall time | 5.453 s |
| Compilation of p0 through p11, sum of native times | 593.489 ms |
| Owner A, native time | 576.950 ms |
| Owner B, native time | 572.553 ms |
| Owner A in a new process, native time | 583.668 ms |

The native times are parts of the service interval. Each full batch
made 176 component calls for 16 JSON-RPC lines, with 15 ordered replies
and one silent notification. The two owners saw different synthetic
records. A fresh process restored the first result. The reference
rebuilt the 2,617,583-byte bootstrap and 38,500,712-byte service streams
and checked all replies across this and the two previously retained
trials. Negative tests rejected 155 evidence substitutions, 80 single-byte
corruptions and 17 semantic, range and layout changes. The phone binding
was rechecked and the private working directory was removed.

Ten programs run unchanged. Two fixture programs supply in-memory
control and metadata access. The worker-bound request was refused.
Real SSH workers, network sessions, production scheduling, durable
audit storage and device attestation remain outside this test.
The companion [Apple role scan](../../../experiments/hia_macos_role_scan/README.md)
measures two source scanning functions over 62 roles from the same historical tree.

## Reproduction

Use a checkout containing this receipt and the matching experiment.
All four checks run offline. Supply a read-only Git checkout `FROZEN`
at the historical input revision for the last two checks.

```sh
D=experiments/hia_a64_service
R=docs/evidence/hia-service-846f109/android.json
python3 -IB "$D/verify_service.py" --compare "$R"
python3 -IB "$D/test_evidence.py"
python3 -IB "$D/verify_service.py" --root "$FROZEN" --compare "$R"
python3 -IB "$D/test_reference.py" --root "$FROZEN"
```

For a fresh physical run, use the private authorized device manifest
described in the [cold qualification](../../../experiments/hia_a64_cold/README.md)
and an unused output directory. The untraced entry was used here.
Keep the manifest and device identifiers private.

```sh
OUT=$(mktemp -d)
python3 -IB "$D/run_service.py" --root "$FROZEN" --manifest "$MANIFEST" --output "$OUT/trial"
python3 -IB "$D/verify_service.py" --root "$FROZEN" --compare "$OUT/trial/results.json"
```

## Isolated source selection

The observed run used a temporary export so unrelated experiments
could not affect the import path. To repeat that selection in Bash,
run the block below from the repository root and reuse the verification
or device commands above with this value of `D`.

```bash
set -euo pipefail
S=$(mktemp -d)
test "$(git -C "$FROZEN" rev-parse HEAD)" = c462f377d6c8da77b61e2f1ede73a70ddd1b59a4
git -C "$FROZEN" archive HEAD hepta tools examples/hia_bootstrap docs/HIA_SELFHOST_CORE_SUPPORT.json |
    tar xf - -C "$S"
git archive 846f109c96667ba9c934749b6366ffe4f88e41ed \
    hepta/hia_v9_aarch64.py \
    experiments/hia_native_partition/{partition.hepta,native_partition.py,controls.py,records.json} \
    experiments/{hia_v9_arm64,hia_compiler_android,hia_a64_self,hia_a64_static,hia_a64_native} \
    experiments/{hia_a64_arena,hia_a64_cold,hia_a64_awk,hia_a64_resident,hia_a64_service} |
    tar xf - -C "$S"
D="$S/experiments/hia_a64_service"
```
