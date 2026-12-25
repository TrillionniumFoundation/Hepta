#!/usr/bin/env bash
set -euo pipefail
umask 077
ulimit -c 0
test "$#" = 5 || { echo 'usage: bash build.sh SOURCE PYTHON PRODUCER DRIVER_SOURCE OUTPUT' >&2;exit 2; }
root=$(realpath "$1");py=$2;producer=$(realpath "$3");driver=$(realpath "$4");d=$(realpath -m "$5")
cd "$root"
test "$(git rev-parse HEAD)" = 8ebc0db8fc1f89b524b6f070c88f0a3582bbd04e
test -z "$(git status --porcelain)"
case "$d/" in "$root/"*) exit 2;; esac
mkdir -m700 "$d"
require_digest() {
    echo "$2  $1"|sha256sum --check --status
}
require_digest "$producer" 3a19b1674255cac7396424bd7a53c0a9c32c3b7c75aae2f6b9fed34baf781d17
fixture=tests/fixtures/hia_payload_bound/legacy_core.core.hepta
"$py" -IB tools/hia_agent_block_projection.py propose "$fixture" > "$d/agent.json"
"$py" -IB tools/hia_agent_block_projection.py check "$fixture" "$d/agent.json" > "$d/receipt.json"
env -i PATH= LANG=C "$producer" < "$fixture" > "$d/before.o"
env -i PATH= LANG=C "$producer" < "$d/agent.json" > "$d/after.o"
require_digest "$d/before.o" 3968eb0a362b63e1ff62216c37fec9a24668f151edab356c24c35d560a56c75d
require_digest "$d/after.o" 8204256c9cdb66db5fdcd65ebf20d5c78adb9f6f5f1b4b0e0dfa35b97b9e04be
flags=(-O3 -march=native -fPIC -flto)
link=(-shared -Wl,--no-undefined,-z,noexecstack,-z,relro,-z,now,-Bsymbolic)
for name in before after;do
    gcc "${link[@]}" "$d/$name.o" -o "$d/$name.so"
done
input=tests/fixtures/c_migration
ln -s "$root/$input/ring_buffer" "$d/ring"
ln -s "$root/$input/musl_compare" "$d/compare"
gcc "${flags[@]}" -DNDEBUG -c "$d/ring/ringbuffer.c" -o "$d/ring.o"
gcc "${flags[@]}" -c examples/hia_filecheck/checksum.c -o "$d/checksum.o"
for op in memcmp bcmp; do
    gcc "${flags[@]}" -ffreestanding -I "$d/compare/platform" -c "$d/compare/$op.c" -o "$d/$op.o"
done
g++ "${flags[@]}" "${link[@]}" -DNDEBUG -std=c++20 -I "$d" examples/hia_legacy_queue/reference.cpp \
    "$d/ring.o" "$d/checksum.o" "$d/memcmp.o" "$d/bcmp.o" -o "$d/cpp.so"
rustc --edition=2021 --crate-type=cdylib -C opt-level=3 -C target-cpu=native -C panic=abort \
    -C lto=fat -C codegen-units=1 examples/hia_legacy_queue/reference.rs -o "$d/rust.so"
gcc -std=c11 -Wall -Wextra -Werror -O3 -march=native "$driver" -ldl -o "$d/queue"
{
    gcc --version|sed -n '1p'
    g++ --version|sed -n '1p'
    rustc --version
    uname -srm
    awk -F': ' '/^model name/ {print $2;exit}' /proc/cpuinfo
} > "$d/versions.txt"
sha256sum "$fixture" examples/hia_filecheck/checksum.{c,h} examples/hia_legacy_queue/{checksum.h,reference.rs,reference.cpp} \
    "$input"/ring_buffer/ringbuffer.{c,h} "$input"/musl_compare/{bcmp.c,memcmp.c,platform/string.h,platform/strings.h} > "$d/sources.sha256"
test -z "$(git status --porcelain)"
cd "$d"
sha256sum *.so before.o after.o agent.json queue > products.sha256
sha256sum -c --status products.sha256
cat versions.txt
