#!/usr/bin/env bash
# Run from the source root. All writes go to a fresh private output tree.
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1
: "${SEED:?Set SEED to the reviewed executable compiler}"
: "${CHECK_PYTHON:?Set CHECK_PYTHON to the packaging and solver interpreter}"
exp=experiments/hia_native_publisher
work=$(mktemp -d)
printf 'Output directory %s\n' "$work"
mkdir "$work"/{home,tmp}
export HOME="$work/home" TMPDIR="$work/tmp" PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
export SOURCE_DATE_EPOCH=1767225600
cp -- "$SEED" "$work/compiler"
chmod 500 "$work/compiler"
seed="$work/compiler"
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
test "$(sha256sum "$seed" | cut -c1-64)" = "$pin"
make source
cold="$work/cold1.json"
python3 -B tools/replay_hia_selfhost_cold.py --output "$cold"
compiler=$(python3 -B -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS"
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$cold")
common=(--compiler "$compiler" --cold-report "$cold")
for mode in builder v2 v1; do
    opt=()
    case "$mode" in
      builder) opt=(--native-source-envelope --native-runtime-manifest) ;;
      v2) opt=(--native-source-envelope) ;;
    esac
    python3 -I -B tools/build_hia_source_build.py "${common[@]}" --native-compiler "$seed" \
        --native-compiler-sha256 "$pin" "${opt[@]}" --output "$work/$mode"
done
record="$work/builder/build.json"
sha=$(sha256sum "$record" | cut -c1-64)
selected=(--source-builder-manifest "$record" --source-builder-manifest-sha256 "$sha")
python3 -I -B tools/build_hia_artifact_publication.py "${common[@]}" --output "$work/ordinary"
python3 -I -B tools/build_hia_artifact_publication.py "${common[@]}" "${selected[@]}" --output "$work/selected"
v2="$work/v2/build.json"
python3 -I -B tools/build_hia_artifact_publication.py "${common[@]}" --source-builder-manifest "$v2" \
    --source-builder-manifest-sha256 "$(sha256sum "$v2" | cut -c1-64)" --output "$work/envelopes"
for file in hia-artifact policy.image.bin packer.image.bin sha256.image.bin; do
    cmp "$work/ordinary/$file" "$work/selected/$file"
    cmp "$work/ordinary/$file" "$work/envelopes/$file"
    sha256sum "$work/selected/$file"
done
cmp "$work/ordinary/publication-pack.input.bin" "$work/selected/native-pack/frame/stdout.bin"
for kind in release_install release_selection; do
    opt=()
    if [ "$kind" = release_install ]; then opt=(--native-pack); fi
    python3 -B -m "tools.build_hia_$kind" "${common[@]}" "${selected[@]}" "${opt[@]}" --output "$work/$kind"
done
python3 -I -B "$exp/audit.py" "$work" > "$work/report.json"
python3 -I -B "$exp/ledger.py" "$work" > "$work/ledger.json"
(
    export HEPTA_HIA_RELEASE_INSTALL_COLD_REPORT="$cold"
    export HEPTA_HIA_RELEASE_SELECTION_COLD_REPORT="$cold"
    export HEPTA_HIA_RELEASE_INSTALL_SOURCE_BUILDER_MANIFEST="$record"
    export HEPTA_HIA_RELEASE_INSTALL_SOURCE_BUILDER_SHA256="$sha"
    export HEPTA_HIA_RELEASE_INSTALL_NATIVE_PACK=1
    export HEPTA_HIA_RELEASE_SELECTION_SOURCE_BUILDER_MANIFEST="$record"
    export HEPTA_HIA_RELEASE_SELECTION_SOURCE_BUILDER_SHA256="$sha"
    export HEPTA_HIA_RELEASE_INSTALL_OBSERVATIONS="$work/inst-tests"
    export HEPTA_HIA_RELEASE_SELECTION_OBSERVATIONS="$work/sel-tests"
    python3 -B -m unittest -v tests.test_hia_publication_build tests.test_hia_runtime_manifest tests.test_hia_source_envelope \
        tests.test_hia_release_native_pack \
        tests.test_hia_release_install tests.test_hia_release_selection tests.test_hia_release_selection_review
) > "$work/kern.out" 2> "$work/kern.err" &
release_test_pid=$!
(
HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON" "$CHECK_PYTHON" -B \
    tools/qualify_hia_machine_encoding_native_callers.py --cold-report "$cold" \
    --evidence "$work/qualified-z3" --source-builder-manifest "$record" --source-builder-manifest-sha256 "$sha"
) &
encoder_test_pid=$!
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON"
for group in publisher worker selfhost wheel; do
    python=python3
    if [ "$group" = wheel ]; then python="$CHECK_PYTHON"; fi
    "$python" -I -B "$exp/consumers.py" "$work" "$group" > "$work/$group.json" 2> "$work/$group.err"
done
wait "$release_test_pid"
wait "$encoder_test_pid"
python3 -I -B "$exp/test_report.py" "$work" > "$work/tests.json"
cat "$work/report.json" "$work/tests.json"
