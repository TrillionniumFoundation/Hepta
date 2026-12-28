# Construct the first source builder from an executable HIA compiler

The reviewed seed is the Linux x86-64 HIA compiler command with SHA256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
It is distinct from the admitted flat compiler. The provenance check
requires an exact self-rebuild of that command and exact reproduction of
the cold compiler. The first source builder is compiled and packed without
loading an existing source builder. Native bootstrap commands construct
both executable-profile sources, all role records, the original source
bundle, the three-image frame and the first ELF.

The product driver retains the complete current cold gate, sealed execution,
readback, no-replace publication and operator-selected authority. The
standalone comparison separately traces a shell run with only HIA producers
and standard file, time-limit and checksum utilities. Each HIA process gets
an empty PATH. It reads no old builder. The shell never installs, publishes
or activates any result. Its changed-source fixture is prepared outside the
trace and independently compared against the existing mutation oracle.

## Observations

The isolated product tree was `79da56d7aa40f0f1caa4a3ee5615472a33da6b57`,
based on `aacf3135ddafd1a479376256ec2f4299fd5505bb` before adding this
experiment. The original contract passed all 11 cold checks in 75.490 s.
All 29 source-builder tests passed. The independent audit observed 17
sealed HIA bootstrap commands followed by two native build and pack checks.
It blocked the hosted construction functions and exercised 17 refusals.
The two build paths produced identical executable, source kit, policy and
packer bytes. Publication receipts retain distinct actual inode identities.

All three normal source-kit generations reproduced the first builder.
Changing the reviewed compiler wrapper allocation from 64 to 80 produced
a different executable at M1, then equal M2 and M3 executables. All six
embedded compiler hashes matched the original and changed cold series.
Both cross-series source-kit pack attempts refused with exit 19. The
machine encoder, CLI companions and release installer consumed the new
builder through the existing pinned selector. All 79 checked encoder tests
passed. Private artifact paths and process identifiers are omitted from
`report.json`. This evidence covers a fixed bootstrap profile. The seed,
kernel, hosted admission and filesystem publication remain trusted.

## Reproduction

Use the source root on Linux x86-64 with GNU binutils, strace and a private
filesystem supporting O_TMPFILE. Set `SEED` to the absolute reviewed HIA
compiler executable path. Set `CHECK_PYTHON` to the absolute path of the
offline Python environment with packaging prerequisites and Z3 4.15.4.
The recorded run used CPython 3.14.4 for source builds and 3.12.16 for the
solver-bound checks. Keep HIA selectors unset initially.

```bash
set -eu
umask 022
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1 SOURCE_DATE_EPOCH=1767225600
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
out=$(mktemp -d)
exp="$PWD/experiments/hia_source_builder_initial"
cp "$SEED" "$out/compiler"
chmod 500 "$out/compiler"
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
test "$(sha256sum "$out/compiler" | cut -c1-64)" = "$pin"
make source
cold="$out/cold1.json"
python3 -B tools/replay_hia_selfhost_cold.py --output "$cold"
flat=$(python3 -B -c 'import json,sys
r=json.load(open(sys.argv[1]))
assert r["status"]=="COLD_SELFHOST_REPLAY_PASS"
print(json.load(open(r["nested_report"]))["generations"][-1]["produced_image"])' "$cold")
common=(--compiler "$flat" --cold-report "$cold")
python3 -I -B tools/build_hia_source_build.py "${common[@]}" --output "$out/builder" \
  --native-compiler "$out/compiler" --native-compiler-sha256 "$pin"
python3 -I -B tools/build_hia_source_build.py "${common[@]}" --output "$out/classic"
HEPTA_HIA_SOURCE_BUILD_COLD_REPORT="$cold" \
HEPTA_HIA_SOURCE_BUILD_NATIVE_COMPILER="$out/compiler" \
HEPTA_HIA_SOURCE_BUILD_NATIVE_COMPILER_SHA256="$pin" \
HEPTA_HIA_SOURCE_BUILD_OBSERVATIONS="$out/observations" \
  python3 -B -m unittest -v tests.test_hia_source_build_bootstrap \
  tests.test_hia_source_build tests.test_hia_source_build_entrypoint
python3 -B -c 'from tools.qualify_hia_selfhost import mutate_compiler,SOURCE
import sys
sys.stdout.buffer.write(mutate_compiler(SOURCE.read_bytes()))' > "$out/mutated.hepta"
strace -f -qq -e trace=execve,execveat,connect -s 240 -o "$out/standalone1.trace" \
  /bin/bash "$exp/standalone.sh" "$PWD" "$out/compiler" "$out/mutated.hepta" "$out/standalone1"
record="$out/builder/build.json"
digest=$(sha256sum "$record" | cut -c1-64)
selected=(--source-builder-manifest "$record" --source-builder-manifest-sha256 "$digest")
for name in machine_encoding cli_native release_install; do
  python3 -B -m "tools.build_hia_$name" "${common[@]}" "${selected[@]}" --output "$out/$name"
done
HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON" \
  "$CHECK_PYTHON" -B tools/qualify_hia_machine_encoding_native_callers.py \
  --cold-report "$cold" --evidence "$out/checked" "${selected[@]}"
python3 -I -B "$exp/audit.py" "$out" > "$out/report.json"
cat "$out/report.json"
```

The fixture uses the local publication's digest for subsequent comparisons.
An operator must obtain any production pin through their trusted process.
