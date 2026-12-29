# Cross-compile the 62 pinned roles with a larger HIA workspace

On a Linux x86-64 host with QEMU AArch64 10.2.1, the old check-only arm accepted
58 of 62 files. The [larger caller](wide_runner.diff) and [wider check-only
pass](wide_admit.diff) produced both expected x86-64 flat and ELF outputs for
all 62 roles. The ARM-hosted tools ran under QEMU and the native x86-64 tools
ran on the host. The 62 role applications were never executed.

- `agent_response_schema` now uses the ordinary path and has a checked ARM product.
- `mcp_input_diagnostic`, `mcp_sdk_request` and `mcp_service_setup` retain the
  x86-64 HBR1 convention. They have no ARM application product here. The six
  original untagged requests to the wider admission pass still fail.
- Across the 59 ordinary roles the AArch64 backend returned all 59 expected
  AArch64 products. An inventory match alone gives no evidence of phone
  execution, protocol correctness or service readiness.

## Rebuild

Keep the original checkout at Hepta `a3b05d17d91020620cb13b0b07c62a414d56752e`
in ROOT. Follow [the original check-only instructions](CHECK_ONLY.md) to obtain ONLY.
WORD points to this directory with the new files, WIDE is a fresh output directory.

```bash
set -euo pipefail
bash "$WORD/wide_check.sh" "$ROOT" "$ONLY" "$WIDE" | cmp - "$WORD/wide_check.log"
for file in products.sha256 receipts.txt readbacks.txt corpus.txt; do
    cmp "$WIDE/$file" "$WORD/wide_check.$file"
done
python3 -IB "$WORD/audit_wide.py" "$ROOT" | cmp - "$WORD/audit_wide.json"
```

The [run log](wide_check.log) records 902 invocations. The ten expected
refusals comprise four original narrow checks, three untagged AArch64 checks
and three untagged x86-64 checks. The other 892 invocations succeeded. Each
of 515 QEMU runs produced two observed text images, checked during execution
of the harness against the corresponding executable. The [readback file](wide_check.readbacks.txt)
stores the lengths and both digests. The runner also confirms the original
backend image can be regenerated after all role requests.

The separate [receipt checker](audit_wide.py) consumes all role rows. It reconstructs
the source and tag bytes, checks both host paths through selection, admission and
emission against the fixed role manifest, reconciles every paired readback and
checks paired bootstrap outputs. It needs only the original role sources, original
native.list and these published records. It cannot independently reobserve
memory, establish runtime safety or prove that the three missing ARM products
would respect the same resource bounds.
