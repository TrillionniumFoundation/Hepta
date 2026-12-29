#!/bin/bash
# Run on the output from rebuild.sh in a trusted directory.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || exit 64
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
source=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$2"
cd "$2"
cp -r -- "$source/bin" ./bin
cp -- "$source"/input/{adjust.hepta,cli_frame.hepta,selfhost.hepta} .
(cd "$source/second" && sha256sum --check --strict --status files.sha256)
cmp "$source/first/files.sha256" "$source/second/files.sha256"
as=./bin/hia-as
"$as" elf adjust.hepta "exported function.o"
cmp "$source/first/adjust.o" "exported function.o"
sha256sum --check --strict --status <<'PIN'
fdc125adbfd5f81de768a7399487f2ed8839e5f5d89e58058181b57d1f5d8db6  exported function.o
PIN
gcc -std=c11 -O2 -Wall -Wextra -Werror -Wl,-z,noexecstack -o check "$here/probe.c" "exported function.o"
timeout 5 ./check
"$as" exec cli_frame.hepta frame
cmp frame "$source/first/frame"
"$as" flat selfhost.hepta b3
cmp b3 "$source/second/compiler.bin"
refuse() {
    if "$as" "$1" "$2" unused >stdout 2>stderr; then exit 1; fi
    [[ ! -e unused && ! -L unused && ! -s stdout ]]
}
for pair in 'flat adjust' 'exec adjust' 'flat cli_frame' 'elf cli_frame' 'exec selfhost' 'elf selfhost'; do
    read -r kind program <<< "$pair"
    refuse "$kind" "$program.hepta"
done
printf 'hia-asm.v2\n' > truncated
refuse elf truncated
sed 's/ret(y)/ret(absent)/' adjust.hepta > unbound
refuse elf unbound
refuse auto adjust.hepta
if "$as" elf adjust.hepta b3; then exit 1; fi 2>stderr
cmp b3 "$source/second/compiler.bin"
ln -s absent dangling
if "$as" elf adjust.hepta dangling; then exit 1; fi 2>stderr
[[ -L dangling && ! -e absent ]]
chmod u+w bin/parse
printf x >> bin/parse
refuse elf adjust.hepta
grep -q 'Unexpected image for parse' stderr
[[ -z "$(find . -name '.hia-as.*' -print -quit)" ]]
echo '12 assembly, profile, image and publication controls passed'
for mode in empty short invalid no_backend; do
    case $mode in
        empty) : > bad ;;
        short) printf abc > bad ;;
        invalid) printf '\003\001\0\0\0\0\0\0\0xy' > bad ;;
        no_backend) printf '\001\002\0\0\0\0\0\0\0xy' > bad ;;
    esac
    status=0
    timeout 5 ./frame < bad >out || status=$?
    [[ $status == 2 && ! -s out ]]
done
echo '4 rejected frames returned exit 2 with no output'
