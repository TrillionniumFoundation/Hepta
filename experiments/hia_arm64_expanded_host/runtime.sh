# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Sourced by build and link. No command search beyond system directories.
export PATH=/usr/bin:/bin LC_ALL=C
case $(uname -s)-$(uname -m) in
    Linux-aarch64|Linux-arm64) runner=() ;;
    Linux-x86_64) runner=(qemu-aarch64) ;;
    *) echo 'use Linux aarch64 or x86-64 with qemu-aarch64' >&2; exit 2 ;;
esac
invoke() {
    timeout 45 env -i PATH=/usr/bin:/bin LC_ALL=C "${runner[@]}" "$1"
}
check() {
    [[ $(sha256sum < "$1" | cut -c1-64) == "$2" ]] || {
        echo "unexpected identity for $1" >&2
        exit 2
    }
}
