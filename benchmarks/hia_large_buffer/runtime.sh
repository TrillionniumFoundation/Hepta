#!/usr/bin/env bash
# Explicit, isolated loopback development gate. Never use a preexisting service.
set -euo pipefail
umask 077
ulimit -c 0
if test "$#" != 6 || test "$6" != --private-loopback; then
    echo 'usage: bash runtime.sh HEPTA_CHECKOUT RUNTIME_CHECKOUT PYTHON MODULES NEW_OUT --private-loopback' >&2
    exit 2
fi
root=$(realpath "$1")
rt=$(realpath "$2")
py="$3"
l=$(realpath "$4")
dir=$(realpath -m "$5")
scripts=$(cd "$(dirname "$0")" && pwd -P)
test -x "$py" && test "${py:0:1}" = /
test "$(id -u)" != 0
for tree in "$root" "$rt" "$l"; do case "$dir/" in "$tree/"*) exit 2;; esac; done
test "$(git -C "$root" rev-parse HEAD)" = 8fe14b8a3b27d7c304fea0ba8533b61c44a50f12
test "$(git -C "$rt" rev-parse HEAD)" = 09a1ec15001c5caf8fa30eefa3f2f305df301736
test -z "$(git -C "$rt" status --porcelain)"
test -z "$(git -C "$root" status --porcelain)"
mkdir -m700 "$dir"
(cd "$rt"; cargo build --offline --locked --release -j 4 --target-dir "$dir/target")
bin="$dir/target/release/hepta-runtime"
cd "$root"
m="$l/stg-json_core/installation-files/module-generation-json-core-manifest.json"
w="$l/stg-json_core-worker"
pin=$(sha256sum "$m" | cut -d' ' -f1)
word=6af2c2c76e9db504a7545068e84e25592cd984ecfae55b0e587cd79c00503b99
full=ea25798de3ca510197e146dc7a6ab857a4f51fdf9078c6c36fe0cfb34c75eff0
printf '%s  %s\n' "$word" "$w/candidate.o" "$full" "$w/complete-compiler.o" | sha256sum --check --status
"$py" -IB experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py \
    --runtime "$bin" --runtime-source "$rt" --hepta "$root" --manifest "$m" \
    --expected-runtime-source 09a1ec15001c5caf8fa30eefa3f2f305df301736 \
    --expected-hepta-source 8fe14b8a3b27d7c304fea0ba8533b61c44a50f12 --expected-manifest-sha256 "$pin" \
    --expected-word-object-sha256 "$word" --expected-word-object-bytes 7496 \
    --expected-complete-object-sha256 "$full" --expected-complete-object-bytes 632144 \
    --worker-profile module-built-classic-v9-generational-native-json-core-object-development-v1 \
    --environment-profile private-local-ssh-v1 --allow-private-local-sshd \
    --private-local-root "$dir" --output "$dir/gate"
"$py" -IB "$scripts/runtime_summary.py" "$dir/gate" > "$dir/runtime7.json"
"$py" -IB - "$scripts" "$dir/runtime7.json" "$pin" <<'PY'
from pathlib import Path
from hashlib import sha256
import sys,json
sys.path.insert(0, sys.argv[1])
from check import check_runtime, PIN
row = json.loads(Path(sys.argv[2]).read_bytes())
if row["manifest_sha256"] != sys.argv[3]:
    raise ValueError("manifest")
check_runtime(row, PIN, sha256(Path("docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()).hexdigest())
print("155 calls, 32 jobs, three controller sessions, no generated object execution")
PY
test -z "$(git -C "$root" status --porcelain)"
test -z "$(git -C "$rt" status --porcelain)"
