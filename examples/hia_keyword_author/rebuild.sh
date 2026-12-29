#!/bin/sh
# Linux x86-64, pinned classic executable compiler, no Python author.
set -eu
umask 077
LC_ALL=C
PATH=/usr/bin:/bin
export PATH LC_ALL
if [ "$#" -ne 3 ]; then
    echo "Usage: sh rebuild.sh COMPILER BOOTSTRAP_SOURCE_DIRECTORY NEW_DIRECTORY" >&2
    exit 64
fi

pin() {
    snapshot=$(sha256sum < "$1")
    if [ "${snapshot%% *}" != "$2" ]; then
        echo "Unexpected digest for $1" >&2
        exit 1
    fi
}

run() {
    timeout -k 2 20 env -i PATH= "$1" < "$2" > "$3"
}

here=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(CDPATH='' cd -P -- "$3" && pwd)
mkdir -m 700 "$dest/donors" "$dest/function"
cp -- "$1" "$dest/seed"
for name in selfhost scalar_leaf_native selfhost_keyword_bundle_packer \
        source_build_bootstrap keyword_frame; do
    cp -- "$2/$name.hepta" "$dest/donors/"
done
for name in author.hepta format.hia.inc keywords.txt input.sha256; do
    cp -- "$here/$name" "$dest/"
done
for name in assemble.hepta keyword.hia.inc immediate.hia.inc exec8.hia.inc exec9.hia.inc \
        input.sha256 rebuild.sh; do
    cp -- "$here/../hia_function_author/$name" "$dest/function/"
done
cd "$dest"
sha256sum --check --strict --status input.sha256
pin seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
chmod 500 seed
cat format.hia.inc keywords.txt > request
run ./seed author.hepta author
pin author 3961980f18af05fdd8f680387579bb202d46a25cca3a7ff62a69d03e4e588d75
chmod 500 author
run ./author request donors/selfhost_keyword_table.hepta
pin donors/selfhost_keyword_table.hepta a7c653feddfef6c797d59568b6a23933987f0bbc515dc4e0c432d8dea31e22f2

/bin/sh function/rebuild.sh ./seed donors build
run ./build/replay/keyword.elf author.hepta replay_author
cmp author replay_author
chmod 500 replay_author
run ./replay_author request replay.hepta
cmp donors/selfhost_keyword_table.hepta replay.hepta
run ./build/replay/keyword.elf replay.hepta replay.flat
cmp build/replay/table.flat replay.flat
sha256sum replay_author replay.hepta replay.flat
