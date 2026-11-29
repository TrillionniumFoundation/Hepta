# Native Python package distribution

The ordinary PEP 517 wheel now installs the complete Linux x86-64 HIA command
and Worker release. Its executable and data members come from the admitted
native release collection. HIA constructs the replacement wheel dispatcher and
every byte of the wheel ZIP. The build frontend uses Python to select checked
inputs, invoke the native programs and independently read back their results.

The default installed package provides `hia` and the release's companion
programs. It does **not** provide the former `import hepta` Python API. Python
and pip are installation tools; the installed native command entry does not
launch Python or Rust. External tools required by a particular operation, such
as the admitted Clang driver for LLVM compilation, retain their documented
requirements.

## Build or install the default package

Run from a prepared checkout whose source contract and bootstrap inputs match
the selected source. A changed checkout requires fresh complete qualification.
The backend rejects stale source identities and incomplete cold results.

```sh
python3 -m pip wheel --no-deps --wheel-dir ./native-wheels .
python3 -m pip install --no-deps ./native-wheels/hia_core-0.3.0-py3-none-linux_x86_64.whl
hia --version
hia capabilities
```

Omitting `hia.reference-wheel` selects the native distribution. Explicit
`--config-settings hia.reference-wheel=false` selects the same native build
path. An editable installation also installs compiled native programs; editing
HIA source requires a rebuild. Installing a wheel does not activate a running
Worker or grant job execution authority. Those operations retain the native
release's installation, generation, routing and artifact-root checks.

The metadata hook selects the collection profile from the checked source
contract and release-stage catalog. A filename, environment variable or
self-declared format cannot select another wheel profile.

## Explicit Python reference package

Python import API users and historical installed Python QA must select the
reference package explicitly:

```sh
python3 -m pip wheel --no-deps --wheel-dir ./reference-wheels \
  --config-settings hia.reference-wheel=true .
python3 -m pip install --no-deps ./reference-wheels/hia_core-0.3.0-1hiareference-*.whl
```

The reference builder preserves the Python execution path and marks the wheel
as a reference artifact. Reference QA results do not qualify the default native
installation. The selector accepts only the strings `true` and `false`;
editable reference builds are rejected. Keep reference and native installations
in separate environments when comparing their behavior.

## Complete default-call and installation gate

Run this gate after all source changes are committed and the selected native
source contract has been regenerated. The output directory must be new. Use a
private temporary directory on an executable local filesystem with room for
the complete source views, build products and installation checks.

```sh
umask 077
HIA_QUAL_ROOT=$(mktemp -d "$HOME/hia-default-qualification.XXXXXXXX")
mkdir -m 700 "$HIA_QUAL_ROOT/tmp"
TMPDIR="$HIA_QUAL_ROOT/tmp" python3 -B tools/qualify_hia_native_default_distribution.py \
  --source "$PWD" --output "$HIA_QUAL_ROOT/default" \
  --build-default --reuse-cold-for-false
```

The temporary-directory choice does not change any gate deadline, test domain
or required source readback.

The gate calls the actual public `build_wheel` hook twice: first without
configuration, then with explicit `hia.reference-wheel=false`. Both calls
execute the native post-cold construction, complete release build, qualified
wheel dispatcher construction and native ZIP writer. It checks the full ZIP,
member hashes, modes and RECORD; installs each actual wheel with pip; compares
every installed release member; and runs the original seven CLI cases against
the matching standalone release. Native execution traces accompany the results.

With `--reuse-cold-for-false`, only the first call constructs a fresh complete
cold campaign. The second re-admits the same physical compiler generations,
source inventory and report before rebuilding all later products. The report
identifies that reuse explicitly. Omitting this option requires two fresh cold
campaigns. The original cold and ordinary-build deadlines are unchanged.

The retained first work directory is
`OUTPUT/omitted/work-0`. Its `cold.json` binds the original report;
`cold.native-cold/campaign.json` records the preparation, toolchain, native
source export and complete cold run. The actual compiler path comes from
`tools.hia_cold_compiler.read_cold_build_inputs(cold_report).compiler`, which
rechecks the physical cold inputs. Use that admitted path, not a copied binary
selected by name. Post-cold products and their reports are under
`work-0/release`; the native wheel producer report is
`work-0/release/wheel/build.json`.

`--wheel` mode reads back an existing artifact with explicit compiler, cold,
producer-report and standalone CLI inputs. It does not prove that the public
default hook built that artifact. The complete matching Worker business gates,
including job submission and terminal ownership, are separate required
qualification scopes. This guide does not assert that a changed source has
passed those gates.

## Source distributions

`build_sdist` remains a development-source interface. Its archive includes the
authoring and independent reference sources required to rebuild and qualify the
product; those sources are not installed into the default native wheel.
`HIA_SOURCE_DISTRIBUTION.json` binds every packaged file and the historical
origin commit. A build from an unpacked archive checks all those bytes and
creates a new isolated source commit for the actual build. It does not claim
to reconstruct the historical Git commit. The resulting default wheel follows
the same native construction and installation gates.
