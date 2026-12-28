#!/bin/bash
# Reconstruct the pinned v95 Store engine and all four module bundles.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
previous=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
here=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
[[ "$out/" != "$root/"* && "$out/" != "$previous/"* && "$out/" != "$here/"* ]] || exit 2
mkdir -m 700 -- "$out"
cd "$out"
mkdir -m 700 sources flat images commands modules
check() {
    local h
    h=$(sha256sum < "$1")
    [[ ${h%% *} == "$2" ]] || { echo "mismatch $1" >&2; exit 1; }
}
run() {
    timeout 20 "$1" 2>diagnostic
    [[ ! -s diagnostic ]]
}
tool() {
    install -m 500 -- "$previous/$2" "$1"
    check "$1" "$3"
}
tool seed service/bootstrap/private/g3/compiler 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
tool direct service/direct/bounded3 f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501
tool add_header control/native/frame e27c5ceb5b821f94a1db4e43282db08d5dc94817bdc92aca33a1d93b7aed30a2
tool transport service/products/transport.bin 2d7328d87ab7aedc4d8c915d5f716dc9fe882df295a8cc781595206ad2e9cb88
tool hash service/products/hash.cmd 3dd9b57001c65e9ba55489bb5b14678e752ea48dafd01450c67d5786985f3d68
cp "$root/examples/hia_bootstrap/agent_store_compiler_v95.hepta" v95.hepta
check v95.hepta 4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359
{ printf P; cat v95.hepta; } | run ./add_header > entry.hepta
check entry.hepta a738e64f67ed0b561f3d0dbd1157e9e7827ed4d6fa514936aa957911f59caad5
last=./seed
for k in 0 1 2 3; do
    run "$last" <v95.hepta >"g$k.flat"
    run "$last" <entry.hepta >"g$k"
    if [[ $k == 0 ]]; then
        check g0 f673555037c17601fa7c5e8e13829271c55580cfbcd782a2decfe3dd1767166e
        check g0.flat 28a0a52c4ed590394602d75ab745dce0b778ee16b67d791f3ffdb040b591c213
    else
        check "g$k" e302968ba573e5f4e7e04a18e90881b0af0dcb40076f5300f131dc676db63255
        check "g$k.flat" acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9
    fi
    tail -c "$(stat -c %s "g$k.flat")" "g$k" | cmp - "g$k.flat"
    chmod 500 "g$k"
    last="./g$k"
done
cmp g1 g2
cmp g2 g3
echo "PASS source v95 G0 and three identical successors"
cp "$here"/{store_frame.hepta,store_filter.hepta,inputs.sha256,modules.list,units.list} .
check store_filter.hepta 707b5bd2b579eebe84dca6ff43f8bf3f32857f10a5e1993cf7558a38ffbe3953
check store_frame.hepta 448d5502591103cb20bc8b8adad4e616bf3ce45d848e3b6e8895fa95da7a812f
check inputs.sha256 dbd8954c1226dcce934764323a22051ebc5dbee2fb7d28142908d3a28ffaa44b
check modules.list 61774b676c1749dd0f4b64ea9c45b3eee3dc991504be7173ca0d886e4712d5e0
check units.list 8e9325b6cdf5ece01d9d32966fb9477d1bcd6806ea0c8f5292b576022ed94535
src="$root/examples/hia_bootstrap/agent_store"
check "$src/build-plan.json" 1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d
while read -r pin name; do
    cp "$src/$name" sources/
    check "sources/$name" "$pin"
done <inputs.sha256
run ./direct <store_filter.hepta >filter
run ./direct <store_frame.hepta >frame
check filter 3ee9a1c77d46e01b4145bf43be0f7b019c44153638629e91eee86aa6d4c0b518
check frame 27fbb5dfbc46fbe3913e0bdfff95f9812d6f3c7bbb87df53fb7c878dbacac1f9
chmod 500 filter frame
bind() {
    run ./g3 <"sources/$1.hepta" >"flat/$1"
    check "flat/$1" "$2"
    run ./transport <"flat/$1" >transport.in
    run ./filter <transport.in >"commands/$1"
    check "commands/$1" "$3"
    chmod 500 "commands/$1"
}
bind word_filter 76246c0965ad1bdf58e94b598f187a9b969405f1cf1788e297ed2067856197e5 b0b43893fe98aeee0eec6bedb7d08a8519bd322367513f9eac9266fba571dfb4
bind bundle_packer ff3bcb5b52a8cf6154d3a337bfec041c2e863e2f2c7683906b989b6d72b0714c 2fcd015b21c3e09bb48647879dcfd8ec261ff25aa3137e9797f5b14a079469fc
bind packer a85e21632d1d9c1d8b08e36d6bfa1f10e9b7d7bc1d4f00b1342a9f044b0e8f19 3abf9c8acaaf285a0d0edea1e662d68944aa052ab2f29bc94f627c66208920b6
while read -r tag key file raw packet fixed; do
    run ./g3 <"sources/$file" >"flat/$key"
    check "flat/$key" "$raw"
    { printf %s "$tag"; cat "flat/$key"; } | run ./frame >wire
    check wire "$packet"
    run ./commands/word_filter <wire >"images/$key"
    check "images/$key" "$fixed"
done <units.list
echo "PASS 25 original raw images, frames and word-filter results"
printf M > manifest-input
while read -r -a row; do
    role=${row[0]}
    dest="modules/module-$role.bin"
    {
        printf %s "$role"
        for name in "${row[@]:2}"; do cat "images/$name"; done
    } | run ./frame >wire
    run ./commands/bundle_packer <wire >"$dest"
    check "$dest" "${row[1]}"
    chmod 400 "$dest"
    printf '%08d' "$(stat -c %s "$dest")" >>manifest-input
    run ./hash <"$dest" >>manifest-input
done <modules.list
run ./frame <manifest-input >manifest
check manifest a00f1884a8359a71faf8adc2e85f0319076bbb1ca9338649562516d34c04e020
{ printf R; cat images/loader images/owner manifest images/JSON_hub; } | run ./frame >wire
run ./commands/packer <wire >hia-agent-store
check hia-agent-store 133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e
chmod 500 hia-agent-store
sha256sum modules/*.bin manifest hia-agent-store
echo HIA_STORE_ROOT_PASS
