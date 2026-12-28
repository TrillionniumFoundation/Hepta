#!/bin/bash
# Run after the generation_replay/prepare.sh M0, M3 and installation gates.
set -euo pipefail
umask 077
root=$1
work=$2
python=$3
action=$4
expected=83d22844fffdc0e9b6ce58c4301088f15716b1e1
test "$(git -C "$root" rev-parse HEAD)" = "$expected"
test -z "$(git -C "$root" status --porcelain)"
cd "$root"
d=experiments/hia_compiler_modules_v9_generations
owner=(env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC /usr/bin/python3 -I -S -B)
core="$work/m3-core/installation-files/module-generation-core-manifest.json"
json="$work/m3-json-core/installation-files/module-generation-json-core-manifest.json"
file_digest() { sha256sum "$1" | cut -c1-64; }

build_component() {
  local stage=$1 kind=$2 manifest=$3 script=$4
  local output="$work/m3-$stage" pin rc
  pin=$(file_digest "$manifest")
  local args=("$d/$script" "--$kind-manifest" "$manifest" "--$kind-manifest-sha256" "$pin" --expected-head "$expected")
  rc=0
  "${owner[@]}" "${args[@]}" --interrupt-after-native --output "$output-interrupted" > "$output-interrupted.out" || rc=$?
  test "$rc" = 1
  test ! -e "$output-interrupted/installation-files"
  "${owner[@]}" - "$output-interrupted/installation-result.json" <<'PY'
import json
from pathlib import Path
import sys
r = json.loads(Path(sys.argv[1]).read_bytes())
if not (r["status"] == "HOLD" and r["reason"] == "CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED"
        and r["manifest_published"] is False and r["owner"]["returncode"] == -15
        and r["owner"]["cleanup"]["observed_echild"] and r["owner"]["cleanup"]["complete"]):
    raise ValueError("interruption was not fully observed")
PY
  "${owner[@]}" "${args[@]}" --output "$output" > "$output.out"
  test "$(file_digest "$manifest")" = "$pin"
}

case "$action" in
  build)
    build_component core module "$work/m3-install/installation-files/module-generation-manifest.json" build_core_profile.py
    printf 'Core %s\n' "$(file_digest "$core")"
    build_component json-core core "$core" build_json_core_profile.py
    printf 'JSON/Core %s\n' "$(file_digest "$json")"
    ;;
  controls)
    "${owner[@]}" "$d/run_core_controls.py" --manifest "$core" --manifest-sha256 "$(file_digest "$core")" \
      --expected-head "$expected" --output "$work/m3-core-controls"
    "${owner[@]}" "$d/run_json_core_controls.py" --manifest "$json" --manifest-sha256 "$(file_digest "$json")" \
      --expected-head "$expected" --output "$work/m3-json-core-controls"
    ;;
  worker)
    env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC "$python" -I -B "$d/run_json_core_worker_qualification.py" \
      --manifest "$json" --manifest-sha256 "$(file_digest "$json")" --output "$work/m3-json-core-worker" > "$work/worker.out"
    printf 'Worker %s\n' "$(file_digest "$work/m3-json-core-worker/report.json")"
    ;;
  *) exit 2 ;;
esac
test -z "$(git -C "$root" status --porcelain)"
