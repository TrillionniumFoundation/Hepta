#!/bin/sh
# Explicit, pinned Linux x86-64 development rebuild. No Python or target-source input.
set -eu
umask 077
PATH=/usr/bin:/bin
LC_ALL=C
export PATH LC_ALL
if [ "$#" -ne 3 ]; then
    echo "Usage: sh rebuild.sh COMPILER CORE_JSON_FRONTEND NEW_DIRECTORY" >&2
    exit 64
fi

check_pin() {
    line=$(sha256sum < "$1")
    if [ "${line%% *}" != "$2" ]; then
        echo "Unexpected source or image digest for $(basename -- "$1")" >&2
        exit 1
    fi
}

here=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
dest=$(CDPATH='' cd -P -- "$3" && pwd)
cp -- "$1" "$dest/compiler"
cp -- "$2" "$dest/core_json_frontend.hepta"
cp -- "$here/renderer_entry.hia.inc" "$here/compose.hepta" "$dest/"
cd "$dest"
check_pin compiler 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
check_pin core_json_frontend.hepta 10c996531630399d1c635c83bdbcd2fe684c68b23c62d5acd5ab60bb28d1fd65
check_pin renderer_entry.hia.inc 7b3c2ee87ccbbdbc767a59e473b272b6f5e90d6bab11dfda09c0871e2d2e18c0
check_pin compose.hepta a79191ebca008d13577d3df74cf5ad405727b39bc47c7b4c0dedeec5ec7f9bbb
chmod 500 compiler

for round in first replay; do
    mkdir -m 700 "$round"
    timeout -k 2 20 env -i PATH= ./compiler < compose.hepta > "$round/compose"
    check_pin "$round/compose" 3af3f08390d48b17bfc407d6a530757d7eee4279eba96ad897f31431b102c756
    chmod 500 "$round/compose"
    cat renderer_entry.hia.inc core_json_frontend.hepta > "$round/input"
    timeout -k 2 20 env -i PATH= "./$round/compose" < "$round/input" > "$round/assembly_renderer.hepta"
    check_pin "$round/assembly_renderer.hepta" 53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e
    timeout -k 2 20 env -i PATH= ./compiler < "$round/assembly_renderer.hepta" > "$round/assembly_renderer.flat"
    check_pin "$round/assembly_renderer.flat" dc261f17f069b601fc0a4a70db21af641fdc193d8cabbffa571dda5661c88e90
done
for name in compose assembly_renderer.hepta assembly_renderer.flat; do
    cmp "first/$name" "replay/$name"
done
sha256sum first/compose first/assembly_renderer.hepta first/assembly_renderer.flat
