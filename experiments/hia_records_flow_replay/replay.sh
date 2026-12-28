#!/usr/bin/env bash
# Run the original schedule with independently rebuilt native controls.
set -euo pipefail
umask 077
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd -P)
experiments=$(dirname "$here")
base=$(realpath -e "$1")
mkdir -m 700 "$2"
cd "$2"
out=$PWD
mkdir tmp seed tight tight/build-0 isolated
export TMPDIR="$PWD/tmp"
test "$(git --no-replace-objects -C "$base" rev-parse HEAD)" = d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9
test "$(git --no-replace-objects -C "$base" rev-parse HEAD^{tree})" = 0d12ea4ccf46c7c3034001ca0c506814333580db
test -z "$(git --no-replace-objects -C "$base" status --porcelain)"

check_file() {
    printf '%s  %s\n' "$2" "$1" | sha256sum --check --strict --quiet -
}

python3 -I -S -B "$here/prepare.py" private
# Materialize just the fixed command needed by this study.
python3 -I -B - "$base" "$out/seed" <<'PY'
from pathlib import Path
import runpy
import sys
root, work = map(Path, sys.argv[1:])
q = runpy.run_path(str(root/"tools/qualify_hia_selfhost.py"))
source = q["SOURCE"].read_bytes()
image, _ = q["build_seed"](work, source)
for name in ("B1", "B2", "B3"):
    image, _ = q["compile_stage"](work, name, image, source,
                                  image_format="seed-shared" if name == "B1" else "flat-x86-64")
cli = source.replace(b" selfhost\n", b" selfhost_exec\n", 1)
command, _ = q["compile_stage"](work, "CLI", image, cli)
(work/"compiler").write_bytes(command.read_bytes())
(work/"compiler").chmod(0o500)
PY
check_file seed/compiler 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
echo "Seed rebuilt"

study="$experiments/hia_records_tight"
cp "$study/report.json" tight/
cp "$study/short.hepta" tight/build-0/lanes_short.hepta
cp -R "$base/hepta" "$base/tools" isolated/
mkdir -p isolated/examples/hia_bootstrap
(
    cd isolated
    git apply "$experiments/hia_records_borrow/borrow.patch"
    python3 -I -S -B "$study/emit.py" "$PWD" lanes
    python3 -I -S -B tools/generate_hia_selfhost.py > ../generate.json
)
program=isolated/examples/hia_bootstrap/selfhost.hepta
check_file "$program" ad3ef42f13e3683cc8155a7f990036e926ea72077e728229fde1aaa9deffb783
sed '1s/ selfhost$/ selfhost_exec/' "$program" > lanes.hepta
driver=seed/compiler
for n in 0 1 2; do
    timeout 30 "$driver" < lanes.hepta > "tight/build-0/lanes-$n"
    driver="tight/build-0/lanes-$n"
    chmod 500 "$driver"
done
cmp tight/build-0/lanes-1 tight/build-0/lanes-2
check_file "$driver" 4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d
echo "Candidate rebuilt"

compare="$experiments/hia_record_compare"
python3 -I -B private/build.py --root "$base" --compare "$compare" --tight "$PWD/tight" \
    --seed "$PWD/seed/compiler" --work "$PWD/bin"
python3 -I -B private/flow.py --root "$base" --compare "$compare" --tools "$PWD/bin" \
    --output "$PWD/runs" --cpus "$3" "$4"
python3 -I -S -B private/analyze_flow.py --records "$PWD/runs" --build "$PWD/bin/build.json" \
    --experiments "$base/experiments" > summary.json
sha256sum bin/build.json runs/flow* summary.json
