"""Create the explicit source-registration successor; no product is invoked."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import pprint
import re

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE / 'original'
ROOT = HERE.parent / 'source'
NEW_PROFILE = 'tools/hia_native_budgeted_core_pipeline_native_profile.py'
NEW_PREPARE = 'tools/hia_native_budgeted_core_pipeline_native_prepare.py'
NEW_WORKER = 'tools/generate_hia_native_budgeted_core_worker_sources.py'
NEW_DOMAIN = 'tools/hia_native_budgeted_core_pipeline_package_domain.py'
PROJECTOR = 'examples/hia_bootstrap/native_budgeted_core_projector.hepta'
PROFILE = 'native-budgeted-core-native-pipeline-v1'
ADDED_ENTRY = (
    'hepta/hia_generic_budgeted_core_contract.py',
    'hepta/hia_native_budgeted_projection_wire.py',
    'hepta/hia_native_budgeted_core_projector.py',
    'tools/generate_hia_native_budgeted_core_projector.py',
    'tools/hia_native_budgeted_module_json.py',
    PROJECTOR,
    'hepta/hia_native_budgeted_pipeline_contract.py',
    'tools/hia_native_budgeted_core_pipeline.py',
    'docs/HIA_NATIVE_BUDGETED_CORE_PIPELINE.md',
)

def replace(raw, before, after, count=1):
    if raw.count(before) != count:
        raise ValueError(('literal edge', before, raw.count(before), count))
    return raw.replace(before, after, count)

def declaration(raw, name, value):
    nodes = [n for n in ast.parse(raw).body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    if len(nodes) != 1:
        raise ValueError(('declaration', name))
    node = nodes[0]
    lines = raw.splitlines(keepends=True)
    literal = pprint.pformat(value, width=100, sort_dicts=False)
    return ''.join(lines[:node.lineno - 1]) + name + ' = ' + literal + '\n' + ''.join(lines[node.end_lineno:])

def function(raw, name, body):
    nodes = [n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(nodes) != 1:
        raise ValueError(('function', name))
    node = nodes[0]
    lines = raw.splitlines(keepends=True)
    return ''.join(lines[:node.lineno - 1]) + body.rstrip() + '\n' + ''.join(lines[node.end_lineno:])

def pin(raw):
    return len(raw), hashlib.sha256(raw).hexdigest()

def read(name):
    path = ORIGINAL / name
    return path.read_bytes() if path.exists() else (ROOT / name).read_bytes()

def save(name, raw):
    path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw.encode() if isinstance(raw, str) else raw)
    path.chmod(0o644)

def diff(old_name, new_name, old, new):
    return ''.join(difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                      fromfile=old_name, tofile=new_name))


old_name = 'tools/hia_private_header_core_pipeline_native_profile.py'
old = read(old_name).decode()
raw = replace(old, 'from tools import hia_current_core_pipeline_native_profile as parent',
              'from tools import hia_private_header_core_pipeline_native_profile as parent')
raw = replace(raw, 'component = parent.parent', 'component = parent.component')
raw = re.sub(r'\bHEADER\b', 'PROJECTOR', raw)
raw = raw.replace('private-header', 'native-budgeted').replace('private_header', 'native_budgeted')
raw = replace(raw, 'from tools import hia_native_budgeted_core_pipeline_native_profile as parent',
              'from tools import hia_private_header_core_pipeline_native_profile as parent')
raw = raw.replace('1919', '__N1920__').replace('1918', '1919').replace('__N1920__', '1920')
raw = declaration(raw, 'PROFILE', PROFILE)
raw = declaration(raw, 'NDU_PROFILE', 'native-budgeted-core-native-pipeline-ndu-v1')
raw = declaration(raw, 'PROJECTOR', PROJECTOR)
raw = declaration(raw, 'PARENT_AUTHORITY', pin(read('docs/HIA_NATIVE_SOURCE_AUTHORITY.json')))
raw = declaration(raw, 'PARENT_COLD_FILES', pin(read('docs/HIA_COLD_NATIVE_SOURCE_FILES.json')))
inputs = (old_name, 'tools/hia_private_header_core_pipeline_native_prepare.py',
          'tools/generate_hia_private_header_core_worker_sources.py', *ADDED_ENTRY,
          'tools/generate_hia_core_json_frontend.py', 'tools/generate_hia_selfhost.py',
          'hepta/hia_agent_assembly.py')
raw = declaration(raw, 'INPUT_PINS', {name: pin(read(name)) for name in inputs})
prepare_edits = (
    ('from tools.hia_private_header_core_pipeline_native_profile import check_wrapper',
     'from tools.hia_native_budgeted_core_pipeline_native_profile import check_wrapper', 1),
    ('    parser.add_argument("--private-header-profile", required=True, choices=("private-header-core-native-pipeline-v1",))\n',
     '    parser.add_argument("--private-header-profile", required=True, choices=("private-header-core-native-pipeline-v1",))\n'
     '    parser.add_argument("--native-budgeted-profile", required=True, choices=("native-budgeted-core-native-pipeline-v1",))\n', 1),
    ('    report["private_header_profile"] = args.private_header_profile\n',
     '    report["private_header_profile"] = args.private_header_profile\n'
     '    report["native_budgeted_profile"] = args.native_budgeted_profile\n', 1),
    ('from tools.hia_private_header_core_pipeline_native_profile import generate',
     'from tools.hia_native_budgeted_core_pipeline_native_profile import generate', 1),
    ('"tools.generate_hia_private_header_core_worker_sources"',
     '"tools.generate_hia_native_budgeted_core_worker_sources"', 2),
)
worker_edits = (
    ('from tools.hia_private_header_core_pipeline_native_profile import check_wrapper',
     'from tools.hia_native_budgeted_core_pipeline_native_profile import check_wrapper', 1),
    ("'tools.hia_private_header_core_pipeline_native_profile', '--ndu-package'",
     "'tools.hia_native_budgeted_core_pipeline_native_profile', '--ndu-package'", 1),
)
raw = declaration(raw, 'PREPARE_EDITS', prepare_edits)
raw = declaration(raw, 'WORKER_EDITS', worker_edits)
raw = replace(raw, '("prepare", parent.PREPARE_PATH, component.PREPARE_PATH)',
              '("prepare", parent.PREPARE_PATH, parent.parent.PREPARE_PATH)')
raw = replace(raw, '("worker", parent.WORKER_PATH, component.WORKER_PATH)',
              '("worker", parent.WORKER_PATH, parent.parent.WORKER_PATH)')
raw = replace(raw, 'core_pipeline_profile=parent.PROFILE, core_pipeline_source=parent.PACKER,\n'
              '                      native_budgeted_profile=PROFILE, native_budgeted_source=PROJECTOR,\n'
              '                      pipeline_packer_native_built=False, native_budgeted_target_native_built=False)',
              'core_pipeline_profile=parent.parent.PROFILE, core_pipeline_source=parent.parent.PACKER,\n'
              '                      private_header_profile=parent.PROFILE, private_header_source=parent.HEADER,\n'
              '                      native_budgeted_profile=PROFILE, native_budgeted_source=PROJECTOR,\n'
              '                      pipeline_packer_native_built=False, private_header_target_native_built=False,\n'
              '                      native_budgeted_projector_native_built=False)')
raw = replace(raw, '"native_budgeted_target_native_built": False,',
              '"private_header_target_native_built": False, "native_budgeted_projector_native_built": False,')
raw = replace(raw, '"retained_pipeline_profile": parent.PROFILE,',
              '"retained_private_header_profile": parent.PROFILE,')
start = raw.index('"""')
end = raw.index('"""', start + 3) + 3
raw = raw[:start] + '''"""Explicit 1920-source selection for the normal native Core projector.

The complete 1919-source private-header selection remains unchanged. Only
the fixed projector HIA joins native authority. The ordinary seven-stage
graph remains intact; the explicit source compiler builds the projector
from its own admitted source using its own cold B3. Source registration
does not confer a new cold, native, component or installed qualification.
"""''' + raw[end:]
ast.parse(raw)
save(NEW_PROFILE, raw)
(HERE / 'NATIVE_PROFILE.diff').write_text(diff(old_name, NEW_PROFILE, old, raw))

