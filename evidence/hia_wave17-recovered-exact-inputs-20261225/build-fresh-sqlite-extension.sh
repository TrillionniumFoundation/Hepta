#!/usr/bin/env bash
# Fresh SQLite extension from exact official 3.46.1 header and CPython 3.14.4 source.
# Inputs: retained built CPython root; directory holding actual pinned sqlite3.h;
# output extension file. This is a fresh build, not prior extension identity.
set -euo pipefail
PYROOT="$(realpath "$1")"
HEADER="$(realpath "$2")"
OUT="$3"
test "$(sha256sum "$PYROOT/python"|cut -d' ' -f1)" = c08e67fa3fd6865386a70c557484e76703c72067208f97d70aadccbf7169a86c
test "$(sha256sum "$HEADER/sqlite3.h"|cut -d' ' -f1)" = 89b62c671c5964e137409ce034941b7b05a3af2c9875aba41f47f9483d0c2515
test "$(sha256sum /usr/lib/x86_64-linux-gnu/libsqlite3.so.0.8.6|cut -d' ' -f1)" = 317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715
gcc -shared -fPIC -O3 -DNDEBUG -DPy_BUILD_CORE_MODULE -I"$PYROOT" -I"$PYROOT/Include" -I"$PYROOT/Include/internal" -I"$PYROOT/Modules/_sqlite" -I"$HEADER" "$PYROOT"/Modules/_sqlite/*.c -L/usr/lib/x86_64-linux-gnu -Wl,-l:libsqlite3.so.0 -o "$OUT"
sha256sum "$OUT"
