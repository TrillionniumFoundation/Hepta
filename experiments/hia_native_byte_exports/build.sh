#!/bin/bash
# Build from the pinned HIA seed. All instruction selection and ELF writing
# occur inside HIA executables, including the normalizer and each new compiler.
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
    timeout 60 "./$1" < "$2" > "$3" 2> log
    [[ ! -s log ]]
    check "$3" "$4"
    chmod 500 "$3"
}
install -m 500 "$seed" seed
check seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
cp "$root"/experiments/hia_wide_direct/{shim,wide}.hepta .
cp "$root"/examples/hia_bootstrap/assembly_v2_frontend.hepta .
check shim.hepta 07f3e90b90fbf65431038b109bf10eb24a9bee8a7e40a1a5ad1cbdbf20fab115
check wide.hepta 824353e704e0958f0202f07780858cfcf25e6f2e10d76a104cc44681658b9ace
check assembly_v2_frontend.hepta ef9a3980d0025299bddd42739472308ac8fea8a5c4cc0a233432a376d0bb09ad
check "$here/borrowed.patch" 2e16439c5009dea3cd98be4c1fc2ee90f2abaa144cd1893693940c76851c7db8
patch --batch --fuzz=0 -s -o borrowed.hepta wide.hepta < "$here/borrowed.patch"
check borrowed.hepta 14b8e96d47e2be84703f460194945c3b73bc4561f1c2dda6176085f70c08da01
sed '1s/ assembly_v2_frontend$/ selfhost_exec/' assembly_v2_frontend.hepta > expand.hepta
check expand.hepta fcda694d62698c58fffe6a8bfb569c5cf06d8aea4e1268368a1aa9fd985f935d
compile seed expand.hepta normalize 536ff972fee27596831d678fcd90d4426db32d55d837184224ad42e528ef80a7
compile seed shim.hepta shim 25a653359c875911ae311ac1d58ea08ba1acf3ffda9e1b0663b0d0aef17e44d6
compile shim wide.hepta wide 9febe86a9f15b947bffd0a7a0a758b2e9c748c0fe2a20f20a48b48cca33f5b18
pin=2864ba0653157041eacc3d438727f6cd20bb475b6a1777b62ceb077ee2282d12
compile wide borrowed.hepta b1 "$pin"
compile b1 borrowed.hepta b2 "$pin"
compile b2 borrowed.hepta b3 "$pin"
cmp b1 b2
cmp b2 b3
mkdir pending
install -m 500 normalize "$here/hia-byte-assemble" pending/
install -m 500 b3 pending/borrowed
mv -T pending bin
echo "Three compiler generations match"
