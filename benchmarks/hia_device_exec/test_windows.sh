#!/bin/bash
# Build a real PE consumer against the shipped import library. Isolate Wine in a new prefix.
set -euo pipefail
umask 077
export LC_ALL=C
test "$#" = 1
input=$(realpath "$1")
echo "32ad41b177bc69f0af9c615d0672d1c3e6716c55fabe0a54117f7fa5fd4eedd2  $input" | sha256sum --check --status
where=$(mktemp -d)
trap 'rm -rf -- "$where"' EXIT
cd "$where"
unzip -q "$input" consumer.c HIAScalars.h HIAScalars.lib HIAScalars.dll
export WINEARCH=win64 WINEPREFIX="$where/wine64" WINEDEBUG='fixme-all,trace+loaddll'
export WINEDLLOVERRIDES='mscoree,mshtml,winemenubuilder.exe=d'
unset DISPLAY WAYLAND_DISPLAY
mkdir "$WINEPREFIX"
win64=/usr/lib/wine/wine64
if ! test -x "$win64"; then win64=$(command -v wine64); fi
"$win64" --version
x86_64-w64-mingw32-gcc -dumpfullversion
x86_64-w64-mingw32-gcc -O2 -Werror -Wall -Wl,--no-insert-timestamp -static-libgcc consumer.c HIAScalars.lib -o caller.exe
x86_64-w64-mingw32-objdump -p caller.exe > imports
grep -Fq 'DLL Name: HIAScalars.dll' imports
test "$(grep -c 'hia_portable_' imports)" = 11
sha256sum caller.exe HIAScalars.dll > before
cat before
for i in 1 2; do
    timeout -k 5 150 "$win64" ./caller.exe > "stdout$i" 2> "trace$i" || { tail -c 500 "trace$i" >&2; exit 1; }
    grep -E 'Loaded .*\\HIAScalars\.dll".*: native' "trace$i" >/dev/null
    grep -E 'Loaded .*\\caller\.exe".*: native' "trace$i" >/dev/null
    printf 'HIA_WIN64 868 868\r\n' | cmp - "stdout$i"
    cat "stdout$i"
done
sha256sum --check --status before
timeout 45 wineserver -w
echo 'Win64 native DLL loaded twice under Wine64'
