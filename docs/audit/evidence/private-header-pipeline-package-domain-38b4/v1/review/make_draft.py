"""Pure text adaptation; no project import or product execution."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

BASE = Path('/tmp/hia-current-core-pipeline-package-normal-001/source')
OUT = Path('/tmp/hia-private-header-pipeline-package-domain-001')
OLD = 'tools/hia_current_core_pipeline_package_domain.py'
NEW = 'tools/hia_private_header_core_pipeline_package_domain.py'
before = (BASE / OLD).read_bytes()
assert len(before) == 9446 and hashlib.sha1(b'blob 9446\0' + before).hexdigest() == '1efd706fa1dfdb5441d2c6a3f1d062f4869f1009'
text = before.decode()
edits = []

def replace(old, new, count=1):
    global text
    assert text.count(old) == count, (old, text.count(old), count)
    text = text.replace(old, new, count)
    edits.append({'before': old, 'after': new, 'count': count})

replace('Explicit 1918-source package/caller domain for the current Core pipeline.',
        'Explicit 1919-source package/caller domain for the private-header pipeline.')
replace('The default 1913/1912 reader and separate 1917/1916 component domain retain their\nbehavior. Complete catalog relations and actual packer bytes grant source',
        'The default 1913/1912 reader and separate 1917/1916 and 1918/1917 domains retain\ntheir behavior. Complete catalog relations and actual compiler bytes grant source')
replace('from tools import hia_current_core_package_domain as previous\nfrom tools import hia_current_core_pipeline_native_profile as pipeline',
        'from tools import hia_current_core_pipeline_package_domain as previous\nfrom tools import hia_private_header_core_pipeline_native_profile as native')
replace('package, core = previous.package, previous.core',
        'package, core, pipeline = previous.package, previous.core, previous.pipeline')
replace("SELF = 'tools/hia_current_core_pipeline_package_domain.py'", "SELF = '" + NEW + "'")
replace("TEST = 'tests/test_hia_current_core_pipeline_package_domain.py'",
        "TEST = 'tests/test_hia_private_header_core_pipeline_package_domain.py'")
replace("DOCUMENT = 'docs/HIA_CURRENT_CORE_PIPELINE_PACKAGE_DOMAIN.md'",
        "DOCUMENT = 'docs/HIA_PRIVATE_HEADER_CORE_PIPELINE_PACKAGE_DOMAIN.md'")
replace("PROFILE = 'current-core-native-pipeline-v1'", "PROFILE = 'private-header-core-native-pipeline-v1'")
replace('CATALOG_INPUTS = (*previous.CATALOG_INPUTS, pipeline.PACKER)',
        'CATALOG_INPUTS = (*previous.CATALOG_INPUTS, native.HEADER)')
replace('all six complete native inputs', 'all seven complete native inputs')
replace('all six complete immutable source buffers', 'all seven complete immutable source buffers')
replace('component_authority', 'pipeline_authority', 4)
replace('component_cold', 'pipeline_cold', 4)
replace('pipeline.predecessor_catalog', 'native.predecessor_catalog', 2)
replace('pipeline.compose_catalog', 'native.compose_catalog', 2)
replace('len(paths) == len(set(paths)) == 1918\n            and len(cold_paths) == len(set(cold_paths)) == 1917',
        'len(paths) == len(set(paths)) == 1919\n            and len(cold_paths) == len(set(cold_paths)) == 1918')
replace('not set((*package.SUPPORT, *previous.SUPPORT, *SUPPORT)).intersection(paths)',
        'not set((*package.SUPPORT, *previous.previous.SUPPORT, *previous.SUPPORT, *SUPPORT)).intersection(paths)')
replace('pipeline.pin(sources[pipeline.PACKER]) == pipeline.INPUT_PINS[pipeline.PACKER]',
        'native.pin(sources[native.HEADER]) == native.INPUT_PINS[native.HEADER]')
replace('actual complete packer source differs', 'actual complete compiler source differs')
replace("(component['native_source_count'], component['cold_source_count']) == (1917, 1916)",
        "(component['native_source_count'], component['cold_source_count']) == (1918, 1917)")
replace('retained component relation differs', 'retained pipeline relation differs')
replace("'schema': 'hepta.hia.current-core-pipeline-package-native-domain.v1'",
        "'schema': 'hepta.hia.private-header-core-pipeline-package-native-domain.v1'")
replace("'native_source_count': 1918, 'cold_source_count': 1917,",
        "'native_source_count': 1919, 'cold_source_count': 1918,")
replace("'named_component_predecessor': {", "'named_pipeline_predecessor': {")
replace("'native_source_count': 1917, 'cold_source_count': 1916,",
        "'native_source_count': 1918, 'cold_source_count': 1917,")
replace("'component_relation': component,",
        "'pipeline_relation': component,\n        'named_component_predecessor': component['named_component_predecessor'],")
replace('source_profile == PROFILE == pipeline.PROFILE', 'source_profile == PROFILE == native.PROFILE')
replace('pipeline.parent is core and previous.package is package',
        'native.parent is pipeline and native.component is core\n            and previous.package is package and previous.previous.core is core')
replace('modules = (sys.modules[__name__], previous, pipeline, core, core.ndu, core.reference)',
        'modules = (sys.modules[__name__], previous, native, pipeline,\n               previous.previous, core, core.ndu, core.reference)')
replace('for module in (sys.modules[__name__], previous, pipeline, core):',
        'for module in (sys.modules[__name__], previous, native, pipeline, previous.previous, core):')
replace("        for name, expected in pipeline.INPUT_PINS.items():\n            require(pipeline.pin(selected.base_read(name)) == expected,\n                    'pipeline package complete pipeline source differs: ' + name)",
        "        for module in (pipeline, native):\n            for name, expected in module.INPUT_PINS.items():\n                require(module.pin(selected.base_read(name)) == expected,\n                        'pipeline package complete selected source differs: ' + name)")
replace('for name in (*previous.SUPPORT, *SUPPORT):',
        'for name in (*previous.previous.SUPPORT, *previous.SUPPORT, *SUPPORT):')
for old, new in (('pipeline package', 'private-header package'),
                 ('pipeline caller', 'private-header caller'),
                 ('pipeline additional', 'private-header additional')):
    replace(old, new, text.count(old))
ast.parse(text)
reversed_text = text
for edit in reversed(edits):
    assert reversed_text.count(edit['after']) == edit['count'], edit
    reversed_text = reversed_text.replace(edit['after'], edit['before'], edit['count'])
assert reversed_text.encode() == before
target = OUT / 'source' / NEW
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(text)
(OUT / 'review' / 'HELPER_EDITS.json').write_text(json.dumps(edits, indent=2) + '\n')
(OUT / 'review' / 'HELPER.diff').write_text(''.join(difflib.unified_diff(
    before.decode().splitlines(True), text.splitlines(True), fromfile=OLD, tofile=NEW)))
print(json.dumps({'bytes': len(text.encode()), 'complete_inverse': True,
                  'project_imported': False, 'new_domain_executed': False}))
