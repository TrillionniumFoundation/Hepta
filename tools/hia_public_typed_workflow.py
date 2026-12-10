"""Select the complete public/typed CI workflow without changing old readers.

The source capture and preparation commands operate on the actual checkout.
Every previous workflow byte is recoverable through the enumerated inverse.
This observer grants no native production, cold or installation qualification.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_public_typed_workflow.py'
WORKFLOW = '.github/workflows/hia-native-source-derivation.yml'
BEFORE = (38204, '9fe00c708a438a8caa369bdd92d333d35917a2837fd80b628db3b8834547eec7')
FINALIZATION = '.github/workflows/hia-native-finalization.yml'
FINALIZATION_BEFORE = (4985, 'd446de473e39e3724226f4a48fb92f3eceefbec577f85b95ec856215de88c134')
ORIGINAL_PREREQUISITE_HEAD = 'a4e7f8dd1eef2c58a1c221e920964e98505c1e66'
ORIGINAL_PREREQUISITE_FIXTURE = 'tests/fixtures/hia_public_typed_workflow_prerequisites_v1.json.gz'
ORIGINAL_PREREQUISITE_FIXTURE_PIN = (38113, 'ad0fa732d2edb6d4c008ed73c91aa4422172bbe68e6d1323385dcc72806f7602')
ORIGINAL_PREREQUISITE_SOURCES_PIN = (130176, '0667fcd3593b048dd7a63ba44815bcb6f6830901e7696fa76011de97d40c896a')
PRODUCER_HEAD = 'cc7edff0f9a79455a87b25fd57d2c0da7e65cc88'
PRODUCER_TREE = '1db55b4097d0d355ec32aa6c39292780bc70b438'
NATIVE_MANIFEST = (193897, '4fcf0ef863a3aeb9a38a74308f76326f3fe389babc3cd89eacac1f451c9d9317')
NATIVE_CONTRACT = (378932, 'd20acb805a6fe528c1d24ade9783ba075a0721a5eaca3933b78471bc7124eece')
PROFILE = 'public-typed-native-source-v1'
OPERATOR_PROFILE = 'public-typed-common-operator-source-v1'
SOURCE_COUNT = 1934
AUTHORITY = (116577, 'b9a17f7b5741ca22b851f0d13cbf779185eb827b5d0d97160192d87d26558c19')
SOURCE_TEST_PREREQUISITES = (
    'attrs==26.1.0', 'jsonschema==4.26.0', 'jsonschema-specifications==2025.9.1',
    'packaging==26.4', 'pip==25.0.1', 'referencing==0.37.0', 'rpds-py==2026.9.1',
    'setuptools==78.1.1', 'typing_extensions==4.16.0', 'wheel==0.46.3',
    'z3-solver==4.15.4.0',
)
SOURCE_TEST_PREREQUISITES_STEP = (
    b'      - name: Install pinned source test prerequisites\n'
    b'        run: >\n'
    b'          python -B -m pip install --no-deps\n'
    b'          attrs==26.1.0 jsonschema==4.26.0 jsonschema-specifications==2025.9.1\n'
    b'          packaging==26.4 pip==25.0.1 referencing==0.37.0 rpds-py==2026.9.1\n'
    b'          setuptools==78.1.1 typing_extensions==4.16.0 wheel==0.46.3\n'
    b'          z3-solver==4.15.4.0\n'
)
PREVIOUS_DEPENDENCY_STEP = (
    b'      - name: Install declared source gate dependency\n'
    b'        id: source_gate_dependency\n'
    b"        run: python -m pip install --disable-pip-version-check 'jsonschema==4.26.0'\n"
)
WATCHES = (
    SELF, 'tools/qualify_hia_public_typed_source_controls.py',
    'tests/test_hia_public_typed_source_workflow.py',
    ORIGINAL_PREREQUISITE_FIXTURE,
    'tools/hia_public_typed_source_profile.py',
    'tools/hia_public_typed_native_prepare.py',
    'tools/hia_public_typed_source_history.py',
    'tools/generate_hia_public_typed_source_history.py',
    'tools/hia_public_typed_source_derivation.py',
    'tools/export_hia_public_typed_bootstrap.py',
    'tools/derive_hia_public_typed_publication.py',
    'tools/author_hia_public_typed_native_distribution_frontend.py',
    'tests/test_hia_public_typed_source_profile.py',
    'tools/hia_public_typed_native_contract_production.py',
    'tests/test_hia_public_typed_native_contract_production.py',
    'tools/hia_public_typed_native_package_successor.py',
    'tools/generate_hia_public_typed_native_package_successor.py',
    'tests/test_hia_public_typed_native_package_successor.py',
    'tools/hia_public_typed_produced_package_successor.py',
    'tools/generate_hia_public_typed_produced_package_successor.py',
    'tests/test_hia_public_typed_produced_package_successor.py',
    'tests/fixtures/hia_public_typed_produced_package_source_successor_v1.json',
    'docs/hia_public_typed_native_package_evidence/native-contract-production.json.gz',
    'tests/fixtures/hia_public_typed_source_history_v1.json',
    'tests/fixtures/hia_public_typed_source_history_v2.json',
    'tests/fixtures/hia_public_typed_native_package_source_successor_v1.json',
    'docs/HIA_PUBLIC_SELFHOST_CONTAINER.json',
    'examples/hia_bootstrap/core_cli/source_input.hepta',
    'examples/hia_bootstrap/core_public_json_cli_packer.hepta',
    'examples/hia_bootstrap/core_public_json_frontend.hepta',
    'examples/hia_bootstrap/core_public_release_packer.hepta',
    'examples/hia_bootstrap/core_public_selfhost_owner.hepta',
    'examples/hia_bootstrap/core_public_selfhost_owner_packer.hepta',
    'examples/hia_bootstrap/release_stage_public_selfhost.hiastd',
    'examples/hia_bootstrap/worker_candidate_typed.hepta',
    'tools/hia_public_selfhost_owner.S',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable workflow bytes required')
    return len(raw), sha256(raw).hexdigest()


def actual_source_controls_job():
    """Run only the newly added current-domain suite in its own parallel job."""
    setup = SOURCE_TEST_PREREQUISITES_STEP.replace(
        b'Install pinned source test prerequisites',
        b'Install pinned actual source control prerequisites')
    return (
        b'\n  public-typed-current-source-controls:\n'
        b'    runs-on: ubuntu-24.04\n'
        b'    timeout-minutes: 20\n'
        b'    steps:\n'
        b'      - uses: actions/checkout@v4\n'
        b'        with:\n'
        b'          ref: ${{ github.sha }}\n'
        b'      - uses: actions/setup-python@v5\n'
        b'        with:\n'
        b"          python-version: '3.12.14'\n"
        + setup +
        b'      - name: Check the complete actual public and typed source bindings\n'
        b'        shell: bash\n'
        b'        run: |\n'
        b'          set -euo pipefail\n'
        b'          python -B tools/run_hia_unittest_gate.py \\\n'
        b'            tests.test_hia_public_typed_source_profile \\\n'
        b'            tests.test_hia_public_typed_native_contract_production \\\n'
        b'            tests.test_hia_public_typed_produced_package_successor \\\n'
        b'            tests.test_hia_public_typed_source_workflow \\\n'
        b'            2>&1 | tee "$RUNNER_TEMP/hia-public-typed-current-source-controls.log"\n'
        b'      - name: Preserve the complete actual source control outcome\n'
        b'        uses: actions/upload-artifact@v4\n'
        b'        if: always()\n'
        b'        with:\n'
        b'          name: hia-public-typed-source-controls-${{ github.sha }}-${{ github.run_attempt }}\n'
        b'          path: ${{ runner.temp }}/hia-public-typed-current-source-controls.log\n'
        b'          retention-days: 14\n'
        b'          if-no-files-found: error\n'
    )


def edits():
    marker = b"      - 'tools/hia_background_bridge_generation_derivation.py'\n"
    watches = b''.join(("      - '" + name + "'\n").encode() for name in WATCHES)
    old_authority = (
        b"          assert captured_profile == {'name': 'current-package-rank-status-1912-v1', 'paths': 1912,\n"
        b"          'complete_authority': {'bytes': 115217, 'sha256': '9c91ed2a76c82c997815ff449ad5e5a47f5cc1806ecff1e549027675b6d2809f'}}\n"
    )
    new_authority = (
        "          assert captured_profile == {'name': '" + PROFILE + "', 'paths': " + str(SOURCE_COUNT) + ",\n"
        "          'complete_authority': {'bytes': " + str(AUTHORITY[0]) + ", 'sha256': '" + AUTHORITY[1] + "'}}\n"
    ).encode()
    control = b'tools/qualify_hia_public_typed_source_controls.py'
    fixture = b'--fixture "$HIA_DERIVATION/public-typed-retained-controls"'
    receipt = b'--pin "${{ steps.public_typed_retained_controls.outputs.sha256 }}"'
    prepare_marker = b'      - name: Qualify both endian source transforms and descriptor custody\n'
    prepare_step = (
        b'      - name: Recover and bind the complete retained source controls\n'
        b'        id: public_typed_retained_controls\n'
        b'        shell: bash\n'
        b'        run: |\n'
        b'          set -euo pipefail\n'
        b'          python -B ' + control + b' prepare \\\n'
        b'            --source "$GITHUB_WORKSPACE" --output "$HIA_DERIVATION/public-typed-retained-controls" \\\n'
        b'            --github-output "$GITHUB_OUTPUT"\n'
    )
    frame = (
        b'          python -I -B -X "pycache_prefix=$HIA_DERIVATION/digest-memo-empty-cache" - <<\'PY_FRAME\' \\\n'
        b'            2>&1 | tee "$HIA_DERIVATION/digest-memo-native-frame.log"\n'
        b'          import os, runpy, sys\n'
        b'          from pathlib import Path\n'
        b"          source = Path(os.environ['GITHUB_WORKSPACE'])\n"
        b"          output = Path(os.environ['HIA_DERIVATION'])\n"
        b'          sys.path.insert(0, str(source))\n'
        b"          sys.argv = ['tools.qualify_hia_cold_driver_frame',\n"
        b"                      '--bootstrap', str(output / 'original-roots'),\n"
        b"                      '--output', str(output / 'digest-memo-native-frame'),\n"
        b"                      '--mode', 'current-source-compiler']\n"
        b"          runpy.run_module('tools.qualify_hia_cold_driver_frame', run_name='__main__')\n"
        b'          PY_FRAME\n'
    )
    return (
        (marker, marker + watches, 1),
        (PREVIOUS_DEPENDENCY_STEP, SOURCE_TEST_PREREQUISITES_STEP, 1),
        (b'tools/hia_current_source_derivation.py capture-inputs',
         b'tools/hia_public_typed_source_derivation.py capture-inputs', 1),
        (b'--authority-profile current-package-rank-status-1912-v1',
         ('--authority-profile ' + PROFILE).encode(), 2),
        (b'tools/hia_background_bridge_native_prepare.py ',
         b'tools/hia_public_typed_native_prepare.py ', 1),
        (b'            --native-source-profile current-package-rank-status-1912-v1 \\\n',
         ('            --native-source-profile ' + PROFILE + ' \\\n'
          '            --common-operator-profile ' + OPERATOR_PROFILE + ' \\\n').encode(), 1),
        (b'from tools.hia_background_bridge_source_derivation import validate_preparation_selection',
         b'from tools.hia_public_typed_source_derivation import validate_preparation_selection', 2),
        (b"prep['source_count'] == 1912", b"prep['source_count'] == 1934", 1),
        (old_authority, new_authority, 1),
        (b'tools/hia_generation_source_derivation.py capture-products',
         b'tools/hia_public_typed_source_derivation.py capture-products', 1),
        (b'tools/author_hia_native_distribution_frontend.py ',
         b'tools/author_hia_public_typed_native_distribution_frontend.py ', 1),
        (b'tools/export_hia_borrowed_u64_bootstrap.py ',
         b'tools/export_hia_public_typed_bootstrap.py ', 1),
        (b'          python -B tools/run_hia_unittest_gate.py \\\n',
         b'          python -B ' + control + b' gate \\\n'
         b'            --source "$GITHUB_WORKSPACE" ' + fixture + b' \\\n'
         b'            ' + receipt + b' -- \\\n', 4),
        (b'tools/qualify_hia_background_bridge_generation_controls.py --source ',
         control + b' bridge-controls ' + fixture + b' ' + receipt + b' --source ', 1),
        (b'tools/hia_generation_source_derivation.py retained-controls \\\n',
         control + b' generation-controls \\\n'
         b'            ' + fixture + b' ' + receipt + b' \\\n', 1),
        (b'tools/qualify_hia_generation_source_derivation.py \\\n',
         control + b' generation-qualification \\\n'
         b'            ' + fixture + b' ' + receipt + b' \\\n', 1),
        (frame, b'          python -I -B ' + control + b' frame-current \\\n'
         b'            --source "$GITHUB_WORKSPACE" ' + fixture + b' \\\n'
         b'            ' + receipt + b' --output "$HIA_DERIVATION" \\\n'
         b'            2>&1 | tee "$HIA_DERIVATION/digest-memo-native-frame.log"\n', 1),
        (prepare_marker, prepare_step + prepare_marker, 1),
        (b'      - name: Qualify digest memo sources and the complete current native frame\n',
         b'      - name: Check retained digest memo sources and the complete original native frame\n', 1),
    )


def choose_workflow(before):
    require(pin(before) == BEFORE, 'complete retained source workflow differs')
    require(len(set(WATCHES)) == len(WATCHES), 'public/typed workflow watches repeat')
    for name in WATCHES:
        require(("      - '" + name + "'\n").encode() not in before,
                'public/typed workflow watch is already present: ' + name)
    raw = before
    for old, new, count in edits():
        require(raw.count(old) == count, 'complete workflow selection anchor differs')
        raw = raw.replace(old, new)
    restored = raw
    for old, new, count in reversed(edits()):
        require(restored.count(new) == count, 'complete workflow inverse anchor differs')
        restored = restored.replace(new, old)
    require(restored == before, 'entire previous workflow did not replay')
    for pattern in (rb'timeout-minutes: [0-9]+', rb'--kill-after=[^ ]+',
                    rb'--qualification-seconds [0-9]+'):
        require(re.findall(pattern, raw) == re.findall(pattern, before),
                'an original workflow budget changed')
    return raw + actual_source_controls_job()


def workflow_predecessor(raw):
    require(type(raw) is bytes, 'complete workflow input required')
    job = actual_source_controls_job()
    require(raw.endswith(job) and raw.count(job) == 1,
            'one complete independent actual source control job is required')
    before = raw[:-len(job)]
    for old, new, count in reversed(edits()):
        require(before.count(new) == count, 'complete workflow predecessor anchor differs')
        before = before.replace(new, old)
    require(pin(before) == BEFORE and choose_workflow(before) == raw,
            'complete workflow predecessor or forward replay differs')
    return before


def finalization_edits():
    """Select the actual producer pins while retaining the whole old workflow."""
    marker = b"      - 'tools/derive_hia_background_bridge_publication.py'\n"
    watches = b''.join(("      - '" + name + "'\n").encode() for name in WATCHES)
    owner = b'tools/qualify_hia_public_typed_source_controls.py'
    fixture = b'--fixture "$HIA_FINALIZATION-retained-controls"'
    receipt = b'--pin "${{ steps.public_typed_retained_controls.outputs.sha256 }}"'
    original_gate = (
        b'          python -I -B tools/run_hia_unittest_gate.py \\\n'
        b'            tests.test_hia_background_bridge_feedback \\\n'
        b'            tests.test_hia_background_bridge_successor \\\n'
        b'            tests.test_hia_background_bridge_publication\n'
    )
    recovered_gate = (
        b'          python -I -B ' + owner + b' finalization-gate \\\n'
        b'            --source "$GITHUB_WORKSPACE" ' + fixture + b' \\\n'
        b'            ' + receipt + b'\n'
    )
    prepare_marker = b'      - name: Check current bridge receipt and refusal controls\n'
    prepare = (
        b'      - name: Recover and bind the complete retained publication controls\n'
        b'        id: public_typed_retained_controls\n'
        b'        shell: bash\n'
        b'        run: |\n'
        b'          set -euo pipefail\n'
        b'          python -I -B ' + owner + b' prepare \\\n'
        b'            --source "$GITHUB_WORKSPACE" --output "$HIA_FINALIZATION-retained-controls" \\\n'
        b'            --github-output "$GITHUB_OUTPUT"\n'
        b'      - name: Check the complete actual public and typed source bindings\n'
        b'        shell: bash\n'
        b'        run: |\n'
        b'          set -euo pipefail\n'
        b'          python -I -B tools/run_hia_unittest_gate.py \\\n'
        b'            tests.test_hia_public_typed_source_profile \\\n'
        b'            tests.test_hia_public_typed_native_contract_production \\\n'
        b'            tests.test_hia_public_typed_produced_package_successor \\\n'
        b'            tests.test_hia_public_typed_source_workflow\n'
    )
    old_command = (
        b'          python -I -B tools/derive_hia_background_bridge_publication.py \\\n'
        b'            --source "$GITHUB_WORKSPACE" \\\n'
        b'            --expected-head "$HIA_EXPECTED_HEAD" \\\n'
        b'            --output "$HIA_FINALIZATION"\n'
    )
    new_command = (
        b'          python -I -B tools/derive_hia_public_typed_publication.py derive \\\n'
        b'            --source "$GITHUB_WORKSPACE" \\\n'
        b'            --expected-head "$HIA_EXPECTED_HEAD" \\\n'
        b'            --output "$HIA_FINALIZATION" \\\n'
        + ('            --native-manifest-bytes ' + str(NATIVE_MANIFEST[0]) + ' \\\n').encode()
        + ('            --native-manifest-sha256 ' + NATIVE_MANIFEST[1] + ' \\\n').encode()
        + ('            --native-contract-bytes ' + str(NATIVE_CONTRACT[0]) + ' \\\n').encode()
        + ('            --native-contract-sha256 ' + NATIVE_CONTRACT[1] + '\n').encode()
    )
    archive = (
        b'              if portable.is_dir():\n'
        b"                  tar.add(portable, arcname='portable', recursive=True)\n"
    )
    retained_archive = archive + (
        b"              retained = root.with_name(root.name + '-retained-controls')\n"
        b'              if retained.is_dir():\n'
        b"                  tar.add(retained, arcname='retained-controls', recursive=True)\n"
    )
    return (
        (marker, marker + watches, 1),
        (original_gate, recovered_gate, 1),
        (prepare_marker, prepare +
         b'      - name: Check the complete retained bridge receipt and refusal controls\n', 1),
        (old_command, new_command, 1),
        (b"'schema': 'hepta.hia.background-bridge-publication-ci-outcomes.v1'",
         b"'schema': 'hepta.hia.public-typed-publication-ci-outcomes.v1'", 1),
        (archive, retained_archive, 1),
        (b"          python -m pip install --disable-pip-version-check 'jsonschema==4.26.0'\n",
         b'          python -B -m pip install --no-deps ' +
         ' '.join(SOURCE_TEST_PREREQUISITES).encode() + b'\n', 1),
    )


def choose_finalization_workflow(before):
    require(pin(before) == FINALIZATION_BEFORE,
            'complete retained publication workflow differs')
    raw = before
    for old, new, count in finalization_edits():
        require(raw.count(old) == count, 'complete publication selection anchor differs')
        raw = raw.replace(old, new)
    restored = raw
    for old, new, count in reversed(finalization_edits()):
        require(restored.count(new) == count, 'complete publication inverse anchor differs')
        restored = restored.replace(new, old)
    require(restored == before, 'entire prior publication workflow did not replay')
    for pattern in (rb'timeout-minutes: [0-9]+', rb'--depth=[0-9]+',
                    rb'retention-days: [0-9]+'):
        require(re.findall(pattern, raw) == re.findall(pattern, before),
                'an original publication budget or retention changed')
    return raw


def finalization_predecessor(raw):
    require(type(raw) is bytes, 'complete publication workflow input required')
    before = raw
    for old, new, count in reversed(finalization_edits()):
        require(before.count(new) == count, 'complete publication predecessor anchor differs')
        before = before.replace(new, old)
    require(pin(before) == FINALIZATION_BEFORE and choose_finalization_workflow(before) == raw,
            'complete publication predecessor or forward replay differs')
    return before
