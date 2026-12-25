#!/bin/sh
# Do not execute without separate exact reviewed parent approval.
set -eu
cd /workspace/scratch/686d2b155c4e
D=hia-wave68-native-expression-typed-request-mode2-plan
R=/tmp/hia-wave57-extracted/hia_core-0.3.0
H=hia-wave17-recovered
P=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python
OLD=hia-wave49-live-return-adaptation-v2-prep/selection/manifest.json
export PYTHONDONTWRITEBYTECODE=1
test ! -e "$D/mode2.hepta"
test ! -e "$D/built"
test ! -e "$D/actual-first"
test -f "$D/APPROVED-ACTUAL-PREREG.json"
"$P" -B "$D/generate.py" "$R" "$D/mode2.hepta" > "$D/generate-actual.log" 2>&1
"$P" -B "$D/build.py" "$H/historical-source" "$D/built" "$D/mode2.hepta" "$H/2017-cold.json" "$H/recovered-historical-B3.image.bin" "$R" > "$D/build-actual.log" 2>&1
"$P" -B "$D/qualify.py" "$R" "$D" "$D/built" "$D/mode2.hepta" "$D/actual-first" "$OLD" > "$D/actual-first.log" 2>&1
"$P" -B "$D/readback.py" "$D" "$D/actual-first" > "$D/readback-actual.log" 2>&1
