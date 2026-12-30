#!/bin/bash
# Reconstruct all six commands from one trusted executable HIA compiler.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
umask 077
[[ $# == 3 ]] || exit 64
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
[[ "$out/" != "$root/"* && "$out/" != "$here/"* ]] || exit 64
mkdir -m 700 -- "$out"
cd "$out"
check() {
    local sum
    sum=$(sha256sum < "$1")
    [[ ${sum%% *} == "$2" ]] || { echo "wrong digest for $1" >&2; exit 1; }
}
compile() {
    timeout 60 env -i LC_ALL=C PATH='' "./$1" < "$2.hepta" > "$3" 2> log
    [[ ! -s log ]]
    check "$3" "$4"
    chmod 500 "$3"
}
install -m 500 "$seed" compiler
cp "$root"/experiments/hia_wide_direct/{shim,wide}.hepta .
cp "$root"/examples/hia_bootstrap/{assembly_v2_frontend,assembly_core_frontend,core_json_frontend,core_admission}.hepta .
cp "$here/../hia_v6_native_bridge/gate.hepta.inc" .
cp "$here/unified.patch" .
sha256sum --check --strict --quiet "$here/inputs.sha256"
patch --batch --fuzz=0 -s -o unified.hepta wide.hepta < unified.patch
check unified.hepta 029958a6afaca20f893c6c0909f35704e305c47de9b135f1c1ba514fbe57e02c
sed '1s/ assembly_v2_frontend$/ selfhost_exec/' assembly_v2_frontend.hepta > normalize.hepta
sed '1s/ assembly_core_frontend$/ selfhost_exec/' assembly_core_frontend.hepta > frontend.hepta
sed '1s/ core_admission$/ selfhost_exec/' core_admission.hepta > admit.hepta
{
    cat gate.hepta.inc
    sed -e '1d' -e 's/^fn f0(/fn f76(/' core_admission.hepta
} > gate.hepta
# Specialize the HIA renderer to ELF output, 16384 nodes, depth 128.
sed -e '1s/ core_json_frontend$/ selfhost_exec/' \
    -e '23c\  v28:u64 = const() {"value":1}' \
    -e '25c\  v30:u64 = const() {"value":16384}' \
    -e '28c\  v33:u64 = const() {"value":128}' \
    core_json_frontend.hepta > render.hepta
sha256sum --check --strict --quiet "$here/../hia_v6_native_bridge/programs.sha256"
check render.hepta bf3d55accd87f072a82dd99674b296153f2925c1db12444f75effa8bd5164be4
check normalize.hepta fcda694d62698c58fffe6a8bfb569c5cf06d8aea4e1268368a1aa9fd985f935d
compile compiler shim shim 25a653359c875911ae311ac1d58ea08ba1acf3ffda9e1b0663b0d0aef17e44d6
compile shim wide wide 9febe86a9f15b947bffd0a7a0a758b2e9c748c0fe2a20f20a48b48cca33f5b18
pin=0e3f31e8fd4438928014c99f3427cc8d69efe61dd53d375ce43ccf381c235491
compile wide unified b1 "$pin"
compile b1 unified b2 "$pin"
compile b2 unified emit "$pin"
cmp b1 b2
cmp b2 emit
while read -r digest name; do
    if [[ $name != emit ]]; then
        compile compiler "$name" "$name" "$digest"
    fi
done < "$here/commands.sha256"
mkdir pending
install -m 500 normalize frontend gate admit render emit "$here/hia-x64" pending/
install -m 400 "$here/commands.sha256" pending/
(cd pending && sha256sum --check --strict --quiet commands.sha256)
mv -T pending bin
echo "HIA native x86-64 ready"
