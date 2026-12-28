# Standalone HIA release-tool construction

Both opt-in builds consume the current cold-bound HIA source builder. HIA
compiles the original release roles, generates an executable-profile copy
of the original packer, creates the exact pack input and emits the final
ELF. The CLI packer body must match the original source. Role echoes,
helper identities, final executable identities and the original source
readbacks are mandatory. The source builder's input package and receipt
handling remain hosted.

The tested tree was `39e8a3193cb8304c5e737bab6939ea13c3948d98`, based on
`79da56d7aa40f0f1caa4a3ee5615472a33da6b57` before these experiment files.
The current native compiler bootstrapped the source builder from scratch.
All 11 cold checks passed under the original 180 second limit. Across the
two selected builds the audit observed 17 sealed HIA executions and zero
Python compile or pack children. It blocked the old invocation functions
and compared each role, the entire intermediate frame and the two ELF
files with the ordinary builds. Both series of nine negative controls
refused before publication. These include changing the final native return,
a role image or a builder manifest while the last child runs.

`report.json` is the direct audit output. `tests.json` records the 56 unique
passing tests and hashes of the independent private kernel observations.
The tests exercise private release roots only. The four fixture files
contain 181 observations, including real contention, interrupted operations,
lost acknowledgements, readback, activation and rollback. Four additional
tests were rerun on the pre-existing hosted and source-builder installer
routes. Default selection, live deployments and authorization are unchanged.

## Reproduction

Start in the Linux x86-64 source root with the usual project prerequisites,
strace, GNU binutils and a private filesystem supporting O_TMPFILE. Set
`SEED` to the reviewed executable HIA compiler. Leave other HIA selectors
unset. The output directory retains command responses and the original
positive and negative observations.

```bash
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
out=$(mktemp -d)
make source
cold="$out/cold1.json"
python3 -B tools/replay_hia_selfhost_cold.py --output "$cold"
compiler=$(python3 -B -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS"
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$cold")
common=(--cold-report "$cold" --compiler "$compiler")
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
cp "$SEED" "$out/compiler"
chmod 500 "$out/compiler"
python3 -I -B tools/build_hia_source_build.py "${common[@]}" --output "$out/builder" \
  --native-compiler "$out/compiler" --native-compiler-sha256 "$pin"
record="$out/builder/build.json"
sha=$(sha256sum "$record" | cut -c1-64)
selected=(--source-builder-manifest "$record" --source-builder-manifest-sha256 "$sha")
for kind in install selection; do
  extra=()
  if [ "$kind" = install ]; then extra=(--native-pack); fi
  python3 -I -B "tools/build_hia_release_$kind.py" "${common[@]}" "${selected[@]}" \
    "${extra[@]}" --output "$out/$kind"
  python3 -I -B "tools/build_hia_release_$kind.py" "${common[@]}" --output "$out/$kind-original"
done
python3 -I -B tools/build_hia_release_install.py "${common[@]}" "${selected[@]}" --output "$out/install-core"
python3 -I -B experiments/hia_native_release_pack/audit.py "$out" > "$out/report.json"
export HEPTA_HIA_RELEASE_INSTALL_COLD_REPORT="$cold"
export HEPTA_HIA_RELEASE_SELECTION_COLD_REPORT="$cold"
export HEPTA_HIA_RELEASE_INSTALL_SOURCE_BUILDER_MANIFEST="$record"
export HEPTA_HIA_RELEASE_INSTALL_SOURCE_BUILDER_SHA256="$sha"
export HEPTA_HIA_RELEASE_INSTALL_NATIVE_PACK=1
export HEPTA_HIA_RELEASE_SELECTION_SOURCE_BUILDER_MANIFEST="$record"
export HEPTA_HIA_RELEASE_SELECTION_SOURCE_BUILDER_SHA256="$sha"
export HEPTA_HIA_RELEASE_INSTALL_OBSERVATIONS="$out/inst-tests"
export HEPTA_HIA_RELEASE_SELECTION_OBSERVATIONS="$out/sel-tests"
python3 -B -m unittest -v tests.test_hia_release_native_pack tests.test_hia_release_install \
  tests.test_hia_release_selection tests.test_hia_release_selection_review
cat "$out/report.json"
```

The test uses a digest of the freshly built local fixture. Production use
requires the operator's independently trusted digest. Audit child counts
apply to the selected construction paths. Existing startup, admission,
verification, publication and test harnesses still include hosted code.
