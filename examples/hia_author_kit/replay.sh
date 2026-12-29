#!/bin/sh
# Copy this script with the generated kit. The reviewed pins are compiled in.
set -eu
umask 077
LC_ALL=C
PATH=/usr/bin:/bin
export PATH LC_ALL
if [ "$#" -ne 1 ]; then
    echo "Usage: sh KIT/replay.sh NEW_DIRECTORY" >&2
    exit 64
fi
kit=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$1"
for name in hia-source-build sourcekit.bin sources.hiarel paired.hiarel; do
    cp -- "$kit/$name" "$1/"
done
cd -P -- "$1"
sha256sum --check --strict --status <<'PINS'
66a21421954541ebb16582ea24b36e67fcd0942173c177d7216a0a970c540cf1  hia-source-build
1f30858f2246faa0b379277af6c64c1bd8c3c41498322f3237221dcec4bc43ac  sourcekit.bin
e80284cf3ecf07f967da08e4a59a0be021506aac74051331747e6deff9714c2d  sources.hiarel
15e843ec9d8decc4c8c6f0b2ea1beb2ecdb6e983d7726ebfb9fb1fc0b8969caa  paired.hiarel
PINS
chmod 500 hia-source-build
timeout -k 2 120 env -i PATH= ./hia-source-build pack < sourcekit.bin > successor
cmp hia-source-build successor
chmod 500 successor
timeout -k 2 120 env -i PATH= ./successor build < sources.hiarel > rebuilt.hiarel
cmp paired.hiarel rebuilt.hiarel
sha256sum successor rebuilt.hiarel
