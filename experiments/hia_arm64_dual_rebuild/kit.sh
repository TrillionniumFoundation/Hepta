#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'usage: kit.sh EXPANDED_HOST PREPARED_SOURCE BUILD FRESH_DIRECTORY' >&2
    exit 64
fi
here=$(cd "$(dirname "$0")" && pwd -P)
host=$(realpath -e "$1")
src=$(realpath -e "$2")
build=$(realpath -e "$3")
source "$host/runtime.sh"
check "$src/self.bundle" e87c06d54a7dce061ee7ec46bb9ebf9a42da7d1c602b695a6dc22a403ce4b383
check "$src/cross.bundle" 0e61cdfd6e765f11be9b1851d5330914aae798fb175b0b1150f933ffd914784a
check "$build/hia" 26e94bd3c456c1d64376abdbdde97ffe87d853f3d4e11261893463bfa683ec0e
check "$build/hia-cross" 7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3
mkdir "$4"
cd "$4"
dir=hia-linux-aarch64
mkdir "$dir"
(
    cd "$dir"
    cp "$src"/{self,cross}.bundle .
    cp "$build"/{hia,hia-cross} .
    cp "$here"/{USAGE.md,frame.sh} .
    mkdir src targets
    cp "$src"/src/{compiler,plan,join}.hepta src/
    cp "$src"/targets/{route,frontend,flow,buffer,mutable,win,xreg,areg,wreg,xcheck,acheck,guide,rollback,wbuf,wmut,wback}.hepta targets/
    chmod 500 hia hia-cross
    chmod 400 *.bundle USAGE.md frame.sh src/*.hepta targets/*.hepta
    bash frame.sh HIAARM01 src | cmp - self.bundle
    bash frame.sh HIACRA01 targets | cmp - cross.bundle
    sha256sum USAGE.md cross.bundle frame.sh hia hia-cross self.bundle src/*.hepta targets/*.hepta > SHA256SUMS
    chmod 400 SHA256SUMS
    invoke "$PWD/hia" < self.bundle | cmp - hia
    invoke "$PWD/hia" < cross.bundle | cmp - hia-cross
)
file=HIA-26e94bd3-linux-aarch64.tar.xz
tar --sort=name --format=ustar --mtime=@0 --numeric-owner --owner=0 --group=0 -cf - "$dir" |
    xz -T1 --check=crc64 -6c > "$file"
sha256sum "$dir/SHA256SUMS" "$file"
