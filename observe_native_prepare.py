"""Observe one normal native preparation on exact 85fe in an isolated Actions checkout.

Original preseed report bytes and images are retained as inputs. A single
product locator is projected reversibly; no original execution is replayed.
The original prepare module, its eleven calls, and all stage budgets remain.
"""
from pathlib import Path
from copy import deepcopy
import argparse, binascii, gzip, hashlib, importlib.metadata, io, json, os, platform, re, signal
import stat, subprocess, sys, time, traceback, urllib.parse, urllib.request, zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', required=True, type=Path)
parser.add_argument('--audit-root', required=True, type=Path)
parser.add_argument('--evidence', required=True, type=Path)
args = parser.parse_args()
SOURCE = args.source.absolute()
AUDIT = args.audit_root.absolute()
OUT = args.evidence.absolute()
TMP = OUT.parent / 'tmp'
SUPPLIER = OUT / 'inputs'
PREPARATION = OUT / 'preparation'
PRESEED = OUT / 'locator-preseed'
PRESEED_OBSERVATION = SUPPLIER / 'preseed-original-observation.json'
PRESEED_SOURCE = Path('/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1/native-keyword-current-616618-contract-source-v1')
HEAD = '85fe0d59c54c3813f9c774af07c046c852bded25'
TREE = '1be3818cc5a1105033d83e3da533ca8e15b358b3'
PROFILE = 'current-composition-ndu-v1'
SOURCE_PHASE_PROFILE = 'current-source-length-frame-v1'
RUNNER_BRANCH = 'audit/hia-85fe-normal-prepare-actions-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-normal-prepare-85fe.yml', 'observe_native_prepare.py')
SUPPLIER_COMMIT = '9dd7c6befa3f82e305783497b6093e68259e0da9'
SUPPLIER_PREFIX = 'docs/audit/evidence/native-060-actions-preseed-inputs-38b4/'
SUPPLIER_FILES = json.loads("{\"CUSTODY.json\":{\"bytes\":5069,\"sha256\":\"0e62983995892b3ad7a2251a1a796ace2342e07ff0e2833426923f05e57f7f8b\",\"git_blob\":\"e22fa78b0cea9339c768b1d984ee787fdacc15df\"},\"preseed-original-report.json\":{\"bytes\":67621,\"sha256\":\"5f5fd895c51e4497f5ac167ddeaece3ec8a0089ff8b8361446703df657884d13\",\"git_blob\":\"0368f01e716bc52143d41fd834cd7324ca268125\"},\"preseed-original-observation.json\":{\"bytes\":14196,\"sha256\":\"261247e0a63dcfda0b4e2544beeb3b3138f1330178f96cae2085ab0d862a5104\",\"git_blob\":\"604f4a94e033cf8e7848662fb912a9c4e6e3565b\"},\"source-controls/RESULT.json\":{\"bytes\":7319,\"sha256\":\"8fd975c9a1f41c1461c3a8bce33a83e30e952de8928a8bfb28bc2711d7bc9aa1\",\"git_blob\":\"48627c0dcfc2898ea8e6d147deb40643dc9d3eb1\"},\"source-controls/stderr.bin\":{\"bytes\":1828,\"sha256\":\"f3ded08e02fb82314d50696abe8692b8986c67a7e5e56039f2f4415edae52858\",\"git_blob\":\"4808519333c6ebb221c67ca1818e44e9ecea1830\"},\"source-controls/ARTIFACT_READBACK.json\":{\"bytes\":6006,\"sha256\":\"652ba198c92cbbebdbb9bd55309488ee4d63b31161df148a78093a258b254733\",\"git_blob\":\"3b51110914c884a1723d57a0f36f8afdb9c919e6\"},\"products/hia-source-contract\":{\"bytes\":59728,\"sha256\":\"8d695b0ce40adde9ead0c35c7e4e2fc989d6e0c651899a107080ef8c695ed81f\",\"git_blob\":\"f35963df6fc356368deff19d3e566325f8e8f67e\"},\"products/tmp-build-entry-packer\":{\"bytes\":27828,\"sha256\":\"7052ce4a8a44cf84ac2b5b722b12a34600771d47fe893e193866d9ddd428882e\",\"git_blob\":\"689d904b499d30e1099ca12b77a2c4fc46a20c2d\"},\"products/tmp-build-entry-policy\":{\"bytes\":289224,\"sha256\":\"366ae951604b03cbf7ac27b96326e46607c69c664f2bdbd818c7f4760d3a64d1\",\"git_blob\":\"fce56788eea167714cb262eb5802f4072d8030bb\"},\"products/tmp-cold-sha256-flat\":{\"bytes\":97423,\"sha256\":\"78fbaa063ef5b054e2888332242cb2538a93d4af6daa43b080bbe6ada1b3cc80\",\"git_blob\":\"ec50cb1ccd42a653e638453fe2d9c0b227e26351\"},\"products/tmp-source-bootstrap-entry-packer\":{\"bytes\":27828,\"sha256\":\"87c88553a5c93b67504d4005911dcd3b28d49b5d4265fedaa2528f211af8db62\",\"git_blob\":\"75ac3e5bd25efe7712df7be797c1e648348ca1ef\"},\"products/tmp-source-bootstrap-entry-policy\":{\"bytes\":294473,\"sha256\":\"885901388a9f636691e20989061cc30ffaf4cba2ca4f06820a17b6f349cca2cb\",\"git_blob\":\"b8aca7800fcf38280eabce316bf6fe3782782715\"}}")
CURRENT_CONTROL_ARTIFACT = {'bytes': 1802544, 'sha256': '7ad7f74e39ed97af93a9d49d868d94ccc6317dd5bcd3281d7d118f1365159682'}
CURRENT_CONTROL_EXPECTED = json.loads("{\"cleanup_escalation_seconds\": 3, \"cleanup_seconds\": 3, \"command\": [\"/home/runner/work/_temp/hia-85fe-venv/bin/python\", \"-B\", \"tools/run_hia_unittest_gate.py\", \"tests.test_hia_cold_source_phase_plans.ColdExportsSourceLayoutTests\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests\", \"tests.test_hia_cold_source_phase_plans.ColdSourcePhasePlanTests.test_regeneration_is_idempotent_and_preserves_other_54_catalog_entries\", \"tests.test_hia_cold_source_phase_plans.ColdSourcePhasePlanTests.test_mismatched_existing_catalog_is_refused_before_publication\", \"tests.test_hia_cold_source_phase_plans.ColdSourcePhasePlanTests.test_metadata_conflicts_duplicates_and_changed_deadlines_are_not_normalized\", \"tests.test_hia_cold_source_phase_plans.ColdSourcePhasePlanTests.test_development_snapshot_includes_the_actual_authors_and_regression\", \"tests.test_hia_cold_source_phase_plans.ColdCoreSourceReferenceTests.test_changed_source_requires_normal_regeneration_without_writing_on_check\"], \"environment\": {\"cpu_affinity_actual\": [0], \"cpu_affinity_before\": [0, 1, 2, 3], \"cpu_quota_changed\": false, \"dependencies\": [{\"name\": \"attrs\", \"version\": \"26.1.0\"}, {\"name\": \"jsonschema\", \"version\": \"4.26.0\"}, {\"name\": \"jsonschema-specifications\", \"version\": \"2025.9.1\"}, {\"name\": \"pip\", \"version\": \"25.0.1\"}, {\"name\": \"referencing\", \"version\": \"0.37.0\"}, {\"name\": \"rpds-py\", \"version\": \"2026.9.1\"}, {\"name\": \"setuptools\", \"version\": \"78.1.1\"}, {\"name\": \"typing_extensions\", \"version\": \"4.16.0\"}, {\"name\": \"z3-solver\", \"version\": \"4.15.4.0\"}], \"executable\": \"/home/runner/work/_temp/hia-85fe-venv/bin/python\", \"image_os\": \"ubuntu24\", \"image_version\": \"20261129.29.1\", \"logical_cpus\": 4, \"new_memory_limit\": null, \"nice_actual\": 10, \"nice_before\": 0, \"platform\": \"Linux-7.0.0-1020-azure-x86_64-with-glibc2.39\", \"provider\": \"GitHub Actions\", \"python\": \"3.12.12 (main, Oct 10 2025, 01:01:16) [GCC 13.3.0]\", \"repository\": \"TrillionniumFoundation/Hepta\", \"run_attempt\": \"1\", \"run_id\": \"49440512045\", \"runner_arch\": \"X64\", \"runner_os\": \"Linux\", \"selected_cpu\": 0, \"trigger_head\": \"da2b0c7beadeee1d0fcc6d619ca95ad3c4ebb5ee\"}, \"expected_tests\": 19, \"native_authority\": {\"bytes\": 114992, \"changed\": false, \"files\": 1913, \"sha256\": \"0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924\"}, \"native_construct_qualified\": false, \"native_executed\": false, \"original_test_owner\": {\"bytes\": 2142, \"sha256\": \"2db0eb85d2be8d70b2d601287e4e9161c32ae85381a2f8417a6d36d9c24b4437\"}, \"owner_inverse_only_selector_argv\": true, \"passed\": true, \"runner_after\": {\"commit\": {\"bytes\": 523, \"sha256\": \"27b5e91031400ffd7f48d28a9defb4eb0d1f3147732cfee2fbcf619cd74717f9\"}, \"files\": {\".github/workflows/hia-exports-source-85fe.yml\": {\"bytes\": 2843, \"git_blob\": \"1dc486cf661f53ccfcffddf33dcc837d5488189f\", \"git_mode\": \"100644\", \"sha256\": \"21d06e4eec54894f2ebb71c0376e2f195562033d9c25d0cb32ca95cce8bd8b81\"}, \"observe_exports_source.py\": {\"bytes\": 20737, \"git_blob\": \"14040f59a7b78bec94bee1714e906be0f5c20dc4\", \"git_mode\": \"100644\", \"sha256\": \"ce2171df01b54f58da98b3d08355652fedd6de1bf728bb6efac652febea18965\"}}, \"head\": \"da2b0c7beadeee1d0fcc6d619ca95ad3c4ebb5ee\", \"index\": {\"bytes\": 172, \"sha256\": \"addbdc8400832a7fab294d761ac953b1cf4121807722e271758367cb42a8fd4e\"}, \"tree\": \"a27c96426de6b2339cdd17d29f73ca9393d8b62b\"}, \"runner_before\": {\"commit\": {\"bytes\": 523, \"sha256\": \"27b5e91031400ffd7f48d28a9defb4eb0d1f3147732cfee2fbcf619cd74717f9\"}, \"files\": {\".github/workflows/hia-exports-source-85fe.yml\": {\"bytes\": 2843, \"git_blob\": \"1dc486cf661f53ccfcffddf33dcc837d5488189f\", \"git_mode\": \"100644\", \"sha256\": \"21d06e4eec54894f2ebb71c0376e2f195562033d9c25d0cb32ca95cce8bd8b81\"}, \"observe_exports_source.py\": {\"bytes\": 20737, \"git_blob\": \"14040f59a7b78bec94bee1714e906be0f5c20dc4\", \"git_mode\": \"100644\", \"sha256\": \"ce2171df01b54f58da98b3d08355652fedd6de1bf728bb6efac652febea18965\"}}, \"head\": \"da2b0c7beadeee1d0fcc6d619ca95ad3c4ebb5ee\", \"index\": {\"bytes\": 172, \"sha256\": \"addbdc8400832a7fab294d761ac953b1cf4121807722e271758367cb42a8fd4e\"}, \"tree\": \"a27c96426de6b2339cdd17d29f73ca9393d8b62b\"}, \"runner_unchanged\": true, \"schema\": \"hepta.audit.source-exports-layout-actions-source-controls.v1\", \"seconds\": 31.75182164399999, \"source_after\": {\"commit\": {\"bytes\": 673, \"sha256\": \"fe7fe7ca6726e788c51c375860e1285f6897c09287be16ef6ce6c255299b923c\"}, \"files\": 11227, \"head\": \"85fe0d59c54c3813f9c774af07c046c852bded25\", \"index\": {\"bytes\": 1160667, \"sha256\": \"ff047f173aa1c750f2a84e7a6ead9d100e3fdb610669fb583c2b4e811dc3fe38\"}, \"map\": {\"bytes\": 3198984, \"sha256\": \"a2b904fa0aa4b5a74257a8550c9ef8bce2ad27080b3da67aa5efb1a2bbe8dccf\"}, \"map_gzip\": {\"bytes\": 887450, \"sha256\": \"c3733e921d38114d307aa5d85ef359c388560f0b76b47703144fc7d13fd63ce1\"}, \"shallow_checkout\": \"true\", \"source_bytes\": 703601775, \"tree\": \"1be3818cc5a1105033d83e3da533ca8e15b358b3\", \"tree_listing\": {\"bytes\": 1194348, \"sha256\": \"74cbd293acb520d88d72c57537495906810d82a51d4746e4a01289daddb16e14\"}}, \"source_before\": {\"commit\": {\"bytes\": 673, \"sha256\": \"fe7fe7ca6726e788c51c375860e1285f6897c09287be16ef6ce6c255299b923c\"}, \"files\": 11227, \"head\": \"85fe0d59c54c3813f9c774af07c046c852bded25\", \"index\": {\"bytes\": 1160667, \"sha256\": \"ff047f173aa1c750f2a84e7a6ead9d100e3fdb610669fb583c2b4e811dc3fe38\"}, \"map\": {\"bytes\": 3198984, \"sha256\": \"a2b904fa0aa4b5a74257a8550c9ef8bce2ad27080b3da67aa5efb1a2bbe8dccf\"}, \"map_gzip\": {\"bytes\": 887450, \"sha256\": \"c3733e921d38114d307aa5d85ef359c388560f0b76b47703144fc7d13fd63ce1\"}, \"shallow_checkout\": \"true\", \"source_bytes\": 703601775, \"tree\": \"1be3818cc5a1105033d83e3da533ca8e15b358b3\", \"tree_listing\": {\"bytes\": 1194348, \"sha256\": \"74cbd293acb520d88d72c57537495906810d82a51d4746e4a01289daddb16e14\"}}, \"source_bytes\": 703601775, \"source_count\": 11227, \"source_head\": \"85fe0d59c54c3813f9c774af07c046c852bded25\", \"source_only\": true, \"source_tree\": \"1be3818cc5a1105033d83e3da533ca8e15b358b3\", \"source_unchanged\": true, \"test\": {\"echild\": true, \"group_terminal\": true, \"returncode\": 0, \"seconds\": 26.746230365000002, \"skipped\": 0, \"stderr\": {\"bytes\": 4193, \"sha256\": \"ddd0e36926a0c55aa9d031dbf6e2472b14a914cc4ea4ff7ee36f8e8f88e40fc3\"}, \"stdout\": {\"bytes\": 0, \"sha256\": \"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855\"}, \"tests\": 19, \"timeout\": false, \"waitpid\": null}, \"test_methods\": [\"tests.test_hia_cold_source_phase_plans.ColdExportsSourceLayoutTests.test_complete_original_three_plans_are_reproduced_without_execution\", \"tests.test_hia_cold_source_phase_plans.ColdExportsSourceLayoutTests.test_all_current_graph_differences_are_only_source_layout_arguments\", \"tests.test_hia_cold_source_phase_plans.ColdExportsSourceLayoutTests.test_complete_current_helper_bytes_drive_all_layouts_without_a_cache\", \"tests.test_hia_cold_source_phase_plans.ColdExportsSourceLayoutTests.test_unreviewed_inputs_and_missing_or_ambiguous_helpers_are_refused\", \"tests.test_hia_cold_source_phase_plans.ColdExportsSourceLayoutTests.test_normal_check_refuses_stale_plans_without_writes_then_regenerates\", \"tests.test_hia_cold_source_phase_plans.ColdExportsSourceLayoutTests.test_complete_inventory_and_new_development_dependencies_are_declared\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests.test_both_actual_complete_graphs_have_exact_old_and_forward_bytes\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests.test_changed_old_call_budget_and_nonframe_literal_are_refused\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests.test_frame_must_measure_the_same_live_source_and_keep_all_operations\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests.test_recipe_changes_only_the_two_known_node_count_words\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests.test_actual_normalizer_is_explicit_and_idempotent_with_old_default_retained\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests.test_every_actual_plan_and_the_whole_catalog_are_still_required\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests.test_mixed_recipe_counts_changed_deadline_and_changed_metadata_refuse_without_write\", \"tests.test_hia_cold_source_phase_plans.SourceFrameRecipeProfileTests.test_both_public_author_entries_reject_unknown_profile_before_source_access\", \"tests.test_hia_cold_source_phase_plans.ColdSourcePhasePlanTests.test_regeneration_is_idempotent_and_preserves_other_54_catalog_entries\", \"tests.test_hia_cold_source_phase_plans.ColdSourcePhasePlanTests.test_mismatched_existing_catalog_is_refused_before_publication\", \"tests.test_hia_cold_source_phase_plans.ColdSourcePhasePlanTests.test_metadata_conflicts_duplicates_and_changed_deadlines_are_not_normalized\", \"tests.test_hia_cold_source_phase_plans.ColdSourcePhasePlanTests.test_development_snapshot_includes_the_actual_authors_and_regression\", \"tests.test_hia_cold_source_phase_plans.ColdCoreSourceReferenceTests.test_changed_source_requires_normal_regeneration_without_writing_on_check\"], \"test_owner\": {\"bytes\": 2144, \"sha256\": \"676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e\"}, \"test_seconds\": 180, \"whole_cold_qualified\": false, \"whole_native_delivery_qualified\": false}\n")
PREPARATION_OWNER_PIN = {"bytes":1347,"sha256":"70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259","git_blob":"6061d10797997cf847d533a15c8b0ace67f4cc4d"}
EXPECTED_CALL_LABELS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check', 'release-contract-check',
)
if OUT.exists() or TMP.exists():
    raise ValueError('unique preparation evidence and temporary directories must be absent')
