#!/bin/sh
# No invocation until parent CPU clearance.
set -eu
cd /workspace/scratch/686d2b155c4e
D=hia-wave56-native-expression-neutral-tape-prep
R=/tmp/hia-wave53-extracted/hia_core-0.3.0
H=hia-wave17-recovered
P=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python
export PYTHONDONTWRITEBYTECODE=1
test ! -e "$D/expression-tape.hepta"
"$P" -B "$D/generate.py" "$R" "$D/expression-tape.hepta" > "$D/generate-actual.log" 2>&1
"$P" -B "$D/build.py" "$H/historical-source" "$D/built" "$D/expression-tape.hepta" "$H/2017-cold.json" "$H/recovered-historical-B3.image.bin" > "$D/build-actual.log" 2>&1
"$P" -B "$D/qualify.py" "$R" hia-wave54-common-flat-installed-union-prep/actual-source-first/ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz hia-wave23-native-author-expression-ast-prep/actual312/REPORT.json.gz hia-wave24-original-author-package-prep/selection-map.json "$D/built" "$D/expression-tape.hepta" "$D/actual-first" > "$D/actual-first.log" 2>&1