for kind, old_path, new_path, edits in (
        ('prepare', 'tools/hia_private_header_core_pipeline_native_prepare.py', NEW_PREPARE, prepare_edits),
        ('worker', 'tools/generate_hia_private_header_core_worker_sources.py', NEW_WORKER, worker_edits)):
    before = read(old_path).decode()
    after = before
    for a, b, n in edits:
        after = replace(after, a, b, n)
    reverse = after
    for a, b, n in reversed(edits):
        reverse = replace(reverse, b, a, n)
    if reverse != before:
        raise ValueError(kind + ' whole inverse')
    ast.parse(after)
    save(new_path, after)
    (HERE / (kind.upper() + '.diff')).write_text(diff(old_path, new_path, before, after))

old_domain = 'tools/hia_private_header_core_pipeline_package_domain.py'
before = read(old_domain).decode()
after = replace(before,
    'from tools import hia_current_core_pipeline_package_domain as previous',
    'from tools import hia_private_header_core_pipeline_package_domain as previous')
after = replace(after,
    'from tools import hia_private_header_core_pipeline_native_profile as native',
    'from tools import hia_native_budgeted_core_pipeline_native_profile as native')
after = after.replace('private-header', 'native-budgeted').replace('private_header', 'native_budgeted')
after = replace(after, 'from tools import hia_native_budgeted_core_pipeline_package_domain as previous',
                'from tools import hia_private_header_core_pipeline_package_domain as previous')