os.umask(0o022)
OUT.mkdir(mode=0o700, parents=True)
TMP.mkdir(mode=0o700)
SUPPLIER.mkdir(mode=0o700)
os.environ['TMPDIR'] = str(TMP)
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
os.environ['PYTHONNOUSERSITE'] = '1'
sys.dont_write_bytecode = True
(OUT / 'DRIVER.py').write_bytes(Path(__file__).read_bytes())
started = time.monotonic()
env = dict(os.environ)
env.pop('HIA_ARTIFACT_TOKEN', None)
for key in ('PYTHONPATH', 'PYTHONHOME', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
            'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
    env.pop(key, None)
env.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
           GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
           TMPDIR=str(TMP))

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def git_at(directory, *args, data=None, timeout=30):
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(directory), *args],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=timeout)
    assert result.returncode == 0, (args, result.stderr.decode(errors='replace'))
    return result.stdout

def git(*args, **kwargs):
    return git_at(SOURCE, *args, **kwargs)

def save():
    (OUT / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')

def state(directory):
    return {'head': git_at(directory, 'rev-parse', 'HEAD').decode().strip(),
            'head_tree': git_at(directory, 'rev-parse', 'HEAD^{tree}').decode().strip(),
            'index': pin(git_at(directory, 'ls-files', '--stage', '-z')),
            'status': git_at(directory, 'status', '--porcelain=v1').decode()}

def stamp(value):
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns,
            value.st_ctime_ns, value.st_mode, value.st_nlink)

