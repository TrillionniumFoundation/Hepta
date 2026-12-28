#!/bin/bash
# Build a private compatibility release from the v95 sources and direct Store build.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
old=$(realpath -e -- "$1")
base=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
here=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
[[ "$out/" != "$old/"* && "$out/" != "$base/"* && "$out/" != "$here/"* ]] || exit 2
mkdir -m 700 -- "$out"
cd "$out"
mkdir -m 700 sources flat programs stage store request
check() {
    local h
    h=$(sha256sum < "$1")
    [[ ${h%% *} == "$2" ]] || { echo "mismatch $1" >&2; exit 1; }
}
run() {
    timeout 20 "$1" 2>diagnostic
    [[ ! -s diagnostic ]]
}
cp "$here"/{inputs.sha256,units.list,artifact_frame.hepta,helper.hepta} .
cp "$base/engine"/{direct,g3,g3.flat,hash,transport} .
cp "$base/companions"/{packer_filter,adapter_filter,link_filter} .
sha256sum --quiet -c - <<'PINS'
61603d583ecaac11947df66b6412c7cbb0cd2cb49d74e8b944c52b4fe8019b36  inputs.sha256
de2a0486913930a3eb96613239aac46a8763ca12286ca2f56a857e8b43d6a731  units.list
2eeaf22da47c1a1cd0a7ced340c1d51637d175c867ba9085a5cf04ab944c9cf8  artifact_frame.hepta
1e6d6603a9babb4036e63ad795ce5c57ca28b941bb922747774a828344b9a39c  helper.hepta
f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501  direct
e302968ba573e5f4e7e04a18e90881b0af0dcb40076f5300f131dc676db63255  g3
acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9  g3.flat
3dd9b57001c65e9ba55489bb5b14678e752ea48dafd01450c67d5786985f3d68  hash
2d7328d87ab7aedc4d8c915d5f716dc9fe882df295a8cc781595206ad2e9cb88  transport
42d9a6fe09d299b0867d535bbc02eb95829568eb80da02657c18f5bfa123813c  packer_filter
f14d00b4f33090bb0bc9418b519d5b577f4327673ff32f972466e6a44835ddab  adapter_filter
67dc480c72fe6241912e7d3a0add0dcf8b61fb9014183eb63ce8eef8603b2f2e  link_filter
PINS
while read -r h path; do
    cp "$old/$path" sources/
    check "sources/${path##*/}" "$h"
done <inputs.sha256
run ./direct <artifact_frame.hepta >frame
run ./direct <helper.hepta >manifest
check frame 0b892e6d3ba0aca0923369b32cefd3940ad47bd0deef32a82e5be71fdea0ad24
check manifest 0f17ef93fa401e65a6258f4879625c68cdc64d8ab0049f76171ef5e3746cfe62
chmod 500 frame manifest
while read -r name file size sha; do
    run ./g3 <"sources/$file" >"flat/$name"
    check "flat/$name" "$sha"
    [[ $(stat -c %s "flat/$name") == "$size" ]]
done <units.list
wrap() {
    run ./transport <"flat/$1" | run "./$2_filter" >"programs/$1"
    check "programs/$1" "$3"
    chmod 500 "programs/$1"
}
wrap publish packer 9f820d9c7c482174995ab3950ea5dedf8b1c3f0e9cb0d56c1410147cb23c9a0c
wrap embed packer 97e439350f74a8faf570e6debd505da66e1bb832d34d6104787d6361f6e99948
wrap adapters adapter 63fef00f83b0a746dd8d1257785463540bd782f2b11ba3273180d26d3720d7a5
wrap link link 720f7dc431a974efb7b0407e8deef9ab8cf69d956b0b8f6de613d7505edc88f7
{ printf P;cat flat/policy flat/sha; } | run ./frame >publisher.in
check publisher.in 0ef7868ae00966c418dc1a658a8abe3ad250d31ad3d452515a3befd50116ff5d
run ./programs/publish <publisher.in >hia-artifact
check hia-artifact 0f67fba2c451059ede716a5e0a9293498e81aabc0a8813abf7060d7328dbe656
for i in 2 3; do
    printf %s "$i" | run ./frame | run ./programs/adapters >"adapter$i"
done
check adapter2 6948a8023786149efd675d79b06db9d852d0b5369fa99e4fc8f77fe9ae7ef0a1
check adapter3 717a2fe71e9f457e5a39dc6d98ddfe155436546b4635c1de22e4cd2e6a0998d0
{ printf S;cat adapter2; } | run ./frame >start.o
{ printf T;cat adapter3; } | run ./frame >read.o
check start.o e5efc03f776727ddccad6280bf3e41aa9759ad17efe2cb0aa1e55704e8938f02
check read.o 548643de107354e84de8ed78351c64a9692865df8c33ffb9b477d8bf8ecfc060
{ printf E;cat flat/capture; } | run ./frame >embed.in
check embed.in 16168b873c206ba23d5992c1dcd11aaace9200c0100c8415af1f9c58c4fda078
run ./programs/embed <embed.in >component.o
check component.o 0f92adbbef47e3b315a7b83e48538c13cd2c54fe1ad9f501982cb57bd72e6dff
{ printf L;cat start.o read.o component.o; } | run ./frame >link.in
check link.in 31cd3a60a79ac36c772b452a076a1f3ed11fb42e7f218a339d2ea7d9afb4562c
run ./programs/link <link.in >hia-agent-artifact-capture
check hia-agent-artifact-capture bc9587f45ded0f2b0a61acd594b30934409feac669413145d5b0f7b386bac3f0
install -m 400 flat/request request/worker-request.image.bin
for f in g3.flat request/worker-request.image.bin sources/worker_request.hepta; do
    run ./hash <"$f"
done >pins
check pins 7c7e933239b62e2ad3285220c9a7b3a5700a5a935f1abf602b019b913fefb4c4
run ./manifest <pins >request/manifest.json
check request/manifest.json 4a2b53cad3ad43ddc5c28b34bb7e93099b291dc52da2ca84ba7140ff411ecd28
chmod 400 request/manifest.json
prior=d5d1189a24cec04503e75072472a9c4c9ab6c1f6fc0323f23572994c24b5f59f
service="$base/base/service/releases/3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d"
pack="$base/base/control/native/store/hia-directory-package-build"
timeout 20 "$service/hia-select" verify "$base/store" 1 "$prior" <"$base/package" | cmp - "$base/verified.json"
cp -a "$base/store/$prior/." stage/
chmod 700 stage
install -m 500 hia-artifact hia-agent-artifact-capture stage/
pkg=9029492b82f6edc177804ca1dcbb729f9b887dec8caa7505be0a8900efb139a8
timeout 20 "$pack" "$out/stage" >package 2>digest
check package "$pkg"
printf '%s\n' "$pkg" | cmp - digest
timeout 20 "$service/hia-release" install "$out/store" "$pkg" <package >installed.json
timeout 20 "$service/hia-select" activate "$out/store" 0 - "$pkg" <package >activated.json
timeout 20 "$service/hia-select" verify "$out/store" 1 "$pkg" <package >verified.json
timeout 20 "$pack" "$out/store/$pkg" >again 2>confirmation
cmp package again
cmp digest confirmation
sha256sum package request/* installed.json activated.json verified.json stage/*
echo HIA_ARTIFACT_RELEASE_PASS
