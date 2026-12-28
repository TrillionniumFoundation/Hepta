#!/bin/bash
# Prepare a private copy of the original driver with one program substitution.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 4 && $1 == /* && $2 == /* && $3 == /* && $4 == /* ]]
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
ref=$1/experiments
root=$2
tools=$3
base=$4
mkdir -m 700 "$base"
mkdir -m 700 "$base/stream" "$base/hia_workspace_frontend"
cd "$base"
for f in stream.sh observe.py domain.txt frame.hepta generate.py; do
    cp -- "$ref/hia_workspace_stream/$f" "stream/$f"
done
sha256sum --check --status - <<EOF
0ea573a14ab083bb3ad51b2819809d422df04d4281ce8c952ca6492552adab63  stream/observe.py
2e4ccf0c0f5053a21984044f337a7042bd6c3bdc03b81832e2dc699328905e1b  stream/stream.sh
7d64d248e1a0d40237e3e2b22b7fcdd4d9f85641e8955edbb3727a738ba5c842  $here/bulk.hepta
EOF
cp -- "$here/bulk.hepta" hia_workspace_frontend/batch.hepta
sed -i 's/bea68b98eca276771d245dd48a216ed0b7155da6e7b1c0d1c9d8d72540692585/7d64d248e1a0d40237e3e2b22b7fcdd4d9f85641e8955edbb3727a738ba5c842/g' stream/stream.sh
sed -i 's/918a9ce4b2201fa618a305a0c7bb58620e78b4fa5c8a549a2c6b1f22da54e135/39eb9f644ca76bced8ea400d74db378e11dbc6ca472180f16c2737946ece5515/g' stream/stream.sh stream/observe.py
strace -o "$base/evidence" -f -qq -s 180 -e trace=execve,execveat,connect \
    /bin/bash "$base/stream/stream.sh" "$root" "$tools" "$base.out" > out.log 2> out.err
python3 -IB "$base/stream/observe.py" "$base" "$tools" "$ref/hia_workspace_writer/results.json" > stream.json
sha256sum stream.json