after = after.replace('1919', '__N1920__').replace('1918', '__N1919__').replace('1917', '1918')
after = after.replace('__N1920__', '1920').replace('__N1919__', '1919')
after = declaration(after, 'PROFILE', PROFILE)
after = declaration(after, 'DOCUMENT', 'docs/HIA_NATIVE_BUDGETED_CORE_PIPELINE_PACKAGE_DOMAIN.md')
after = replace(after, 'native.HEADER', 'native.PROJECTOR', after.count('native.HEADER'))
after = after.replace('seven', 'eight')
after = replace(after,
    'and not set((*package.SUPPORT, *previous.previous.SUPPORT, *previous.SUPPORT, *SUPPORT)).intersection(paths)',
    'and not set((*package.SUPPORT, *previous.previous.previous.SUPPORT,\n'
    '                         *previous.previous.SUPPORT, *previous.SUPPORT, *SUPPORT)).intersection(paths)')
after = replace(after,
    'require(native.parent is pipeline and native.component is core\n'
    '            and previous.package is package and previous.previous.core is core,',
    'require(native.parent is previous.native and native.component is core\n'
    '            and previous.pipeline is pipeline and previous.native.parent is pipeline\n'
    '            and previous.package is package and previous.previous.core is core,')
after = replace(after,
    'modules = (sys.modules[__name__], previous, native, pipeline,\n'
    '               previous.previous, core, core.ndu, core.reference)',
    'modules = (sys.modules[__name__], previous, native, previous.native, pipeline,\n'
    '               previous.previous, previous.previous.previous, core, core.ndu, core.reference)')
after = replace(after,
    'for module in (sys.modules[__name__], previous, native, pipeline, previous.previous, core):',
    'for module in (sys.modules[__name__], previous, native, previous.native,\n'
    '                       pipeline, previous.previous, previous.previous.previous, core):')
after = replace(after, 'for module in (pipeline, native):',
                'for module in (pipeline, previous.native, native):')
after = replace(after, 'for name in (*previous.previous.SUPPORT, *previous.SUPPORT, *SUPPORT):',
    'for name in (*previous.previous.previous.SUPPORT, *previous.previous.SUPPORT,\n'
    '                     *previous.SUPPORT, *SUPPORT):')
