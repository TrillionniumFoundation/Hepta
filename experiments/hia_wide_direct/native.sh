#!/bin/bash
# HIA emits every executable, flat image and relocatable object.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
umask 077
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
work=$(realpath -m -- "$3")
src="$root/examples/hia_bootstrap"
[[ "$work/" != "$root/"* && "$work/" != "$here/"* ]] || exit 2
mkdir -m 700 -- "$work"
cd -- "$work"
check() {
    local sum
    sum=$(sha256sum < "$1")
    [[ ${sum%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
emit() {
    timeout 20 "$1" < "$2" > "$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    check "$3" "$4"
}
refuse() {
    local rc=0
    timeout 20 "$1" < "$2" > refusal 2> diagnostic || rc=$?
    [[ $rc == 2 && ! -s refusal && ! -s diagnostic ]] || { echo "refusal $1 $2 rc=$rc" >&2; exit 1; }
}
seed=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
original=b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
cp -- "$2" seed
check seed "$seed"
chmod 500 seed
cp -- "$src/selfhost.hepta" "$here"/{shim,wide,bounded,selector}.hepta "$here/native.list" .
check selfhost.hepta 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35
check shim.hepta 07f3e90b90fbf65431038b109bf10eb24a9bee8a7e40a1a5ad1cbdbf20fab115
check wide.hepta 824353e704e0958f0202f07780858cfcf25e6f2e10d76a104cc44681658b9ace
check bounded.hepta e2283720b88f52068e0b82ca4741f6efff5f346848fc4fabadc523b1f2a9b569
check selector.hepta 31c073f9dbf2cfeca72b3468debeb08fceedfc7a5851e5184e305255675929b8
check native.list f8cf254f984ac241abe9e12f7c1121a51418eccd9416b1f2c7aeb923b28497d0
prev=./seed
rounds() {
    local i
    for ((i=1; i<=$2; ++i)); do
        emit "$prev" "$1.hepta" "$1$i" "$3"
        chmod 500 "$1$i"
        prev="./$1$i"
        cmp "$prev" "./${1}1"
    done
    emit "$prev" selfhost.hepta "$1.flat" "$original"
}
rounds shim 1 25a653359c875911ae311ac1d58ea08ba1acf3ffda9e1b0663b0d0aef17e44d6
refuse ./shim1 bounded.hepta
rounds wide 3 9febe86a9f15b947bffd0a7a0a758b2e9c748c0fe2a20f20a48b48cca33f5b18
rounds bounded 3 f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501
emit ./seed selector.hepta selector bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815
emit ./bounded3 selector.hepta selector-again b7eeb02560cb6afc48002030fefb8413b97d885a83702b81869485a80fa174ad
# The extended executable wrapper maps two additional MiB for scratch.
diffs=$(cmp -l selector selector-again || [[ $? == 1 ]])
[[ $(echo "$diffs" | xargs) == "245 60 120 388 20 60" ]]
chmod 500 selector selector-again
printf 'x' > malformed
cat selfhost.hepta >> malformed
refuse ./selector malformed
refuse ./selector-again malformed
echo "compiler and selector generations verified"
n=0
tagged=0
while read -r name profile source flat object; do
    cp -- "$src/$name.hepta" input
    check input "$source"
    case "$profile" in
        HBR1)
            refuse ./wide3 input
            refuse ./bounded3 input
            tagged=$((tagged+1))
            fm=F om=O ;;
        ordinary) fm=f om=o ;;
        *) exit 1 ;;
    esac
    for mode in "$fm" "$om"; do
        { printf '%s' "$mode"; cat input; } | timeout 20 ./selector > request 2> diagnostic
        [[ ! -s diagnostic && -s request ]]
        { printf '%s' "$mode"; cat input; } | timeout 20 ./selector-again > request-again 2> diagnostic
        [[ ! -s diagnostic ]]
        cmp request request-again
        if [[ $profile == HBR1 ]]; then
            refuse ./seed request
            refuse ./wide3 request
        fi
        if [[ $mode == "$fm" ]]; then
            if [[ $mode == f ]]; then cmp input request; fi
            emit ./bounded3 request "$name.raw" "$flat"
        else
            emit ./bounded3 request "$name.o" "$object"
        fi
    done
    n=$((n+1))
done < native.list
[[ $n == 62 && $tagged == 3 ]]
check seed "$seed"
echo "HIA_DIRECT_NATIVE_PASS 62 flat images, 62 ELF objects, 3 metered sources"
