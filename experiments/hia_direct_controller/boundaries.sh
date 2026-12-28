#!/bin/bash
# Reframe all original payloads and vary one length at a time.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
[[ $# == 2 && $1 == /* && $2 == /* ]] || exit 2
build=$(realpath -e -- "$1")
mkdir -m 700 -- "$2"
cd -- "$2"
cp -- "$build/frame" frame
cp -- "$build/roles.list" roles.list
sha256sum --quiet -c - <<'PINS'
e27c5ceb5b821f94a1db4e43282db08d5dc94817bdc92aca33a1d93b7aed30a2  frame
be404d134fd4b2e02492295dfed23d0bd91f99544a9bdb3f5864229b94ea0f7d  roles.list
PINS
chmod 500 frame
count=0
reject() {
    local code=0
    timeout 20 ./frame < "$1" > reply 2> diagnostics || code=$?
    [[ $code == 2 && ! -s reply && ! -s diagnostics ]]
    count=$((count+1))
}
while read -r -a r; do
    {
        printf %s "${r[0]}"
        for x in "${r[@]:5}"; do cat "$build/flat/$x"; done
    } > request
    timeout 20 ./frame <request > reply 2> diagnostics
    [[ ! -s diagnostics ]]
    printf '%s  reply\n' "${r[3]}" | sha256sum --quiet -c -
    head -c -1 request > short
    reject short
    printf x >> request
    reject request
done <roles.list
for test in '' P '0a' 'wa' 'A1234' 'Phia-asm.v1 hepta.hia.program.v7 correct_name\nfn f0() -> (u32)\n' \
        'Phia-asm.v1 hepta.hia.program.v9 wrong.name\nfn f0() -> (u32)\n' \
        'Phia-asm.v1 hepta.hia.program.v9 \nfn f0() -> (u32)\n' \
        'Phia-asm.v1 hepta.hia.program.v9 some_name\nzz f0() -> (u32)\n' \
        'Phia-asm.v1 hepta.hia.program.v9 some_name\nfn f0() -> (u32)' ; do
    printf '%b' "$test" > request
    reject request
done
[[ $count == 54 ]]
echo "PASS 22 repeated frames, $count refusals"
