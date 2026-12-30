#!/bin/bash
# Trusted pinned checkouts and private build directories only.
set -euo pipefail
umask 077
[[ $# == 5 ]] || exit 64
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
base=$(realpath -e -- "$2")
build=$(realpath -e -- "$3")
nominal=$(realpath -e -- "$4")
ledger=$(realpath -e -- "$5")
python_bin=$(realpath -s -- "${PYTHON:-$(command -v python3)}")
scratch=$(mktemp -d)
echo "Evidence directory $scratch"
cd "$scratch"
"$python_bin" -IB "$here/author.py" "$root" | cmp - "$build/shared.hepta"
"$python_bin" -IB "$here/controls.py" "$root" "$build/bin" | cmp - "$here/controls.json"
"$python_bin" -IB "$here/../hia_unified_x64/corpus.py" "$root" "$build/bin" "$ledger" > native-pairs.jsonl
echo "271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681  native-pairs.jsonl" | sha256sum --check --strict
"$python_bin" -IB "$here/corpus.py" "$root" "$build/bin" "$nominal" native-pairs.jsonl objects > products.json
cmp products.json "$here/products.json"
echo "502 input paths checked"
cp -a "$build/bin" .
install -m 500 "$base/normalize" "$base/wide" .
"$python_bin" -IB "$here/../hia_native_byte_exports/check.py" "$root" . | cmp - "$here/abi.json"
"$python_bin" -IB "$here/numeric.py" "$root" bin | cmp - "$here/numeric.json"
echo "Borrowed ABI checks and v6 arithmetic calls passed"