def ordinary(path):
    path = Path(path)
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), path
    first = path.lstat()
    assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1, path
    raw = path.read_bytes()
    last = path.lstat()
    assert stamp(first) == stamp(last) and len(raw) == last.st_size, path
    return raw, last

def capture(label, original):
    rows, errors = [], []
    for entry in git('ls-tree', '-r', '-z', '--full-tree', TREE).split(b'\0'):
        if not entry:
            continue
        metadata, name = entry.split(b'\t', 1)
        mode, kind, expected = metadata.decode().split()
        relative = Path(name.decode())
        assert kind == 'blob' and mode in ('100644', '100755')
        assert not relative.is_absolute() and '..' not in relative.parts
        row = {'path': relative.as_posix(), 'mode': mode}
        try:
            raw, info = ordinary(SOURCE / relative)
            assert stat.S_IMODE(info.st_mode) == (0o755 if mode == '100755' else 0o644), relative
            actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            assert not original or actual == expected, relative
            row.update(git_blob=actual, **pin(raw))
        except BaseException as error:
            row['error'] = type(error).__name__ + ': ' + str(error)
            errors.append({'path': relative.as_posix(), 'error': row['error']})
        rows.append(row)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == 11227
    unknown = [raw.decode() for raw in git('ls-files', '--others', '-z').split(b'\0') if raw]
    raw = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    record = {'path': label + '.json.gz', 'files': len(rows), 'errors': errors,
              'unknown': unknown, 'source_bytes': sum(row.get('bytes', 0) for row in rows), **pin(raw)}
    if original:
        assert not errors and not unknown and record['source_bytes'] == 703601775
    return rows, record

