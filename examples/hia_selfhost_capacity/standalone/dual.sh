#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Keep the original dispatcher and use the large process startup in both emitters.
set -euo pipefail
set -C
umask 077
ulimit -c 0
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'Usage: bash dual.sh PROFILE_DIRECTORY NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
profile=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$2"
cd -P -- "$2"
cp -- "$profile"/{wide.hepta,full,seed,bootstrap.hepta,reader,canonical} .
sha256sum --check --strict <<'INPUTS'
79220cbdbeaef0bbbbbce91c23ca6b0403d3a4688e93cd4415047a9e1d2eb064  wide.hepta
98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905  full
daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d  seed
9d5a31d5eb35850e6c88e8b4e304a57b0fa7a43d6ebc5b642cd29016b4e609e6  bootstrap.hepta
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
9e50af221a61f2ba0187e0bdae50b806eaaaf0bf978d6f60e04664e6cd5495ec  canonical
INPUTS
sed 's/modulem0_//g' "$here/src/ordinary.hia.inc" >ordinary.f107
sed 's/modulem0_//g' "$here/src/wide.hia.inc" >wide.f107
sed -n '/^fn f107(/,/^end$/p' wide.hepta | cmp - ordinary.f107
{
    sed '/^fn f107(/,$d' wide.hepta
    cat wide.f107
    sed '1,/^fn f107(/d' wide.hepta | sed '1,/^end$/d'
} >both.hepta
sha256sum --check --strict <<'SOURCE'
b4631a2ac2be4cdc120090b93235ba2375536d3a90dd36cd1109d976f9cf65db  both.hepta
SOURCE
chmod 500 seed full reader canonical
env -i PATH= ./full <both.hepta >both
sha256sum --check --strict <<'PRODUCT'
986982eda17cef23296746c3d85f0b8a240de74cea97a1e77a9e7c014795270f  both
PRODUCT
chmod 500 both
env -i PATH= ./seed <both.hepta >first
env -i PATH= ./both <both.hepta >again
env -i PATH= ./both <bootstrap.hepta >returned
cmp first both
cmp again both
cmp returned seed
env -i PATH= ./reader <both.hepta >ordered
env -i PATH= ./canonical <ordered >sorted
env -i PATH= ./both <ordered >from_ordered
env -i PATH= ./both <sorted >from_sorted
cmp both from_ordered
cmp both from_sorted
sha256sum both.hepta ordered sorted both returned
