#!/bin/sh
# Prepared command only. Invoke solely after root releases W33/W41 correctness
# owners. No prior artifact or current source is mutated.
set -eu
cd "${HIA_WORKSPACE_ROOT:?set exact historical workspace root}"
d=hia-wave41-fixed-linked-author-source-prep
root=hia-wave33-operation-envelope-joint/source
[ ! -e "$d/actual-overlay312" ]
[ ! -e "$d/actual-overlay312.log" ]
PYTHONDONTWRITEBYTECODE=1 /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python -B "$d/delta/tools/qualify_hia_original_author_source_envelope_verify_bytes_fixed_link.py" "$root" "$root" hia-wave24-original-author-package-prep/selection-map.json hia-wave17-author-helper-selections/selection-map.json hia-author-environment-join-package-2030/helper-recovery/manifest.json hia-author-layout-planner-prep/selection/manifest.json hia-wave28-native-statement-live-compose-prep/selection/manifest.json hia-author-residual-expression-classifier-prep/selection/manifest.json hia-author-memo-operation-materializer-prep/selection/manifest.json hia-wave34-native-envelope-live-compose-prep/selection/manifest.json hia-author-operation-json-fragment-prep/selection/manifest.json hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz hia-author-memo-operation-materializer-prep/live-proof/REPORT.json.gz hia-wave32-native-author-envelope-writer-prep/actual312/REPORT.json.gz hia-author-operation-json-fragment-prep/proof/ROWS.json.gz hia-author-operation-json-fragment-prep/proof/OP-ROWS.bin.gz "$d/actual-overlay312" 19 "$d/overlay" hia-wave36-direct-native-core-verification-prep/actual-overlay312/REPORT.json.gz >"$d/actual-overlay312.log" 2>&1
