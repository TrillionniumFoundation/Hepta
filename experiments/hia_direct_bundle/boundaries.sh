#!/bin/bash
# Exercise the actual retained framing command in a new private directory.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 && $1 == /* && $2 == /* ]] || exit 2
mkdir -m 700 -- "$2"
cd -- "$2"
cp "$1/framer.cmd" framer
read -r image _ < <(sha256sum framer)
[[ $image == 284d6503695ecb3e3084d2b43fd59f7ea1ea36574625ac52ff794072ed6c9979 ]]
chmod 500 framer
rejections=0
reject() {
    local rc=0
    timeout 20 ./framer < "$1" > actual 2> diagnostic || rc=$?
    [[ $rc == 2 && ! -s actual && ! -s diagnostic ]]
    rejections=$((rejections+1))
}
# Exactly 16 MiB in one record. The next byte must fail.
printf L > limit
truncate -s 16777217 limit
timeout 20 ./framer < limit > result 2> diagnostic
[[ ! -s diagnostic && $(stat -c %s result) == 16777224 ]]
{ printf '\0\0\0\1\0\0\0\0'; tail -c +2 limit; } | cmp - result
printf X >> limit
reject limit
# Use one-byte components so every length can be varied independently.
for tag in B A S; do
    case "$tag" in
        B) count=18; extra=0; magic=HIAJBP01 ;;
        A) count=21; extra=0; magic=HIARAU05 ;;
        S) count=24; extra=64; magic=HIAMSP03 ;;
    esac
    printf %s "$tag" > good
    head -c "$extra" /dev/zero >> good
    printf %s "$magic" > expected
    for ((i=0;i<count;++i)); do
        printf '\1\0\0\0\0\0\0\0A' >> good
        printf '\1\0\0\0\0\0\0\0' >> expected
    done
    head -c "$extra" /dev/zero >> expected
    head -c "$count" /dev/zero | tr '\0' A >> expected
    timeout 20 ./framer < good > actual 2> diagnostic
    [[ ! -s diagnostic ]]
    cmp expected actual
    for ((i=0;i<count;++i)); do
        off=$((1+extra+9*i))
        for bad in zero large; do
            cp good mutated
            if [[ $bad == zero ]]; then
                head -c 8 /dev/zero
            else
                printf '\377\377\377\377\377\377\377\377'
            fi | dd of=mutated bs=1 seek="$off" conv=notrunc status=none
            reject mutated
        done
    done
done
[[ $rejections == 127 ]]
echo "HIA_FRAME_CONTROLS_PASS 4 exact outputs and 127 refusals"