after = after.replace('pipeline_authority', 'private_header_authority').replace('pipeline_cold', 'private_header_cold')
after = after.replace("'named_pipeline_predecessor'", "'named_private_header_predecessor'")
after = after.replace("'pipeline_relation': component", "'private_header_relation': component")
after = replace(after, "'named_component_predecessor': component['named_component_predecessor'],",
    "'named_pipeline_predecessor': component['named_pipeline_predecessor'],\n"
    "        'named_component_predecessor': component['named_component_predecessor'],")
start, end = after.index('"""'), after.index('"""', 3) + 3
after = after[:start] + '''"""Explicit 1920-source package/caller domain for the native Core projector.

All original domains retain their behavior. Complete catalog relations and
actual source buffers establish source custody only. Named predecessor data
never replaces a physical current source or grants historical qualification.
"""''' + after[end:]
ast.parse(after)
save(NEW_DOMAIN, after)
(HERE / 'PACKAGE_DOMAIN.diff').write_text(diff(old_domain, NEW_DOMAIN, before, after))

# Only a new explicit branch is added; the original branches/default persist.
reader_path = 'tools/hia_build_profile_current_package.py'
before = read(reader_path).decode()
after = replace(before,
    "            if source_profile == 'private-header-core-native-pipeline-v1':\n",
    "            if source_profile == 'native-budgeted-core-native-pipeline-v1':\n"
    "                from tools.hia_native_budgeted_core_pipeline_package_domain import checked_catalogs\n"
    "            elif source_profile == 'private-header-core-native-pipeline-v1':\n")
save(reader_path, after)
(HERE / 'PACKAGE_DISPATCH.diff').write_text(diff(reader_path, reader_path, before, after))

old_test = 'tests/test_hia_private_header_core_pipeline_package_domain.py'
new_test = 'tests/test_hia_native_budgeted_core_pipeline_package_domain.py'
before = read(old_test).decode()
after = before.replace('private-header', 'native-budgeted').replace('private_header', 'native_budgeted')
after = after.replace('PrivateHeader', 'NativeBudgeted')
after = after.replace('1919', '__N1920__').replace('1918', '__N1919__').replace('1917', '1918')
after = after.replace('__N1920__', '1920').replace('__N1919__', '1919')
after = after.replace('native.HEADER', 'native.PROJECTOR').replace('seven', 'eight')
after = after.replace("['pipeline_relation']", "['private_header_relation']")
after = after.replace("['named_pipeline_predecessor']", "['named_private_header_predecessor']")
after = replace(after, 'self.assertEqual(len(selected.CATALOG_INPUTS), 7)',
                'self.assertEqual(len(selected.CATALOG_INPUTS), 8)')
after = replace(after, 'for profile in (selected.previous.PROFILE, selected.previous.previous.PROFILE):',
    'for profile in (selected.previous.PROFILE, selected.previous.previous.PROFILE,\n'
    '                        selected.previous.previous.previous.PROFILE):')
edge = '\n\nclass NativeBudgetedCorePipelinePackageSourceTests('
addition = '''

    def test_complete_prepare_and_worker_wrappers_inverse_to_unchanged_1919(self):
        for kind, current_path, parent_path in (
                ('prepare', selected.native.PREPARE_PATH, selected.native.parent.PREPARE_PATH),
                ('worker', selected.native.WORKER_PATH, selected.native.parent.WORKER_PATH)):
            current = (ROOT / current_path).read_bytes()
            predecessor = (ROOT / parent_path).read_bytes()
            self.assertEqual(current, selected.native.wrapper_source(kind, predecessor))
            self.assertEqual(predecessor, selected.native.inverse_wrapper(kind, current))
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                selected.native.inverse_wrapper(kind, current + b'\\n')

    def test_ndu_selection_changes_only_its_complete_authority_count(self):
        raw = (ROOT / selected.native.ndu.SELF).read_bytes()
        parent = selected.native.parent.selected_ndu_source(raw)
        current = selected.native.selected_ndu_source(raw)
        before, after = b'    expected_paths = 1919\\n', b'    expected_paths = 1920\\n'
        self.assertEqual(parent.count(before), 1)
        self.assertEqual(current.count(after), 1)
        self.assertEqual(current.replace(after, before, 1), parent)
        with self.assertRaises(ValueError):
            selected.native.selected_ndu_source(raw + b'\\n')

    def test_normal_author_reproduces_the_complete_registered_hia(self):
        from tools import generate_hia_native_budgeted_core_projector as author
        self.assertEqual(author.SOURCE_PATH, selected.native.PROJECTOR)
        self.assertEqual(author.render_assembly(author.document()).encode(),
                         self.sources[selected.native.PROJECTOR])
'''
after = replace(after, edge, addition + edge)
after = after.replace('Five data methods', 'Eight data methods')
ast.parse(after)
save(new_test, after)
(HERE / 'TESTS.diff').write_text(diff(old_test, new_test, before, after))

