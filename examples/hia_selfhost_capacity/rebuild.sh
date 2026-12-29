#!/bin/sh
# Self-host a larger private workspace without changing the original compiler.
set -eu
umask 077
LC_ALL=C
PATH=/usr/bin:/bin
export PATH LC_ALL
if [ "$#" -ne 3 ]; then
    echo 'Usage: sh rebuild.sh SEED BOOTSTRAP_DIRECTORY NEW_DIRECTORY' >&2
    exit 64
fi

run() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3"
}

pin() {
    actual=$(sha256sum < "$1")
    [ "${actual%% *}" = "$2" ]
}

here=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(CDPATH='' cd -P -- "$3" && pwd)
cp -- "$1" "$dest/seed"
cp -- "$2/selfhost.hepta" "$2/assembly_v2_frontend.hepta" \
      "$here/"*.hia.inc "$here/author.hepta" "$here/input.sha256" "$here/output.sha256" "$dest/"
cd "$dest"
stock=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
result=9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59
pin seed "$stock" || pin seed "$result"
chmod 500 seed
sha256sum --check --strict --status input.sha256
run ./seed author.hepta author
pin author a24ca300227cdfeb8d4713094e6cae6e2002f1257b51eade6227b3e6f152b4b2
chmod 500 author
{ printf C; cat selfhost.hepta; } > request
run ./author request layout.inc
{ printf E; cat assembly_v2_frontend.hepta; } > request
run ./author request frontend.inc
cat entry.hia.inc direct.hia.inc layout.inc > large.hepta
cat entry.hia.inc expand.hia.inc layout.inc frontend.inc > fused.hepta
pin large.hepta fbf1cfffdc0f6705c520ff206db5bd32c23acb9f08913f742cc419c929785ed7
pin fused.hepta 4afe529da08a0d67917c34cf05bba6afaec257c2a20f55ca3e37687565de2e01
run ./seed large.hepta large
pin large 7f7226b729d378eac59e839a95a971fcd7ab9c5c0dee8429a114f26240cea499
chmod 500 large
run ./large large.hepta large.rebuilt
cmp large large.rebuilt
run ./large fused.hepta hia-as
pin hia-as "$result"
chmod 500 hia-as
run ./hia-as fused.hepta successor
cmp hia-as successor
chmod 500 successor
run ./successor fused.hepta third
cmp hia-as third
run ./successor large.hepta recovered
cmp large recovered
run ./successor author.hepta reauthor
cmp author reauthor
run ./successor selfhost.hepta B3.flat
sha256sum --check --strict --status input.sha256
sha256sum --check --strict --status output.sha256
sha256sum author large hia-as successor third B3.flat
