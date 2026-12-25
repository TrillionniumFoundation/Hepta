#!/bin/sh
# Source-only plan; must not run until root explicitly releases the actual native test.
set -eu
W=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(dirname "$W")
R=/tmp/hia-wave41-extracted/hia_core-0.3.0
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
CORPUS="$ROOT/hia-static-branch-polarity-prep/CORPUS.json"
POLARITY="$W/selection/manifest.json"
mkdir "$W/proof-home" "$W/proof-tmp"
cd "$W"
env -i HOME="$W/proof-home" TMPDIR="$W/proof-tmp" PATH='' LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC \
 /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python -I -S -B "$W/qualify_live_polarity.py" \
 "$R" "$R" "$MAP5" "$M" "$J" "$LM" "$SA" "$RA" "$OPMAN" "$ENVMAN" "$OPJMAN" "$PRIOR16" "$PRIOR17" "$ENVLEAF" "$OPJROWS" "$OPJBYTES" "$W/actual-live-proof" 19 "$O" "$POLARITY" "$CORPUS" "$PRIOR_DIRECT"