registered = (*ADDED_ENTRY, NEW_PROFILE, NEW_PREPARE, NEW_WORKER, NEW_DOMAIN,
    new_test, 'docs/HIA_NATIVE_BUDGETED_CORE_PIPELINE_SOURCE.md',
    'docs/HIA_NATIVE_BUDGETED_CORE_PIPELINE_PACKAGE_DOMAIN.md')
manifest_path = 'MANIFEST.in'
before = read(manifest_path).decode()
lines = before.splitlines()
if any('include ' + name in lines for name in registered):
    raise ValueError('a new source is already registered in the retained manifest')
after = before + '\n# Explicit native-budgeted whole-Core source pipeline.\n' + ''.join(
    'include ' + name + '\n' for name in registered)
save(manifest_path, after)
(HERE / 'MANIFEST.diff').write_text(diff(manifest_path, manifest_path, before, after))

inventory_path = 'tools/hia_selfhost_contract.py'
before = read(inventory_path).decode()
node = [n for n in ast.parse(before).body if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'SOURCE_FILES' for t in n.targets)][0]
declarations = {n.targets[0].id: n.value for n in ast.parse(before).body
                if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
def literal_sequence(value, active=()):
    if isinstance(value, ast.Name):
        if value.id in active:
            raise ValueError('recursive source inventory declaration')
        return literal_sequence(declarations[value.id], (*active, value.id))
    if not isinstance(value, (ast.Tuple, ast.List)):
        raise ValueError('nonliteral source inventory declaration')
    result = []
    for element in value.elts:
        if isinstance(element, ast.Starred):
            result.extend(literal_sequence(element.value, active))
        elif isinstance(element, ast.Constant) and type(element.value) is str:
            result.append(element.value)
        else:
            raise ValueError('nonliteral source inventory member')
    return tuple(result)
previous_inventory = literal_sequence(node.value)
if set(registered).intersection(previous_inventory):
    raise ValueError('a new source is already registered in the retained construction inventory')
after = replace(before, 'SOURCE_FILES = (\n',
    'SOURCE_FILES = (\n    # Explicit whole-Core native source pipeline; host data is not native authority.\n'
    + ''.join('    ' + repr(name) + ',\n' for name in registered))
save(inventory_path, after)
(HERE / 'SOURCE_INVENTORY.diff').write_text(diff(inventory_path, inventory_path, before, after))
(HERE / 'REGISTERED_PATHS.json').write_text(json.dumps(list(registered), indent=2) + '\n')

report = {'schema': 'hepta.audit.native-budgeted-registration-source-draft.v1',
          'source_parent': '4baafe0ca4af8f35816bc4b7953c3f4b3a46d023',
          'retained_native_parent': '352d4edc034859c31fc18eb33c47b36e7d79ee65',
          'new_profile': PROFILE, 'authority_counts': [1920, 1919],
          'only_added_native_source': PROJECTOR,
          'native_executed': False, 'cold_qualified': False,
          'products': {n: {'bytes': pin((ROOT/n).read_bytes())[0],
                           'sha256': pin((ROOT/n).read_bytes())[1]}
                       for n in (NEW_PROFILE, NEW_PREPARE, NEW_WORKER, NEW_DOMAIN, reader_path)}}
(HERE / 'DRAFT.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, sort_keys=True))
