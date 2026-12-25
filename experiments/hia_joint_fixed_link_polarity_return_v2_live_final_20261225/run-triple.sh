#!/bin/sh
# Source-only reviewed plan. Invoke only when root gives explicit actual release.
set -eu
W=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(dirname "$W")
R=/tmp/hia-wave41-immutable-byte-author-joint/source
O="$W/overlay"
S="$ROOT/hia-wave17-author-helper-selections"; M="$S/selection-map.json"
J="$ROOT/hia-author-environment-join-package-2030/helper-recovery/manifest.json"
LM="$ROOT/hia-author-layout-planner-prep/selection/manifest.json"
MAP5="$ROOT/hia-wave24-original-author-package-prep/selection-map.json"
SA="$ROOT/hia-wave28-native-statement-live-compose-prep/selection/manifest.json"
RA="$ROOT/hia-author-residual-expression-classifier-prep/selection/manifest.json"
OPR="$ROOT/hia-author-memo-operation-materializer-prep"; OPMAN="$OPR/selection/manifest.json"
PRIOR16="$ROOT/hia-wave30-native-statement-residual-compose-prep/actual-corrected-overlay312/REPORT.json.gz"
PRIOR17="$OPR/live-proof/REPORT.json.gz"
ENV="$ROOT/hia-wave34-native-envelope-live-compose-prep"; ENVMAN="$ENV/selection/manifest.json"
ENVLEAF="$ROOT/hia-wave32-native-author-envelope-writer-prep/actual312/REPORT.json.gz"
OPJ="$ROOT/hia-author-operation-json-fragment-prep"; OPJMAN="$OPJ/selection/manifest.json"
OPJROWS="$OPJ/proof/ROWS.json.gz"; OPJBYTES="$OPJ/proof/OP-ROWS.bin.gz"
PRIOR_DIRECT="$ROOT/hia-wave41-immutable-byte-author-joint-prep/selected19-verify-bytes-exact-raw/REPORT.json.gz"
POLARITY="$ROOT/hia-static-branch-polarity-live-prep/selection/manifest.json"
CORPUS="$ROOT/hia-static-branch-polarity-prep/CORPUS.json"
PRIOR_POLARITY="$ROOT/hia-static-branch-polarity-live-prep/actual-live-proof/REPORT.json.gz"
PRIOR2267="$ROOT/hia-wave47-live-postfold-native-final-prep/actual-overlay312/REPORT.json.gz"
mkdir "$W/proof-home" "$W/proof-tmp"
cd "$W"
env -i HOME="$W/proof-home" TMPDIR="$W/proof-tmp" PATH='' LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC \
 /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python -I -S -B "$W/qualify_triple.py" \
 "$R" "$R" "$MAP5" "$M" "$J" "$LM" "$SA" "$RA" "$OPMAN" "$ENVMAN" "$OPJMAN" "$PRIOR16" "$PRIOR17" "$ENVLEAF" "$OPJROWS" "$OPJBYTES" "$W/actual-triple-proof" 19 "$O" "$PRIOR_DIRECT" "$POLARITY" "$CORPUS" "$PRIOR_POLARITY" "$PRIOR2267"
