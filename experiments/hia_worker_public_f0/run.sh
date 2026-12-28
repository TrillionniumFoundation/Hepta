#!/bin/bash
# One trusted Linux host. ROOT and WORK are existing absolute paths.
set -euo pipefail
umask 077
root=$1
work=$2
pin=$3
cold=$4
cold_pin=$5
python=$6
out=$7
d=$(cd "$(dirname "$0")" && pwd -P)
manifest="$work/m3-json-core/installation-files/module-generation-json-core-manifest.json"
test "$(sha256sum "$manifest" | cut -c1-64)" = "$pin"
test "$(sha256sum "$cold" | cut -c1-64)" = "$cold_pin"
mkdir -m700 "$out"
py=(env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC "$python" -I -B)
worker=("${py[@]}" "$d/worker.py" --checkout "$root" --manifest-sha256 "$pin")
"${worker[@]}" --describe > "$out/describe.json"
/usr/bin/python3 -I -S -B -c 'import json,sys;print(json.dumps(json.load(sys.stdin)["request"]))' \
  < "$out/describe.json" > "$out/request.json"
for i in first second; do
    mkdir -m700 "$out/$i"
    "${worker[@]}" --manifest "$manifest" --allow-public-f0-object --request-json-stdin \
      --work "$out/$i/evidence" --output "$out/$i/accepted.o" \
      < "$out/request.json" > "$out/$i/report.json"
done
cmp "$out/first/accepted.o" "$out/second/accepted.o"
cmp "$out/first/report.json" "$out/second/report.json"
# Dedicated, operator-selected fixture test outside the one-request worker.
"${py[@]}" "$d/qualify.py" --checkout "$root" --work "$work" --manifest-sha256 "$pin" \
  --cold "$cold" --cold-sha256 "$cold_pin" --first "$out/first" --second "$out/second" \
  --output "$out/test" --approve-compiler-selftest