report = {'schema': 'hepta.audit.normal-native-contract-preparation-actions.v1',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD, 'before_source_tree': TREE,
    'ndu_construction_profile': PROFILE, 'source_phase_recipe_profile': SOURCE_PHASE_PROFILE,
    'source_control_tests_reexecuted': False, 'preseed_reexecuted': False,
    'whole_cold_qualified': False,
    'whole_native_delivery_qualified': False, 'prior_qualification_transferred': False,
    'calls': [], 'limits': {'original_module_seconds': 120, 'original_contract_producer_seconds': 30,
    'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}}
before = None
runner_before = None
captured = {}
allowed = set()
authority_raw = None

def retain(path, expected=None, *, identity=True):
    raw, info = ordinary(path)
    if expected is not None:
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, path
    value = {'pin': pin(raw), 'stamp': stamp(info), 'physical_identity_required': identity}
    if str(path) in captured:
        assert value == captured[str(path)], path
    captured[str(path)] = value
    return raw

def require(condition, message):
    if not condition:
        raise ValueError(message)

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def blob(raw, kind='blob'):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def download_inputs():
    records = {}
    for name, expected in sorted(SUPPLIER_FILES.items()):
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        url = ('https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/' +
               SUPPLIER_COMMIT + '/' + SUPPLIER_PREFIX + name)
        request = urllib.request.Request(url, headers={'User-Agent': 'Hepta-pinned-source-observer'})
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read(expected['bytes'] + 1)
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, name
        assert blob(raw) == expected['git_blob'], name
        path = SUPPLIER / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        os.chmod(path, 0o755 if name == 'products/hia-source-contract' else 0o644)
        retain(path, expected)
        records[name] = {'public_commit': SUPPLIER_COMMIT, 'public_path': SUPPLIER_PREFIX + name,
                         'local_path': str(path), **expected}
    custody = json.loads(ordinary(SUPPLIER / 'CUSTODY.json')[0])
    assert custody['scope'] == 'INPUT_PROVENANCE_ONLY' and custody['original_invocations'] == 61
    assert not custody['new_preseed_run'] and not custody['normal_prepare_run']
    assert not custody['whole_cold_qualified'] and not custody['whole_native_delivery_qualified']
    assert set(custody['products']) == {p.removeprefix('products/')
                                      for p in SUPPLIER_FILES if p.startswith('products/')}
    for name, row in custody['products'].items():
        assert {key: row[key] for key in ('bytes', 'sha256', 'git_blob')} == SUPPLIER_FILES['products/' + name]
    report['retained_input_custody'] = records
    report['retained_images_consumed_by_normal_prepare'] = ['hia-source-contract']
    report['other_five_images'] = 'Full byte custody only; no execution claim in this preparation.'
    report['retained_input_locations_are_new_physical_custody'] = True

def read_current_source_controls():
    """Read the original fixed 19-test artifact; never rerun its controls."""
    root = SUPPLIER / 'current-source-controls'
    assert not root.exists()
    root.mkdir(mode=0o700)
    token = os.environ.pop('HIA_ARTIFACT_TOKEN', None)
    env.pop('HIA_ARTIFACT_TOKEN', None)
    require(isinstance(token, str) and bool(token), 'missing read-only artifact token')
    class ArtifactRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, fp, code, message, headers, newurl):
            require(urllib.parse.urlsplit(newurl).scheme == 'https',
                    'artifact redirect is not HTTPS')
            selected = super().redirect_request(request, fp, code, message, headers, newurl)
            if selected is not None:
                selected.remove_header('Authorization')
            return selected
    request = urllib.request.Request(
        'https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/16832369338/zip',
        headers={'User-Agent': 'Hepta-pinned-source-observer',
                 'Accept': 'application/vnd.github+json',
                 'X-GitHub-Api-Version': '2022-11-28',
                 'Authorization': 'Bearer ' + token})
    try:
        with urllib.request.build_opener(ArtifactRedirect()).open(request, timeout=60) as response:
            raw = response.read(CURRENT_CONTROL_ARTIFACT['bytes'] + 1)
    except Exception:
        raise ValueError('fixed source-control artifact download failed') from None
    finally:
        request.remove_header('Authorization')
        token = None
    assert pin(raw) == CURRENT_CONTROL_ARTIFACT
    archive_path = SUPPLIER / 'current-source-controls-original.zip'
    with archive_path.open('xb') as stream:
        stream.write(raw)
    retain(archive_path, CURRENT_CONTROL_ARTIFACT)
    expected_names = {
        'RESULT.json', 'HIA_NATIVE_SOURCE_AUTHORITY.json',
        'RUNNER_BEFORE.json', 'RUNNER_AFTER.json',
        'SOURCE_BEFORE.commit', 'SOURCE_AFTER.commit',
        'SOURCE_BEFORE.json.gz', 'SOURCE_AFTER.json.gz', 'stdout.bin', 'stderr.bin',
        'runner/.github/workflows/hia-exports-source-85fe.yml', 'runner/observe_exports_source.py'}
    members = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        assert len(infos) == len(expected_names)
        assert len({item.filename for item in infos}) == len(infos)
        assert {item.filename for item in infos} == expected_names
        assert sum(item.file_size for item in infos) < 2 * 1024 * 1024
        for item in infos:
            assert not item.is_dir() and not (item.flag_bits & 1)
            assert item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
            assert stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
            assert 0 <= item.file_size <= 1024 * 1024
            data = archive.read(item)
            assert len(data) == item.file_size and (binascii.crc32(data) & 0xffffffff) == item.CRC
            path = root / item.filename
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(data)
            os.chmod(path, 0o644)
            retain(path, pin(data))
            members[item.filename] = {**pin(data), 'git_blob': blob(data), 'crc32': item.CRC}
    def reject_duplicates(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, 'duplicate source-control JSON key')
            value[key] = item
        return value
    def document(data):
        return json.loads(data, object_pairs_hook=reject_duplicates,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
    control_raw = ordinary(root / 'RESULT.json')[0]
    control = document(control_raw)
    assert control == CURRENT_CONTROL_EXPECTED
    assert control['environment']['run_id'] == '49440512045'
    assert control['environment']['run_attempt'] == '1'
    assert control['environment']['trigger_head'] == 'da2b0c7beadeee1d0fcc6d619ca95ad3c4ebb5ee'
    assert control['source_before'] == control['source_after']
    assert control['runner_before'] == control['runner_after']
    for side in ('BEFORE', 'AFTER'):
        selected = control['source_' + side.lower()]
        commit_raw = ordinary(root / ('SOURCE_' + side + '.commit'))[0]
        assert pin(commit_raw) == selected['commit'] and blob(commit_raw, 'commit') == HEAD
        compressed = ordinary(root / ('SOURCE_' + side + '.json.gz'))[0]
        assert pin(compressed) == selected['map_gzip']
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
            source_raw = stream.read(selected['map']['bytes'] + 1)
            assert stream.read(1) == b''
        assert pin(source_raw) == selected['map']
        source_map = document(source_raw)
        assert len(source_map) == 11227
        assert sum(value['bytes'] for value in source_map.values()) == 703601775
        assert all(value['nlink'] == 1 and value['git_mode'] in ('100644', '100755')
                   and value['mode'] == (0o644 if value['git_mode'] == '100644' else 0o755)
                   for value in source_map.values())
        runner_raw = ordinary(root / ('RUNNER_' + side + '.json'))[0]
        assert document(runner_raw) == control['runner_' + side.lower()]
    assert ordinary(root / 'SOURCE_BEFORE.json.gz')[0] == ordinary(root / 'SOURCE_AFTER.json.gz')[0]
    assert ordinary(root / 'SOURCE_BEFORE.commit')[0] == ordinary(root / 'SOURCE_AFTER.commit')[0]
    assert ordinary(root / 'RUNNER_BEFORE.json')[0] == ordinary(root / 'RUNNER_AFTER.json')[0]
    for name, expected in control['runner_before']['files'].items():
        data = ordinary(root / 'runner' / name)[0]
        assert pin(data) == {key: expected[key] for key in ('bytes', 'sha256')}
        assert blob(data) == expected['git_blob']
    for name in ('stdout', 'stderr'):
        assert pin(ordinary(root / (name + '.bin'))[0]) == control['test'][name]
    authority = ordinary(root / 'HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
    assert pin(authority) == {key: control['native_authority'][key] for key in ('bytes', 'sha256')}
    assert document(authority) == json.loads(ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0])
    value = {
        'schema': 'hepta.audit.actions-source-exports-original-artifact-readback.v1',
        'status': 'PASS', 'workflow_run': 49440512045, 'workflow_job': 152188448307,
        'artifact_id': 16832369338, 'artifact': {**pin(raw), 'git_blob': blob(raw)},
        'member_count': len(members), 'members': members,
        'original_result': {**pin(control_raw), 'git_blob': blob(control_raw)},
        'source_head': HEAD, 'source_tree': TREE, 'source_files': 11227,
        'source_bytes': 703601775, 'source_map': control['source_before']['map'],
        'complete_source_maps_equal': True, 'all_zip_members_crc_size_sha_git_verified': True,
        'official_log_summary_complete_value_equal': True,
        'source_gate_reexecuted': False, 'tests': 19, 'skips': 0,
        'actual_test_seconds': control['test']['seconds'],
        'source_gate_native_executed': False, 'whole_cold_qualified': False,
        'whole_native_delivery_qualified': False}
    readback = root / 'ARTIFACT_READBACK.json'
    readback.write_bytes(canonical(value))
    retain(readback)
    report['current_source_control_artifact'] = value
    report['retained_prior_source_control_scope'] = {
        'run': 49407720339, 'tests': 8, 'scope': 'INPUT_PROVENANCE_ONLY',
        'current_source_qualification_transferred': False}
    save()
    return control_raw, root

def project_preseed_locator(original_raw):
    original = json.loads(original_raw)
    selected = deepcopy(original)
    product = selected['products']['hia-source-contract']
    old_path = product['path']
    new_path = str(SUPPLIER / 'products/hia-source-contract')
    assert old_path != new_path
    assert pin(ordinary(Path(new_path))[0]) == {key: product[key] for key in ('bytes', 'sha256')}
    product['path'] = new_path
    inverse = deepcopy(selected)
    inverse['products']['hia-source-contract']['path'] = old_path
    assert inverse == original
    def product_field(value):
        return ('"products": ' + json.dumps(value['products'], sort_keys=True, indent=2).replace('\n', '\n  ')).encode()
    old_field, new_field = product_field(original), product_field(selected)
    assert original_raw.count(old_field) == 1
    selected_raw = original_raw.replace(old_field, new_field)
    assert selected_raw.count(new_field) == 1 and selected_raw.replace(new_field, old_field) == original_raw
    assert json.loads(selected_raw) == selected
    PRESEED.mkdir(mode=0o700)
    with (PRESEED / 'report.json').open('xb') as stream:
        stream.write(selected_raw)
    os.chmod(PRESEED / 'report.json', 0o644)
    return selected_raw, {
        'schema': 'hepta.audit.retained-preseed-single-locator-projection.v1',
        'scope': 'INPUT_LOCATION_ONLY_NOT_A_NEW_PRESEED_RESULT',
        'original_report': pin(original_raw), 'derived_locator_input': pin(selected_raw),
        'exact_changed_field': 'products.hia-source-contract.path',
        'original_path': old_path, 'new_path': new_path,
        'complete_parsed_inverse_equal': True, 'complete_original_bytes_inverse_equal': True,
        'all_nonpath_fields_unchanged': True, 'original_report_rewritten': False,
        'original_invocations_reexecuted': False, 'new_preseed_qualified': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    }

def runner_snapshot(label):
    head = git_at(AUDIT, "rev-parse", "HEAD").decode().strip()
    require(re.fullmatch(r"[0-9a-f]{40}", head) is not None
            and head == os.environ.get("GITHUB_SHA"), "runner HEAD differs from the triggering commit")
    commit = git_at(AUDIT, "cat-file", "commit", head)
    require(blob(commit, "commit") == head, "runner commit bytes differ")
    rows = {}
    for entry in git_at(AUDIT, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        mode, kind, expected = metadata.decode().split()
        name = path.decode()
        require(name in RUNNER_FILES and mode == "100644" and kind == "blob",
                "runner tree has an extra workflow or source file")
        raw, info = ordinary(AUDIT / name)
        require(stat.S_IMODE(info.st_mode) == 0o644 and blob(raw) == expected,
                "runner file mode or complete Git bytes differ")
        rows[name] = {**pin(raw), "git_blob": expected, "git_mode": mode}
        if label == "RUNNER_BEFORE":
            target = OUT / "runner" / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            target.write_bytes(raw)
    require(set(rows) == set(RUNNER_FILES), "runner tree is not the exact two-file runner")
    require(git_at(AUDIT, "status", "--porcelain=v1") == b""
            and git_at(AUDIT, "ls-files", "--others", "-z") == b"", "runner checkout is dirty")
    value = {"head": head, "tree": git_at(AUDIT, "rev-parse", "HEAD^{tree}").decode().strip(),
             "commit": pin(commit), "files": rows,
             "index": pin(git_at(AUDIT, "ls-files", "--stage", "-z"))}
    (OUT / (label + ".json")).write_bytes(canonical(value))
    return value


def setup_runner():
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12) and platform.machine() == "x86_64",
            "this source observation requires the declared Linux CPython 3.12 runner")
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + RUNNER_BRANCH
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1",
            "not the first push attempt on the dedicated runner branch")
    require(not SOURCE.is_relative_to(AUDIT) and not AUDIT.is_relative_to(SOURCE)
            and not OUT.is_relative_to(SOURCE) and not TMP.is_relative_to(SOURCE)
            and not OUT.is_relative_to(AUDIT) and not TMP.is_relative_to(AUDIT),
            "runner, product and writable evidence must be separate")
    require(Path(__file__).absolute() == AUDIT / "observe_native_prepare.py",
            "observer was not loaded from the runner checkout")
    available = sorted(os.sched_getaffinity(0))
    require(bool(available), "runner has no allowed CPU")
    selected_cpu = available[0]
    os.sched_setaffinity(0, {selected_cpu})
    require(os.sched_getaffinity(0) == {selected_cpu}, "actual single-CPU affinity was not applied")
    original_nice = os.getpriority(os.PRIO_PROCESS, 0)
    if original_nice < 10:
        os.nice(10 - original_nice)
    report["environment"] = {
        "provider": "GitHub Actions",
        "runner_os": os.environ.get("RUNNER_OS"),
        "runner_arch": os.environ.get("RUNNER_ARCH"),
        "image_os": os.environ.get("ImageOS"),
        "image_version": os.environ.get("ImageVersion"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "repository": os.environ.get("GITHUB_REPOSITORY"),
        "trigger_head": os.environ.get("GITHUB_SHA"),
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "cpu_affinity_before": available,
        "cpu_affinity_actual": sorted(os.sched_getaffinity(0)),
        "selected_cpu": selected_cpu,
        "logical_cpus": os.cpu_count(),
        "nice_before": original_nice,
        "nice_actual": os.getpriority(os.PRIO_PROCESS, 0),
        "cpu_quota_changed": False,
        "new_memory_limit": None,
        "dependencies": sorted(
            ({"name": item.metadata["Name"], "version": item.version}
             for item in importlib.metadata.distributions()),
            key=lambda item: (item["name"].lower(), item["version"])),
    }
    for name, version in (("jsonschema", "4.26.0"), ("setuptools", "78.1.1"),
                          ("z3-solver", "4.15.4.0")):
        require(importlib.metadata.version(name) == version, "declared dependency version differs: " + name)

try:
    setup_runner()
    runner_before = runner_snapshot('RUNNER_BEFORE')
    report['runner_before'] = runner_before
    own_raw = ordinary(AUDIT / 'observe_native_prepare.py')[0]
    start = own_raw.index(b'    begin, timed = time.monotonic(), False\n')
    end = own_raw.index(b"    raw = (PREPARATION / 'report.json').read_bytes()\n", start)
    assert pin(own_raw[start:end]) == {k: PREPARATION_OWNER_PIN[k] for k in ('bytes', 'sha256')}
    report['original_preparation_owner'] = PREPARATION_OWNER_PIN
    download_inputs()
    control_raw, current_controls = read_current_source_controls()
    control = json.loads(control_raw)
    assert control['passed'] and control['source_unchanged'] and control['runner_unchanged']
    assert control['source_head'] == HEAD and control['source_tree'] == TREE
    assert control['source_count'] == 11227 and control['source_bytes'] == 703601775
    assert control['test']['tests'] == 19 and control['test']['skipped'] == 0
    assert control['test']['returncode'] == 0 and not control['test']['timeout']
    assert control['test']['group_terminal'] and control['test']['echild']
    assert pin(ordinary(current_controls / 'stderr.bin')[0]) == control['test']['stderr']
    assert control['test_seconds'] == 180 and control['cleanup_seconds'] == control['cleanup_escalation_seconds'] == 3
    assert not control['native_executed'] and not control['native_construct_qualified']
    assert not control['whole_cold_qualified'] and not control['whole_native_delivery_qualified']
    report['source_control_input'] = {'original_run_id': '49440512045',
        'original_job_id': '152188448307', 'path': str(current_controls / 'RESULT.json'),
        **pin(control_raw), 'source_only': True, 'reexecuted': False}
    report['state_before'] = state(SOURCE)
    assert report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
    assert report['state_before']['status'] == ''
    before, report['source_before'] = capture('SOURCE_BEFORE', True)
    control_map = {row['path']: {'bytes': row['bytes'], 'sha256': row['sha256'],
        'git_blob': row['git_blob'], 'git_mode': row['mode'],
        'mode': 0o755 if row['mode'] == '100755' else 0o644, 'nlink': 1} for row in before}
    control_map_pin = pin(canonical(control_map))
    assert control_map_pin == control['source_before']['map'] == control['source_after']['map']
    assert control_map_pin == {'bytes': 3198984, 'sha256': 'a2b904fa0aa4b5a74257a8550c9ef8bce2ad27080b3da67aa5efb1a2bbe8dccf'}
    assert report['state_before']['index'] == control['source_before']['index']
    commit_raw = git('cat-file', 'commit', HEAD)
    assert blob(commit_raw, 'commit') == HEAD
    assert pin(commit_raw) == control['source_before']['commit']
    tree_raw = git('cat-file', 'tree', TREE)
    assert blob(tree_raw, 'tree') == TREE
    report['source_control_complete_map_match'] = control_map_pin
    authority_raw = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
    assert pin(authority_raw) == {'bytes': 114992, 'sha256':
        '0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924'}
    authority = json.loads(authority_raw)
    assert set(authority) == {'paths', 'schema'} and len(authority['paths']) == 1913
    assert authority['paths'] == sorted(set(authority['paths']))
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
        'examples/hia_bootstrap/cold_plans/reference-core.json',
        'examples/hia_bootstrap/cold_plans/reference-exports.json',
        'examples/hia_bootstrap/cold_plans/original-exports.json',
        'examples/hia_bootstrap/cold_plans/modified-exports.json',
        'examples/hia_bootstrap/cold_report_admit.hepta'}
    report['authority_before'] = {'path': 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                  'paths': 1913, **pin(authority_raw)}
    obs_raw = retain(PRESEED_OBSERVATION, {'bytes': 14196, 'sha256':
        '261247e0a63dcfda0b4e2544beeb3b3138f1330178f96cae2085ab0d862a5104'})
    obs = json.loads(obs_raw)
    assert obs['status'] == 'PASS' and obs['actual_source_tree'] == '547eaafc43bc24a1d99281d97731f046a213bfee'
    assert obs['source'] == str(PRESEED_SOURCE) and obs['source_head'] == '61661862e03f15134015ff290151863175bccc62'
    assert obs['source_bytes_unchanged'] and obs['source_state_unchanged'] and obs['invocations'] == 61
    assert not obs['whole_cold_qualified'] and not obs['whole_native_delivery_qualified']
    seed_raw = retain(SUPPLIER / 'preseed-original-report.json', {'bytes': 67621, 'sha256':
        '5f5fd895c51e4497f5ac167ddeaece3ec8a0089ff8b8361446703df657884d13'})
    seed = json.loads(seed_raw)
    assert pin(seed_raw) == {key: obs['preseed_report'][key] for key in ('bytes', 'sha256')}
    assert seed['passed'] and seed['source'] == str(PRESEED_SOURCE)
    assert not seed['historical_qualification_reused'] and not seed['target_or_successor_compiler_used']
    assert not seed['whole_cold_qualified'] and not seed['whole_native_delivery_qualified']
    assert len(seed['products']) == 6 and len(seed['sources']) == 16
    for name, row in seed['products'].items():
        retain(SUPPLIER / 'products' / name, row)
    assert set(seed['products']) == {name.removeprefix('products/')
                                   for name in SUPPLIER_FILES if name.startswith('products/')}
    assert len(seed['invocations']) == 61 and all(row['returncode'] == 0 for row in seed['invocations'])
    for name, expected in seed['sources'].items():
        retain(SOURCE / name, expected, identity=False)
    assert pin(ordinary(SOURCE / 'tools/hia_native_cold_preseed.py')[0]) == {
        key: seed['driver'][key] for key in ('bytes', 'sha256')}
    owner_inputs = seed['current_root_derivations']['hia-cold-process-owner']['authoring_inputs']
    for name, expected in owner_inputs.items():
        assert pin(ordinary(SOURCE / name)[0]) == {key: expected[key] for key in ('bytes', 'sha256')}
    qualification_author = seed['current_root_derivations']['hia-cold-qualification-driver']['independent_reference_author']
    relative_author = Path(qualification_author['path']).relative_to(PRESEED_SOURCE)
    assert pin(ordinary(SOURCE / relative_author)[0]) == {
        key: qualification_author[key] for key in ('bytes', 'sha256')}
    report['original_preseed_observation'] = {'path': str(PRESEED_OBSERVATION), **pin(obs_raw)}
    report['original_preseed'] = {'path': str(SUPPLIER / 'preseed-original-report.json'), **pin(seed_raw)}
    locator_raw, locator_record = project_preseed_locator(seed_raw)
    retain(PRESEED / 'report.json', pin(locator_raw))
    report['preseed'] = {'path': str(PRESEED / 'report.json'), **pin(locator_raw)}
    report['preseed_locator_projection'] = locator_record
    report['retained_preseed_source'] = str(PRESEED_SOURCE)
    report['preseed_reuse'] = {'actual_product_count': 6, 'matching_consumed_sources': 16,
        'matching_preseed_driver': True, 'matching_direct_root_authors': len(owner_inputs) + 1,
        'preseed_reexecuted': False, 'new_source_qualification_claimed': False}
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_prepare',
        '--source', str(SOURCE), '--base', HEAD, '--preseed', str(PRESEED),
        '--output', str(PREPARATION), '--ndu-profile', PROFILE,
        '--source-phase-profile', SOURCE_PHASE_PROFILE]
    begin, timed = time.monotonic(), False
    with (OUT / 'stdout').open('xb') as stdout, (OUT / 'stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                code = child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                code = child.wait(timeout=3)
    try:
        os.killpg(child.pid, 0)
        absent = False
    except ProcessLookupError:
        absent = True
    try:
        waitpid = os.waitpid(-1, os.WNOHANG)
        echild = False
    except ChildProcessError:
        waitpid, echild = None, True
    report['calls'].append({'argv': argv, 'returncode': code, 'timed_out': timed,
        'wall_seconds': time.monotonic() - begin, 'leader_reaped': child.returncode is not None,
        'process_group_absent': absent, 'echild': echild, 'waitpid': waitpid,
        'stdout': pin((OUT / 'stdout').read_bytes()), 'stderr': pin((OUT / 'stderr').read_bytes())})
    save()
    assert code == 0 and not timed and absent and echild
    raw = (PREPARATION / 'report.json').read_bytes()
    body = json.loads(raw)
    assert body['passed'] and body['source'] == str(SOURCE) and body['base_commit'] == HEAD
    assert body['ndu_construction_profile'] == PROFILE
    assert body['source_phase_recipe_profile'] == SOURCE_PHASE_PROFILE
    assert tuple(row['label'] for row in body['calls']) == EXPECTED_CALL_LABELS
    assert body['native_producer'] == json.loads(locator_raw)['products']['hia-source-contract']
    assert body['source_count'] == 1913 and body['phase_count'] == 60 and body['plan_regeneration_twice_exact']
    assert not body['whole_cold_qualified'] and not body['whole_native_delivery_qualified']
    assert not body['target_or_successor_compiler_used']
    assert all(row['returncode'] == 0 and row['process_ownership']['preparation_completed']
        and not row['process_ownership'].get('timed_out', False) for row in body['calls'])
    assert pin((SOURCE / 'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()) == body['native_contract']
    report['preparation_report'] = {'path': str(PREPARATION / 'report.json'), **pin(raw)}
    report['native_contract'] = body['native_contract']
    report['native_source_count'] = body['source_count']
    report['normal_preparation_calls'] = len(body['calls'])
    report['native_contract_generated'] = True
    report['status'] = 'PASS'
except BaseException:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
    traceback.print_exc()
finally:
    post_errors = []
    report['source_modified'] = None
    changes = []
    if before is not None:
        try:
            after, report['source_after'] = capture('SOURCE_AFTER', False)
            assert [row['path'] for row in before] == [row['path'] for row in after]
            changes = [{'path': a['path'], 'before': b, 'after': a}
                       for b, a in zip(before, after) if 'error' not in a and a != b]
            report['changed_sources'] = changes
            for change in changes:
                value = change['after']
                raw = ordinary(SOURCE / value['path'])[0]
                assert pin(raw) == {key: value[key] for key in ('bytes', 'sha256')}
                target = OUT / 'generated' / value['path']
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(raw)
                os.chmod(target, 0o755 if value['mode'] == '100755' else 0o644)
            report['changed_source_bytes_preserved'] = len(changes)
            after_errors = report['source_after']['errors']
            unknown = report['source_after']['unknown']
            if changes or unknown:
                report['source_modified'] = True
            report['state_after'] = state(SOURCE)
            report['head_index_unchanged'] = all(report['state_before'][key] == report['state_after'][key]
                                                for key in ('head', 'head_tree', 'index'))
            report['source_modified'] = (True if changes or unknown or not report['head_index_unchanged']
                                          else None if after_errors else False)
            report['all_changes_within_original_native_prepare_outputs'] = all(
                row['path'] in allowed for row in changes)
            report['authority_unchanged'] = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0] == authority_raw
            assert not after_errors and not unknown
            assert report['all_changes_within_original_native_prepare_outputs']
            assert report['head_index_unchanged'] and report['authority_unchanged']
        except BaseException as error:
            post_errors.append({'phase': 'complete-source-after', 'error': repr(error)})
    captured_after = {}
    for path, expected in captured.items():
        try:
            raw, info = ordinary(Path(path))
            actual = {'pin': pin(raw), 'stamp': stamp(info),
                      'physical_identity_required': expected['physical_identity_required']}
            captured_after[path] = actual
            assert actual['pin'] == expected['pin'], path
            assert not expected['physical_identity_required'] or actual['stamp'] == expected['stamp'], path
        except BaseException as error:
            post_errors.append({'phase': 'captured-input-after', 'path': path, 'error': repr(error)})
    report['captured_inputs_before'] = captured
    report['captured_inputs_after'] = captured_after
    report['all_captured_inputs_attempted'] = True
    report['preseed_unchanged'] = (None if str(PRESEED / 'report.json') not in captured else
        not any(row['phase'] == 'captured-input-after' for row in post_errors))
    if runner_before is not None:
        try:
            report['runner_after'] = runner_snapshot('RUNNER_AFTER')
            report['runner_unchanged'] = report['runner_after'] == runner_before
            assert report['runner_unchanged']
        except BaseException as error:
            post_errors.append({'phase': 'runner-after', 'error': repr(error)})
    if (PREPARATION / 'report.json').is_file():
        try:
            raw = ordinary(PREPARATION / 'report.json')[0]
            report['preparation_report'] = {'path': str(PREPARATION / 'report.json'), **pin(raw)}
            report['inner_preparation_passed'] = json.loads(raw)['passed']
        except BaseException as error:
            post_errors.append({'phase': 'original-inner-report', 'error': repr(error)})
    if report['status'] == 'PASS' and not post_errors:
        try:
            env['GIT_INDEX_FILE'] = str(OUT / 'prepared.index')
            git('read-tree', TREE)
            for row in changes:
                value = row['after']
                actual_blob = git('hash-object', '-w', '--', value['path']).decode().strip()
                assert actual_blob == value['git_blob']
                git('update-index', '--add', '--cacheinfo', value['mode'], actual_blob, value['path'])
            report['prepared_tree'] = git('write-tree').decode().strip()
        except BaseException as error:
            post_errors.append({'phase': 'prepared-tree', 'error': repr(error)})
        finally:
            env.pop('GIT_INDEX_FILE', None)
    if post_errors:
        report['status'] = 'FAIL'
    report['postflight_errors'] = post_errors
    report['wall_seconds'] = time.monotonic() - started
    save()
    print(json.dumps({key: report.get(key) for key in (
        'status', 'source_head', 'before_source_tree', 'prepared_tree', 'native_source_count',
        'normal_preparation_calls', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
