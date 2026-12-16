"""Create separate 1919 data/whole-source controls without importing products."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

base = Path('/tmp/hia-current-core-pipeline-package-normal-001/source')
out = Path('/tmp/hia-private-header-pipeline-package-domain-001')
old = 'tests/test_hia_current_core_pipeline_package_domain.py'
new = 'tests/test_hia_private_header_core_pipeline_package_domain.py'
before = (base / old).read_text()
assert len(before.encode()) == 7425 and hashlib.sha1(b'blob 7425\0' + before.encode()).hexdigest() == '5fb28e30f0b52d978d19eb3bdf9e0a8643286b06'
text = before
edits = []

def replace(a, b, count=1):
    global text
    assert text.count(a) == count, (a, text.count(a), count)
    text = text.replace(a, b, count)
    edits.append({'before': a, 'after': b, 'count': count})

replace('for the 1918 domain', 'for the 1919 domain')
replace('Neither older test class is modified or relabelled.',
        'None of the older test classes is modified or relabelled.')
replace('from tools import hia_current_core_pipeline_package_domain as selected',
        'from tools import hia_private_header_core_pipeline_package_domain as selected')
replace('CurrentCorePipelinePackageDomainDataTests', 'PrivateHeaderCorePipelinePackageDomainDataTests')
replace('CurrentCorePipelinePackageSourceTests', 'PrivateHeaderCorePipelinePackageSourceTests')
replace('selected.pipeline.', 'selected.native.', text.count('selected.pipeline.'))
replace('selected.native.PACKER', 'selected.native.HEADER', text.count('selected.native.PACKER'))
replace('test_actual_catalogs_and_packer_extend_the_complete_component_relation',
        'test_actual_catalogs_and_header_extend_the_complete_pipeline_relation')
replace("(1918, 1917)", "(1919, 1918)", 2)
replace("value['component_relation']", "value['pipeline_relation']")
replace("value['named_component_predecessor']", "value['named_pipeline_predecessor']")
replace("'native_source_count': 1917, 'cold_source_count': 1916", 
        "'native_source_count': 1918, 'cold_source_count': 1917")
replace('test_complete_predecessor_or_mixed_catalogs_do_not_select_the_pipeline',
        'test_complete_predecessor_or_mixed_catalogs_do_not_select_the_private_header')
replace('test_all_six_buffers_are_required_complete_and_immutable',
        'test_all_seven_buffers_are_required_complete_and_immutable')
replace('len(selected.CATALOG_INPUTS), 6', 'len(selected.CATALOG_INPUTS), 7')
replace("relation['component_relation']", "relation['pipeline_relation']", 2)
replace('(1917, 1916)', '(1918, 1917)')
replace("        with self.assertRaises(ValueError):\n            self.selected.checked_current_sources(source_profile=selected.previous.PROFILE)",
        "        for profile in (selected.previous.PROFILE, selected.previous.previous.PROFILE):\n            with self.subTest(profile=profile), self.assertRaises(ValueError):\n                self.selected.checked_current_sources(source_profile=profile)")
ast.parse(text)
restored = text
for edit in reversed(edits):
    assert restored.count(edit['after']) == edit['count'], edit
    restored = restored.replace(edit['after'], edit['before'], edit['count'])
assert restored == before
target = out / 'source' / new
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(text)
(out / 'review' / 'TEST_EDITS.json').write_text(json.dumps(edits, indent=2) + '\n')
(out / 'review' / 'TEST.diff').write_text(''.join(difflib.unified_diff(
    before.splitlines(True), text.splitlines(True), fromfile=old, tofile=new)))
print(json.dumps({'bytes': len(text.encode()), 'complete_inverse': True,
                  'test_methods_executed': 0, 'project_imported': False}))
