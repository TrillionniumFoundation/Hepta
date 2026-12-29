#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Canonical gray8 v2 source. Run from this directory in the offline Linux test checkout.
set -eu -o pipefail
[[ $# == 1 && -x $1 ]] || { printf '%s\n' 'expected one compiler path' >&2; exit 2; }
digest() {
    local line
    line=$(sha256sum < "$1")
    printf '%s' "${line%% *}"
}
case "$(digest "$1")" in
    f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a) ;;
    358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db) ;;
    *) printf '%s\n' 'compiler identity' >&2; exit 2 ;;
esac
[[ $(digest native_a64.hepta) == edd45c688002f2f6a068016e462f616644a643aecd1ccc9af36cf0bef838c0c7 ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
"$1" < native_a64.hepta > "$work/emit"
[[ $(digest "$work/emit") == 1e61adbbec98de9e919d3c3665ff2089ac19709047e5d0be7b27f72001bbff35 ]]
[[ $(digest word_input.hepta) == 4c4425b60e20e8dad0fd0071dc378808310df4f8b61ae90319839e771f93eae0 ]]
[[ $(digest gray8.hepta) == e90042bde9ee139248f6617b0eb8d9a5a9a2eb9ed23a1f3929fd6897bfde7e04 ]]
"$1" < word_input.hepta > "$work/parse"
[[ $(digest "$work/parse") == 29e5aef17994f6ff9a428fb5fbb9d22fe4a12e7fc3a041ec6ee9561e2ee1b19e ]]
chmod 500 "$work/emit" "$work/parse"

packets=(
    a51d36ac696a7ef7e4765dc146ab9ef8481fe3d36b8c54a7796b81dd5ede5913
    71a94bf1e6f151ac5dee34d7526531d0c5a25c65876504b3b0561626d146062d
    0cd480f428c6479afa4de331a846bf0eb7c7aa85db81085794464f642d148b83
    a9249f751746f3afb3496139a2d499b632a5388c82f8ea12b21302e110b62f9e
    2990091530dc48c365d5fdf146776f24faa2ae721840aeb8ff8d008e5c627915
    ba5e79022527cc0220dd6487a4a703223872811ba24d4cf349abb2a8052f72c6
    e0a9a9ac6e47cb5d859368ab724a68c5a6ab76066c5f18a2358f52ce32b2c4fc
)
hashes=(
    c9cc88ed47f6451d4b916e54192f0f3984bcbb64a6499912bef8377ee38baadb
    4e1a226fb382fda605611ba006ede135a25b588b8974033800d80bf975deeebf
    4f70aa62a1ca4953b5385230717f9ff9fb19163a98f46fd5ab46eefe1d1566f6
    e29be07b89055e1ea5cd8d10b89fe0da30faaf0bec107ce42ec70eaa5c6a4293
    bf128247ce793e0c7b0ba758ccc71990ef33582a98a6bdcb565cbd7bec5c4d21
    1dcafbe60467018326df80b24e71ce9b7a097a200ab262e61e85b3368f33d582
    2add4735be24fbee3d16fc1d208faffcb09838c7af20a399fbfb56740f229fb1
)
labels=(text android macos ios ios-simulator windows-arm64 windows-arm64-lib)
for mode in 0 1 2 3 4 5 6; do
    {
        if ((mode)); then
            printf '%s\n' "$mode"
        fi
        cat gray8.hepta
    } | "$work/parse" > "$work/request"
    [[ $(digest "$work/request") == "${packets[mode]}" ]]
    "$work/emit" < "$work/request" > "$work/output"
    result=$(digest "$work/output")
    [[ $result == "${hashes[mode]}" ]]
    printf '%s %s\n' "${labels[mode]}" "$result"
done
