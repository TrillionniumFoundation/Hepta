#!/bin/bash
set -euo pipefail
umask 077
unset PYTHONHOME PYTHONPATH PYTHONOPTIMIZE
[[ $# == 4 && $1 == /* && $2 == /* && $3 == /* && $4 == /* ]] || exit 2
seed=$(realpath -e "$2")
cold=$(realpath -e "$3")
work=$(realpath -m "$4")
mkdir -m700 "$work" "$work/tmp"
export TMPDIR=$work/tmp
cd "$1"
test "$(git rev-parse HEAD)" = c3c44092470b22cca50bf97e709bd76947d97232
test -z "$(git status --porcelain)"
sha256sum "$cold" "$seed"
compiler=$(python3 -IB -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert type(cold["wall_elapsed_ns"]) is int and 0<cold["wall_elapsed_ns"]<180_000_000_000
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"])==11 and all(cold["checks"].values())
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$cold")
sha256sum "$compiler"
common=(--compiler "$compiler" --cold-report "$cold")
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
python3 -IB tools/build_hia_source_build.py "${common[@]}" --native-compiler "$seed" --native-compiler-sha256 "$pin" --native-source-envelope --native-runtime-manifest --output "$work/builder" >"$work/stdout"
record="$work/builder/build.json"
sha=$(sha256sum "$record"|cut -c1-64)
selected=(--source-builder-manifest "$record" --source-builder-manifest-sha256 "$sha")
date -u
sha256sum "$record"
python3 -IB tools/build_hia_artifact_publication.py "${common[@]}" "${selected[@]}" --output "$work/artifact" >>"$work/stdout"
sha256sum "$work/artifact/hia-artifact" "$work/artifact/build.json"
python3 -B -c 'from tools.build_hia_json_preflight import build
from pathlib import Path
import sys
out,compiler,cold,manifest,pin=sys.argv[1:]
print(build(Path(out),Path(compiler),Path(cold),candidate="worker-request",source_builder_manifest=Path(manifest),source_builder_manifest_sha256=pin))' "$work/request" "$compiler" "$cold" "$record" "$sha"
sha256sum "$work/request/manifest.json" "$work/request/worker-request.image.bin";cat "$work/request/manifest.json"
test -z "$(git status --porcelain)"
python3 -B - "$work" <<'PY'
from pathlib import Path
import sys,json
from hashlib import sha256
from hepta import hia_native_helpers as h
from hepta.hia_worker_bundle import REQUEST_SELECTOR
work=Path(sys.argv[1])
manifest=work/'request/manifest.json'
assert sha256(manifest.read_bytes()).hexdigest()=="1ad9d7ec152cda020ca4bc6af9ca1841f5ade677616587875b3c45b94a13fabb"
r={'schema':h.SCHEMA,'target':h.TARGET,'abi':h.ABI,'helpers':[{'selector':REQUEST_SELECTOR,'manifest_path':str(manifest),'manifest_sha256':sha256(manifest.read_bytes()).hexdigest()}]}
with open(work/'helpers.json','x') as stream:print(json.dumps(r,sort_keys=True,indent=2),file=stream)
PY
python3 -IB tools/build_hia_worker_report.py "${common[@]}" "${selected[@]}" --helpers-bundle "$work/helpers.json" --output "$work/report"
python3 -IB tools/build_hia_worker_artifact_bundle.py --output "$work/artifact-bundle.json" --base-bundle "$work/report/worker-bundle.json" --artifact-manifest "$work/artifact/build.json"
sha256sum "$work/report"/{manifest.json,wire/*.image.bin,policy/*.image.bin,worker-bundle.json} "$work/artifact-bundle.json"
date -u
cd "$work"
sha256sum --quiet -c - <<'PINS'
9a2b309742fa705a10367a5bfa4529d1238a0f922ccacc6c916405192ad8b613  artifact/hia-artifact
1ad9d7ec152cda020ca4bc6af9ca1841f5ade677616587875b3c45b94a13fabb  request/manifest.json
c4f14ee85785990e52909a43e5426ccae9c048f1dc336a3e24d431ec255b5f2a  request/worker-request.image.bin
9010661e8596540f15a93f5d749fee32536e68b87151591b8c1da237b0697cc4  report/manifest.json
5398e4650793378075bc0eb2297669fa606a6f886e5c604fe71810abc11d5bab  report/wire/json-wire.image.bin
5bb1aec5392376873df962ce1dcbfa68108e6a530392e04cef7935e787b59143  report/policy/worker-report.image.bin
PINS
sha256sum artifact-bundle.json
