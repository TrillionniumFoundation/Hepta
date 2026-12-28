#!/bin/bash
# Standalone application packaging from a reviewed HIA compilation.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
inputs=$(realpath -e -- "$2")
work=$(realpath -m -- "$3")
[[ "$work/" != "$root/"* && "$work/" != "$here/"* && "$work/" != "$inputs/"* ]] || exit 2
mkdir -m 700 -- "$work"
cd -- "$work"
check() {
    local sum
    sum=$(sha256sum < "$1")
    [[ ${sum%% *} == "$2" ]] || { echo "digest mismatch $1" >&2; exit 1; }
}
call() {
    timeout 20 "./$1" < "$2" > "$3" 2> diagnostic || {
        echo "failed $1 $2" >&2; exit 1;
    }
    [[ ! -s diagnostic && -s "$3" ]]
}
reject() {
    local rc=0
    timeout 20 "./$1" < "$2" > rejected 2> diagnostic || rc=$?
    [[ $rc == 2 && ! -s diagnostic && ! -s rejected ]] || {
        echo "unexpected response $1 $2 status $rc" >&2; exit 1;
    }
}
cp -- "$here"/{*.hepta,groups.list,sources.sha256,inputs.sha256,built.sha256,originals.sha256} .
cp -- "$inputs"/{bounded3,native.list} "$root/examples/hia_bootstrap/sha256.hepta" .
check bounded3 f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501
check native.list f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0
check sha256.hepta 93e97ac37f91fea4e0fa927f1af3b197bff31fb5f8edd2bfd4e70566fdc23c80
check groups.list 83522589214b2cdf6f40cddd35e08ba6334528606b0831f3ccb4402fe1caeb75
check sources.sha256 585f01b6f6d89fe081837eedf5dbf89db0da2062ff1a069cf38e5b3cbe26b273
check originals.sha256 767cdec8a49a12fb763539e2bd587b93ce6314f6637fc41bd183c039510b6c93
check inputs.sha256 713fa7b09017d3fe2b4426b206bc8076de990ce1615f1cb67932f7b3453da99a
check built.sha256 6d3d6edb0f0e9e9a250b893565b2242bf0e31e1cd74d93eabc601fcb2b5e08ae
sha256sum --quiet -c sources.sha256
n=0
while read -r name profile source flat object; do
    cp -- "$inputs/$name.raw" .
    check "$name.raw" "$flat"
    n=$((n+1))
done < native.list
[[ $n == 62 ]]
sha256sum --quiet -c originals.sha256
chmod 500 bounded3
for tool in transport framer bridge_filter audit_filter service_filter hash_filter framer_filter; do
    call bounded3 "$tool.hepta" "$tool.bin"
done
call bounded3 sha256.hepta hash.bin
sha256sum --quiet -c inputs.sha256
chmod 500 transport.bin *_filter.bin
bind_role() {
    call transport.bin "$2" "$1.frame"
    call "${1}_filter.bin" "$1.frame" "$1.cmd"
}
bind_role framer framer.bin
bind_role hash hash.bin
bind_role bridge mcp_job_bridge_packer.raw
bind_role audit mcp_request_audit_packer.raw
bind_role service mcp_service_packer.raw
sha256sum --quiet -c built.sha256
chmod 500 *.cmd
: > empty
printf 'L' > lone
printf 'Xabc' > unknown
reject transport.bin empty
for input in empty lone unknown; do reject framer.cmd "$input"; done
echo '62 flat images and five application commands verified'
count=0
while read -r group packer packet product names; do
    case "$group" in
        bridge) tag=B ;;
        audit) tag=A ;;
        service) tag=S ;;
        *) exit 2 ;;
    esac
    printf '%s' "$tag" > "$group.wire"
    if [[ $group == service ]]; then
        for sub in bridge audit; do
            call hash.cmd "$sub.elf" "$sub.pin"
            [[ $(stat -c %s "$sub.pin") == 32 ]]
            hex=$(od -An -v -tx1 "$sub.pin" | tr -d ' \n')
            check "$sub.elf" "$hex"
            cat "$sub.pin" >> "$group.wire"
        done
    fi
    for body in $names; do
        { printf L; cat "$body"; } > record
        call framer.cmd record framed
        cat framed >> "$group.wire"
    done
    call framer.cmd "$group.wire" "$group.packet"
    check "$group.packet" "$packet"
    call "$group.cmd" "$group.packet" "$group.elf"
    check "$group.elf" "$product"
    head -c -1 "$group.wire" > short
    reject framer.cmd short
    { cat "$group.wire"; printf '\0'; } > extra
    reject framer.cmd extra
    head -c -1 "$group.packet" > short
    reject "$group.cmd" short
    { cat "$group.packet"; printf '\0'; } > extra
    reject "$group.cmd" extra
    { head -c 8 /dev/zero; tail -c +9 "$group.packet"; } > invalid
    reject "$group.cmd" invalid
    count=$((count+4))
    if [[ $group == audit ]]; then
        reject audit.cmd empty
        { printf HIARAU01; tail -c +9 audit.packet; } > old
        reject audit.cmd old
        count=$((count+2))
        for ((i=0;i<21;i++)); do
            cp audit.packet gap
            dd if=/dev/zero of=gap bs=8 count=1 seek="$((1+i))" conv=notrunc status=none
            reject audit.cmd gap
            count=$((count+1))
        done
    fi
    sha256sum "$group.packet" "$group.elf"
done < groups.list
[[ $count == 35 ]]
sha256sum --quiet -c built.sha256
echo "HIA_NATIVE_BUNDLE_PASS 35 application calls, 32 packer refusals, 3 exact products"
