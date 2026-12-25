#!/usr/bin/env bash
set -euo pipefail
umask 077
ulimit -c 0
test "$#" = 2 || { echo 'usage: bash measure.sh BUILD_DIR NEW_RESULTS_DIR' >&2; exit 2; }
d=$(realpath "$1")
out=$(realpath -m "$2")
mkdir -m700 "$out"
cd "$d"
sha256sum --check --status products.sha256
for order in 0 1 2 3; do
    LC_ALL=C ./queue "$order" ./before.so ./after.so ./cpp.so ./rust.so > "$out/samples$order.csv"
    test "$(wc -l < "$out/samples$order.csv")" = 384
    sha256sum --check --status products.sha256
    echo "verified load order $order"
done
cp versions.txt receipt.json sources.sha256 products.sha256 "$out/"
cd "$out"
sha256sum *.csv versions.txt receipt.json sources.sha256 products.sha256
