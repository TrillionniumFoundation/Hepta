#!/bin/sh
set -eu
cd "${1:?explicit workspace root required}"
D=hia-wave74-native-fixed-keyword-effect-producers-prep
R=${2:?explicit exact W57 comparison root required}
H=hia-wave17-recovered
P=${3:?explicit exact CPython3.12.16 interpreter required}
export PYTHONDONTWRITEBYTECODE=1
test ! -e "$D/producer.hepta"
test ! -e "$D/producer-built"
test ! -e "$D/actual-producer-first"
"$P" -B "$D/check-producer-approval.py" "$D"
"$P" -B "$D/generate-producer.py" "$R" "$D/producer.hepta" > "$D/producer-generate-actual.log" 2>&1
"$P" -B "$D/build-producer.py" "$H/historical-source" "$D/producer-built" "$D/producer.hepta" "$H/2017-cold.json" "$H/recovered-historical-B3.image.bin" "$R" > "$D/producer-build-actual.log" 2>&1
"$P" -B "$D/qualify-producer.py" "$R" "$D" "$D/producer-built" "$D/producer.hepta" "$D/actual-producer-first" > "$D/producer-actual-first.log" 2>&1
"$P" -B "$D/readback-producer.py" "$D" "$D/producer-built" "$D/producer.hepta" "$D/actual-producer-first" > "$D/producer-readback-actual.log" 2>&1
