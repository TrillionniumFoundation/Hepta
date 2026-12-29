#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Fixed gray8 IR fixture. Run from this directory in the offline Linux test checkout.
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
chmod 500 "$work/emit"

# Convert only the small nonnegative fixture integers to little-endian u64.
fields() {
    local value shift octal
    for value in "$@"; do
        for ((shift=0; shift<64; shift+=8)); do
            printf -v octal '%03o' "$(( (value >> shift) & 255 ))"
            printf '%b' "\\0$octal"
        done
    done
}
{
    printf 'HIAWRD01'
    fields 1 8 8
    fields  0 32 0 0 0 0
    fields  1 32 0 0 0 16646400
    fields 16  1 0 1 0 0
    fields 18 32 2 1 0 0
    fields  1 32 0 0 0 32640
    fields  2 32 3 4 0 0
    fields  1 32 0 0 0 65280
    fields 11 32 5 6 0 0
    fields 20  8 7 0 0 0
} > "$work/input"
[[ $(digest "$work/input") == a51d36ac696a7ef7e4765dc146ab9ef8481fe3d36b8c54a7796b81dd5ede5913 ]]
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
    cat "$work/input" > "$work/request"
    if ((mode)); then
        fields "$mode" 5 >> "$work/request"
        printf 'gray8' >> "$work/request"
    fi
    "$work/emit" < "$work/request" > "$work/output"
    result=$(digest "$work/output")
    [[ $result == "${hashes[mode]}" ]]
    printf '%s %s\n' "${labels[mode]}" "$result"
done
