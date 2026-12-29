#!/bin/bash
# Arguments are clean current and compatibility trees, a retained M3 run,
# the independently selected current commit, and a new private output path.
set -euo pipefail
umask 077
unset PYTHONHOME PYTHONPATH PYTHONOPTIMIZE
[[ $# == 5 && $4 =~ ^[a-f0-9]{40}$ ]] || exit 2
here=$(dirname "$(realpath -e "${BASH_SOURCE[0]}")")
s=$(realpath -e "$1")
old=$(realpath -e "$2")
m=$(realpath -e "$3")
rev=$4
w=$(realpath -m "$5")
for path in "$s" "$old" "$m" "$here"; do [[ "$w/" != "$path/"* ]] || exit 2; done
check_inputs() {
    test "$(git -C "$s" rev-parse HEAD)" = "$rev"
    test "$(git -C "$old" rev-parse HEAD)" = 27549d17f7603646caacb91298291e1c3ff8c7e7
    test -z "$(git -C "$s" status --porcelain)"
    test -z "$(git -C "$old" status --porcelain)"
}
check_inputs
(cd "$old"; sha256sum --quiet -c "$s/experiments/hia_direct_artifacts/inputs.sha256")
python3 -IB - "$m" "$rev" <<'PY'
from pathlib import Path
from hashlib import sha256
import fcntl, json, sys
import jsonschema, z3
from sqlite3 import sqlite_version
p = Path(sys.argv[1])
a = json.loads((p / 'rebuilt/report.json').read_bytes())
c = p / 'chain/chain.json'
seed = p / 'rebuilt/native/compiler-3'
if not (fcntl.F_SEAL_SEAL and a['status'] == 'M3_TO_PRIVATE_AGENT_PASS'
        and a['head'] == sys.argv[2] and a['active_service_changed'] is False
        and sha256(c.read_bytes()).hexdigest() == a['chain_sha256']
        and not seed.is_symlink() and sha256(seed.read_bytes()).hexdigest() ==
        a['files']['compiler-3'] == '763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60'):
    raise SystemExit('M3 configuration differs')
print(sys.version, sqlite_version, z3.get_version())
PY
seed=$m/rebuilt/native/compiler-3
cold=$m/chain/cold.json
q=$s/experiments/hia_store_current
o=$s/experiments/hia_owner_transition
mkdir -m700 "$w"
cd "$w"
mkdir tmp stage results
export TMPDIR=$w/tmp
trace=(strace -f -qq -s 1024 -e trace=execve,execveat,connect)
"${trace[@]}" -o processes.log /bin/bash "$s/experiments/hia_direct_companions/install.sh" "$s" "$seed" "$w/cold" > cold.log 2>err
"${trace[@]}" -o compat.log /bin/bash "$s/experiments/hia_direct_artifacts/build.sh" "$old" "$w/cold" "$w/legacy" > legacy.log 2>legacy.err
"${trace[@]}" -o codec.log /bin/bash "$q/codec.sh" "$old" "$w/legacy" "$w/codec" > transport.log 2>transport.err
python3 -IB "$here/project.py" "$w" "$m" > results/trace.json
cp transport.log results/codec.log
cd stage
cp "$q"/{products,fixture,controls,worker}.py "$q"/compose.sh .
# Adapt only the check for the current source revision in the two drivers.
for driver in compose.sh fixture.py; do
    test "$(grep -oc c3c44092470b22cca50bf97e709bd76947d97232 "$driver")" = 1
    sed -i "s/c3c44092470b22cca50bf97e709bd76947d97232/$rev/" "$driver"
done
bash compose.sh "$s" "$seed" "$cold" "$w/products" > "$w/compose.log"
python3 -IB products.py "$s" "$cold" "$w/products" > "$w/results/products.json"
args=("$s" "$old" "$w/legacy" "$w/codec")
bundle=$w/products/artifact-bundle.json
pin=$(sha256sum "$bundle" | cut -c1-64)
python3 -IB fixture.py "${args[@]}" "$w/agent" > "$w/results/suite.log" &
agent=$!
python3 -IB controls.py "${args[@]}" "$w/ctrl" > "$w/results/controls.json" &
controls=$!
python3 -IB worker.py sqlite "${args[@]}" "$w/trials" "$bundle" "$pin" > sqlite.log &
sqlite=$!
python3 -IB worker.py store "${args[@]}" "$w/trials" "$bundle" "$pin" > store.log &
store=$!
rc=0
for pid in "$agent" "$controls" "$sqlite" "$store"; do wait "$pid" || rc=1; done
test "$rc" = 0
for name in store sqlite; do cp "$w/trials/$name/result.json" "$w/results/$name.json"; done
python3 -IB "$o/prepare.py" "$w/owners"
cd "$w/owners"
cmp fixture.py "$q/fixture.py"
cp "$w/stage/fixture.py" .
timeout 20 "$w/legacy/direct" <gate.hepta >gate
chmod 500 gate
test "$(sha256sum gate |cut -c1-64)" = 98c87c551dd9fef240c7539383924beafbca2fc03b2ea865b803ec1edbe58e43
export TMPDIR=$PWD
python3 -IB vectors.py > "$w/results/vectors.json"
cmp "$w/results/vectors.json" "$o/vectors.json"
python3 -IB rollback.py "${args[@]}" "$PWD/rollback" > "$w/results/rollback.json"
cmp "$w/results/rollback.json" "$o/rollback.json"
python3 -IB test.py "${args[@]}" "$PWD/cases" > "$PWD/suite.log"
python3 -IB "$here/redact.py" result.json > "$w/results/owners.json"
check_inputs
echo "Private replay finished for $rev"
