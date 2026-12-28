#!/bin/bash
# The historical typed host uses a different source at role 54.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 4 && $1 == /* && $2 == /* && $3 == /* && $4 == /* ]] || exit 2
host=$(realpath -e -- "$1")
root=$(realpath -e -- "$2")
out=$(realpath -m -- "$4")
[[ "$out/" != "$host/"* && "$out/" != "$root/"* ]] || exit 2
mkdir -m700 -- "$out"
cd "$out"
check() {
    printf '%s  %s\n' "$2" "$1" | sha256sum -c --strict --quiet -
}
run() {
    timeout 20 "./$1" 2>"$1.err"
    [[ ! -s "$1.err" ]]
}
install -m500 -- "$3" seed
check seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
cp "$host/examples/hia_bootstrap/worker_request.hepta" .
check worker_request.hepta e418b275005ab2a48a582c1ef3d67d31cefad32d41317ba0e675923442482af4
cp "$root/examples/hia_bootstrap/"{selfhost,candidate_build,runtime_digest}.hepta .
check selfhost.hepta 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35
check candidate_build.hepta afa755b00a2d28a5c7c3433676be93441cbafd2016d56d61d5edbb5451d04643
check runtime_digest.hepta e9dd3180da516d02bfa73b606464feea2f2e9697055f2916e82cd2dc87707856
run seed < runtime_digest.hepta > digest
run seed < candidate_build.hepta > command
run seed < selfhost.hepta > flat
run seed < worker_request.hepta > worker-request.image.bin
check digest 689d39e74566f2bf369f71120f26639c8988674c96c890b9ece894fcd0fc340b
check command 040dbfef40e248579d914ddd3abb5443abe0f223ec36f045fd71ee7d72450abb
check flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
check worker-request.image.bin 8b5bfa9c4a7a2e2dbe1ee66adab7a16484a62d33387bb5d146316992d91dfcc2
chmod 500 digest command
printf 'M\066' > request
for item in flat worker-request.image.bin worker_request.hepta; do
    run digest < "$item" >> request
done
run command < request > manifest.json
check manifest.json d3c6e2cd00f19f2fb1905ba6e6d4bab181f7f9ecef1d1054d0ae93873d02e456
