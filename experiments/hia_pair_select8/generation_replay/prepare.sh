#!/bin/bash
set -euo pipefail
umask 077
root=$1; head=$2; cold=$3; pin=$4; lab=$5
test "$(git -C "$root" rev-parse HEAD)" = "$head"
test -z "$(git -C "$root" status --porcelain)"
file_digest() { sha256sum "$1" | cut -c1-64; }
test "$(file_digest "$cold")" = "$pin"
mkdir "$lab"
cd "$root"
py=(/usr/bin/python3 -I -S -B)
gen=experiments/hia_compiler_modules_v9_generations
env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC "${py[@]}" experiments/hia_compiler_modules_v9_worker/build.py --root "$root" --expected-head "$head" --cold "$cold" --output "$lab/m3-m0" > "$lab/0.out"
manifest="$lab/m3-m0/installation-files/module-manifest.json"
module=(--module-manifest "$manifest" --module-manifest-sha256 "$(file_digest "$manifest")")
printf 'M0 %s\n' "$(file_digest "$manifest")"
env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC "${py[@]}" "$gen/run.py" --baseline-root "$root" --expected-baseline-head "$head" "${module[@]}" --output "$lab/m3-gen" > "$lab/1.out"
inputs=$(file_digest "$lab/m3-gen/inputs.json")
result=$(file_digest "$lab/m3-gen/result.json")
printf 'M0-M3 %s %s\n' "$inputs" "$result"
install=(env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC "${py[@]}" "$gen/build_installation.py" --generation-root "$lab/m3-gen" --expected-generation-inputs-sha256 "$inputs" --expected-generation-result-sha256 "$result" "${module[@]}" --expected-head "$head")
rc=0
"${install[@]}" --output "$lab/m3-install-interrupted" --interrupt-after-native > "$lab/2.out" || rc=$?
test "$rc" = 1
test ! -e "$lab/m3-install-interrupted/installation-files"
"${py[@]}" - "$lab/m3-install-interrupted/installation-result.json" <<'PY'
import json,sys
t=json.load(open(sys.argv[1]))
assert t['status']=='HOLD' and t['reason']=='CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED', t
assert t['owner']['cleanup']['observed_echild'] and t['owner']['cleanup']['complete']
PY
"${install[@]}" --output "$lab/m3-install" > "$lab/3.out"
printf 'M3 installed %s\n' "$(file_digest "$lab/m3-install/installation-files/module-generation-manifest.json")"
test "$(file_digest "$cold")" = "$pin"
