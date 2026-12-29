#!/bin/bash
# Reuse the wider compiler and its original input/product manifest.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
umask 077
if [[ $# != 4 ]]; then
    echo "Usage: bash replay.sh COMPACT_BUILD BOOTSTRAP_DIR WIDE_EXPERIMENT NEW_DIR" >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
source_dir=$(realpath -e -- "$2")
mkdir -m 700 -- "$4"
cp -- "$here/entry.hia.inc" "$here/restore.hepta" "$here/input.sha256" \
      "$1/hia-as" "$1/fused.hepta" "$1/frontend.inc" "$1/expand.hia.inc" \
      "$2/selfhost.hepta" "$3/bounded.hepta" "$3/selector.hepta" "$3/native.list" "$4/"
cd -- "$4"

pin() {
    local actual
    actual=$(sha256sum < "$1")
    [[ ${actual%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$3" "$4"
}
refuse() {
    local status=0
    timeout -k 2 30 env -i PATH= "$1" < "$2" > refused 2> diagnostic || status=$?
    [[ $status == 2 && ! -s refused && ! -s diagnostic ]] ||
        { echo "expected refusal on $1 $2" >&2; exit 1; }
}
sha256sum --check --strict --status input.sha256
chmod 500 hia-as
restore=0254343616c1cdf2ceb6e33bfdd2c8e92df8406d87fd07ec2d5e2987a192eedd
selector=bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815
wide=34c20c3745ac26b636b7bebbee3e528009af1b8a3736f6595298d5a7c2837c7c
emit ./hia-as restore.hepta restore "$restore"
chmod 500 restore
refuse ./restore bounded.hepta
cat bounded.hepta selfhost.hepta > request
emit ./restore request backend.inc a9796d726954295af7f5e68325c22e013777626daec4ad7af21b7843b7c70d1c
cat entry.hia.inc expand.hia.inc backend.inc frontend.inc > wide.hepta
pin wide.hepta 8f5109b9d053b201ac62a9d44ee0096564b242d9d1cf4801a2ae054741fb760c
emit ./hia-as wide.hepta first "$wide"
chmod 500 first
emit ./first wide.hepta second "$wide"
chmod 500 second
emit ./second wide.hepta third "$wide"
cmp first second
cmp first third
emit ./second restore.hepta reauthor "$restore"
cmp restore reauthor
emit ./second fused.hepta recovered 9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59
cmp recovered hia-as
emit ./second selfhost.hepta B3.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
emit ./second selector.hepta selector "$selector"
chmod 500 selector
{ printf HBR1; cat selector.hepta; } > request
refuse ./second request
printf HBR1 > request
refuse ./second request

n=0
tagged=0
while read -r name profile source flat object; do
    cp -- "$source_dir/$name.hepta" input
    pin input "$source"
    case "$profile" in
        HBR1)
            refuse ./second input
            tagged=$((tagged+1))
            fm=F om=O ;;
        ordinary) fm=f om=o ;;
        *) exit 1 ;;
    esac
    if [[ $name == agent_response_schema ]]; then refuse ./hia-as input; fi
    for mode in "$fm" "$om"; do
        { printf '%s' "$mode"; cat input; } |
            timeout -k 2 30 env -i PATH= ./selector > request 2> diagnostic
        [[ -s request && ! -s diagnostic ]]
        if [[ $profile == HBR1 ]]; then
            refuse ./hia-as request
            [[ $(head -c 4 request) == HBR1 ]]
        elif [[ $mode == f ]]; then
            cmp input request
        fi
        if [[ $mode == "$fm" ]]; then
            emit ./second request "$name.raw" "$flat"
        else
            emit ./second request "$name.o" "$object"
        fi
    done
    n=$((n+1))
done < native.list
[[ $n == 62 && $tagged == 3 ]]
sha256sum --check --strict --status input.sha256
sha256sum first second third recovered B3.flat restore selector
echo "HIA_FUSED_WIDE_PASS 62 flat, 62 ELF objects, 3 explicit HBR1"
