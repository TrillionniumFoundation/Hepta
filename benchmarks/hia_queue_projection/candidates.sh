#!/usr/bin/env bash
set -euo pipefail
umask 077
ulimit -c 0
test "$#" = 3 || { echo 'usage: bash candidates.sh BASE_BUILD VERIFIED_CANDIDATES NEW_RESULTS_DIR' >&2; exit 2; }
base=$(realpath "$1"); d=$(realpath "$2"); out=$(realpath -m "$3")
mkdir -m700 "$out"
(cd "$base";sha256sum --check --status products.sha256)
cd "$d"
echo "a1cf35392dc7a191eef947678bdc03a42284afedd553b4bed19f6a8728dfbaad  select.o"|sha256sum -c --status
echo "39823b787aa9cd31f8b3428e2d2e8eafb47100cb718d26e7541070aa69fb8f54  mask.o"|sha256sum -c --status
for name in select mask; do
    gcc -shared -Wl,--no-undefined,-z,noexecstack,-z,relro,-z,now,-Bsymbolic "$name.o" -o "$name.so"
done
cp "$base"/{after.so,cpp.so,queue,sources.sha256,versions.txt,receipt.json} .
sha256sum *.so select.o mask.o queue > products.sha256
for order in 0 1 2 3; do
    LC_ALL=C ./queue "$order" ./after.so ./select.so ./mask.so ./cpp.so > "$out/samples$order.csv"
    test "$(wc -l < "$out/samples$order.csv")" = 384
    sha256sum --check --status products.sha256
done
(cd "$base";sha256sum --check --status products.sha256)
cp versions.txt receipt.json sources.sha256 products.sha256 proof.json "$out/"
cd "$out"
sha256sum *.csv versions.txt receipt.json sources.sha256 products.sha256 proof.json
