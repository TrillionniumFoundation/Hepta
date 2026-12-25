#!/bin/sh
set -eu
cd /workspace/scratch/686d2b155c4e
D=hia-wave59-expression-interior-neutral-tape-prep
R=/tmp/hia-wave57-extracted/hia_core-0.3.0
P=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python
export PYTHONDONTWRITEBYTECODE=1
test ! -e "$D/actual-second"
# No native source generation or historical rebuild; first source/image retained.
test "$(sha256sum "$D/expression-span-tape.hepta" | cut -d' ' -f1)" = "2d2f04c3da2a39767a1c2d060e78193cc82284c03618e2b1dd54a7236438f737"
test "$(sha256sum "$D/built/first.image.bin" | cut -d' ' -f1)" = "fda64242e7ba47e302e1690a713a9d6c578d974d689fef043eac78f01edb8084"
cmp "$D/built/first.image.bin" "$D/built/repeat.image.bin"
"$P" -B "$D/qualify.py" "$R" hia-wave57-residual-plan-compatibility-joint/module-proof-prep/actual-source-first/ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz hia-wave56-native-expression-neutral-tape-prep/actual-first/REPORT.json.gz hia-wave56-native-expression-neutral-tape-prep/actual-first/FROZEN-CORPUS.json.gz "$D/ORIGINAL-EVENT-READBACK.json" hia-wave24-original-author-package-prep/selection-map.json "$D/built" "$D/expression-span-tape.hepta" "$D/actual-second" > "$D/actual-second.log" 2>&1
