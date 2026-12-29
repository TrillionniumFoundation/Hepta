#!/bin/bash
# Pack the native v2 expansion and the v1 compiler into one syscall executable.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo "Usage: standalone.sh COMPILER BOOTSTRAP_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(cd -P -- "$3" && pwd)
mkdir "$dest/inputs"
cp -- "$1" "$dest/original"
cp -- "$here"/{standalone.sha256,cli_frame.hepta,adjust.hepta} "$dest/inputs/"
cp -- "$here"/../hia_function_author/{exec8.hia.inc,assemble.hepta} "$dest/inputs/"
cp -- "$2"/{assembly_v2_frontend,selfhost,core_json_cli_packer,source_build_bootstrap}.hepta "$dest/inputs/"
cd "$dest"
(cd inputs && sha256sum --check --strict --status standalone.sha256)
pin() {
    local hash
    hash=$(sha256sum < "$1")
    [[ ${hash%% *} == "$2" ]]
}
expected=6fad199ad6e0f7b7c0e1bc3cc893d4c6b04146bf83995b8cea0f0fa2feec9cd4
initial=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
observed=$(sha256sum < original)
[[ ${observed%% *} == "$initial" || ${observed%% *} == "$expected" ]]
chmod 500 original
run() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3"
}
builder=../original
for stage in first second third; do
    mkdir "$stage"
    cd "$stage"
    run "$builder" ../inputs/assemble.hepta compose
    run "$builder" ../inputs/source_build_bootstrap.hepta length
    run "$builder" ../inputs/cli_frame.hepta frame
    chmod 500 compose length frame
    cat ../inputs/exec8.hia.inc ../inputs/core_json_cli_packer.hepta > input
    run ./compose input packer.hepta
    run "$builder" packer.hepta packer
    chmod 500 packer
    run "$builder" ../inputs/selfhost.hepta core
    pin core b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
    run "$builder" ../inputs/assembly_v2_frontend.hepta frontend
    { printf L; cat frontend; } > input
    run ./length input record
    { printf '\000'; cat record core; } > input
    run ./frame input joined
    run ./packer joined hia-as-native
    pin hia-as-native "$expected"
    chmod 500 hia-as-native
    run ./hia-as-native ../inputs/adjust.hepta adjust.o
    pin adjust.o fdc125adbfd5f81de768a7399487f2ed8839e5f5d89e58058181b57d1f5d8db6
    run ./hia-as-native ../inputs/cli_frame.hepta rebuilt
    cmp frame rebuilt
    sha256sum compose length frame packer.hepta packer core frontend record joined hia-as-native adjust.o > products.sha256
    cd ..
    builder=../$stage/hia-as-native
done
cmp first/products.sha256 second/products.sha256
cmp first/products.sha256 third/products.sha256
cmp first/hia-as-native second/hia-as-native
cmp second/hia-as-native third/hia-as-native
cp -- third/hia-as-native .
sha256sum hia-as-native
