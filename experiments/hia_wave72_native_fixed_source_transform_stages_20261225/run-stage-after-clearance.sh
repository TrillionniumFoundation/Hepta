#!/bin/sh
set -eu
cd "${1:?explicit workspace root required}"
D=hia-wave72-native-fixed-source-transforms-prep
R=${2:?explicit exact W57 comparison root required}
H=hia-wave17-recovered
P=${3:?explicit exact CPython3.12.16 interpreter required}
export PYTHONDONTWRITEBYTECODE=1
test ! -e "$D/stage.hepta"
test ! -e "$D/stage-built"
test ! -e "$D/actual-stage-first"
"$P" -B "$D/check-stage-approval.py" "$D"
"$P" -B "$D/generate-stage.py" "$R" "$D/stage.hepta" > "$D/stage-generate-actual.log" 2>&1
"$P" -B "$D/build-stage.py" "$H/historical-source" "$D/stage-built" "$D/stage.hepta" "$H/2017-cold.json" "$H/recovered-historical-B3.image.bin" "$R" > "$D/stage-build-actual.log" 2>&1
"$P" -B "$D/qualify-stage.py" "$R" "$D" "$D/stage-built" "$D/stage.hepta" "$D/actual-stage-first" > "$D/stage-actual-first.log" 2>&1
"$P" -B "$D/readback-stage.py" "$D" "$D/stage-built" "$D/stage.hepta" "$D/actual-stage-first" > "$D/stage-readback-actual.log" 2>&1
