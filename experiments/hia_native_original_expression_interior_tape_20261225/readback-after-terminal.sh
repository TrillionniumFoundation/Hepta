#!/bin/sh
# Only after actual terminal and CPU clearance for offline original witness.
set -eu
cd /workspace/scratch/686d2b155c4e
D=hia-wave59-expression-interior-neutral-tape-prep
P=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python
R=/tmp/hia-wave57-extracted/hia_core-0.3.0
L=hia-wave20-native-author-lexer-prep
PYTHONDONTWRITEBYTECODE=1 "$P" -B "$D/readback.py" "$D" "$R" hia-wave57-residual-plan-compatibility-joint/module-proof-prep/actual-source-first/ACTUAL-COMMON-AUTHOR-RECEIPTS.json.gz hia-wave56-native-expression-neutral-tape-prep/actual-first/REPORT.json.gz "$D/ORIGINAL-EVENT-READBACK.json" "$L/author-312.source" "$L/actual312/actual-original-token-ledger.bin.gz" > "$D/INDEPENDENT-READBACK.json"
