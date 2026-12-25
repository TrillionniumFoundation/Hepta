#!/bin/sh
# Prepared only. Run after full exact source+one sdist-derived wheel exists and
# root grants actual. R=actual extracted/full source, P=actual package origin
# (same for source, isolated installed for installed), OUT absent, SUPPORT_SHA
# exact current source support digest. Proof artifacts external fixed historical.
set -eu
[ "$#" -eq 4 ]
R=$1; P=$2; OUT=$3; SUPPORT_SHA=$4
cd <WORKSPACE>
d=hia-wave49-installed-flat-original-author-prep
[ ! -e "$OUT" ]
PYTHONDONTWRITEBYTECODE=1 <PINNED-PYTHON> -B "$R/tools/qualify_hia_common_original_author_flat_final_native.py" "$R" "$P" hia-wave24-original-author-package-prep/selection-map.json hia-wave17-author-helper-selections/selection-map.json hia-author-environment-join-package-2030/helper-recovery/manifest.json hia-author-layout-planner-prep/selection/manifest.json hia-wave28-native-statement-live-compose-prep/selection/manifest.json hia-author-residual-expression-classifier-prep/selection/manifest.json hia-author-memo-operation-materializer-prep/selection/manifest.json hia-wave34-native-envelope-live-compose-prep/selection/manifest.json hia-author-operation-json-fragment-prep/selection/manifest.json hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz hia-author-memo-operation-materializer-prep/live-proof/REPORT.json.gz hia-wave32-native-author-envelope-writer-prep/actual312/REPORT.json.gz hia-author-operation-json-fragment-prep/proof/ROWS.json.gz hia-author-operation-json-fragment-prep/proof/OP-ROWS.bin.gz "$OUT" 19 hia-static-branch-polarity-live-prep/selection/manifest.json hia-static-branch-polarity-prep/CORPUS.json hia-wave36-direct-native-core-verification-prep/actual-overlay312/REPORT.json.gz "$(pwd)" "$d/selection/fbt/manifest.json" "$d/selection/fop/manifest.json" "$d/selection/fen/manifest.json" hia-recovered-common-cli-1225/renderer/manifest.json hia-wave49-live-return-adaptation-v2-prep/selection/manifest.json hia-wave53-installed-graph-materialization-prep/selection/lmr/manifest.json hia-wave53-installed-graph-materialization-prep/selection/fwm/manifest.json hia-wave53-installed-graph-materialization-prep/selection/fmr/manifest.json "$SUPPORT_SHA"
