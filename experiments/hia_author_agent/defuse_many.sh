#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 4 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage on Linux x86-64: bash defuse_many.sh FRAMES_COMPILER DEFUSE_DIRECTORY INDEX_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
defuse="$(realpath -e -- "$2")/defuse.hepta"
compiler=$(realpath -e -- "$1")
index="$(realpath -e -- "$3")/value_index.hepta"
check() {
    local sum
    [[ -f "$1" && ! -L "$1" ]]
    sum=$(sha256sum <"$1")
    if [[ "${sum%% *}" != "$2" ]]; then
        printf 'unexpected bytes for %s\n' "$1" >&2
        exit 65
    fi
}
check "$compiler" 358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db
check "$defuse" b89e43d59a067075b8586b7ecbc42b632ed12ed0156a540265cfcf2e7fcc47bd
check "$index" 9773b7cb191b37cc636024d61262c2d7d6d1d8e1f608c40565133ae465888ad3
check "$here/defuse_many.hia.inc" 8feb84f2f2abf08ff0322aed9479a998d2af83ca69b623f44a15ae2684679b99
mkdir -m 700 -- "$4"
cd -P -- "$4"
# Reuse the index frame reader. Give each single-source query fresh
# position storage and carry only the output cursor between frames.
{
    cat "$here/defuse_many.hia.inc"
    sed -n '/^fn extent(/,/^end$/p; /^fn frame_start(/,/^end$/p; /^fn frame_limit(/,/^end$/p' "$index"
    sed -e '1d' -e 's/^  first:usize = const 65536$/  first:usize = const 65568/' \
        -e 's/^  start:usize = const 65536$/  start:usize = const 65568/' \
        -e 's/^  jump locate(rs,ro,rw,ra,rb,first,endpos)$/  initial:usize = call page_start(rw)\n  missed:bool = compare.eq(first,endpos)\n  branch missed finish(initial) locate(rs,ro,rw,ra,rb,first,endpos)/' \
        -e 's/^  pos:usize = call header(to)$/  pos:usize = call page_start(tw)/' \
        -e 's/^  p1:usize = call kinds(o,p,path,chosen)$/  docSlot:usize = const 65552\n  doc:usize = call at(w,docSlot)\n  separator:u8 = const 9\n  p0:usize = call number(o,p,doc,separator)\n  p1:usize = call kinds(o,p0,path,chosen)/' \
        -e 's/^  base:usize = int.add.wrap(b,one)$/  frameSlot:usize = const 65536\n  base:usize = call at(w,frameSlot)/' \
        -e '/^fn f0(/,/^end$/ {
            s/^  v38:u64 = call(v22) {"function":"f22"}$/  v38:u64 = const 0/
            s/^  v51:u64 = call command_end(v45)$/  v51:u64 = call frame_start(v47)/
            s/^  v60:usize = buffer.len(v53)$/  v60:usize = call frame_limit(v55)/
            s/^  v85:usize = buffer.len(v77)$/  v85:usize = call frame_limit(v79)/
        }' -e '/^fn f21(/,/^end$/ s/^  v36:u64 = const() {"value":65536}$/  v36:u64 = const 65568/' "$defuse"
} >defuse_many.hepta
check defuse_many.hepta e211e15c440334d565cc88414fa82ce8102cf467e5b4ab178b1e256d0988c29d
env -i PATH= "$compiler" <defuse_many.hepta >defuse_many
check defuse_many e286810589358685ec3410c95da3e785c5313ef15e31b6a91b8fa4b5a8d2e65c
chmod 500 defuse_many
emit_frame() {
    printf '%07d\n' "$(wc -c <"$1")"
    cat "$1"
    printf '\n'
}
{ printf 'uses seek source\n'; emit_frame defuse_many.hepta; emit_frame defuse_many.hepta; } |
    env -i PATH= ./defuse_many >twice.tsv
[[ $(wc -l <twice.tsv) == 7 ]]
sed -n '2,4p' twice.tsv | sed 's/^0/1/' | cmp - <(sed -n '5,7p' twice.tsv)
cat twice.tsv
sha256sum defuse_many.hepta defuse_many twice.tsv
