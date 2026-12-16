"""Prepare an unbound, explicit selector draft; never run project code."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

HERE = Path(__file__).resolve().parent
DONOR = Path('/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source')
OLD = 'tools/hia_current_composition_ndu_profile.py'
NEW = 'tools/hia_current_base_ndu_profile.py'
NAMES = (OLD, 'tools/generate_hia_native_worker_sources.py',
         'tools/hia_native_cold_prepare.py', 'tools/hia_selfhost_contract.py', 'MANIFEST.in')

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def save(name, raw):
    path = HERE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise ValueError('refuse overwriting an existing draft: '+str(path))
    path.write_bytes(raw)

def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('non-unique replacement: '+repr(old))
    return text.replace(old, new)

inputs = {name: (DONOR / name).read_bytes() for name in NAMES}
for name, raw in inputs.items():
    save('original/'+name, raw)

text = inputs[OLD].decode()
text = once(text, '"""Select observed current NDU inputs for development package authoring.',
            '"""Select newly observed synchronized-base NDU inputs for package authoring.')
text = once(text, 'SELF = "tools/hia_current_composition_ndu_profile.py"',
            'SELF = "tools/hia_current_base_ndu_profile.py"')
text = once(text, 'PROFILE = "current-composition-ndu-v1"', 'PROFILE = "current-base-ndu-v1"')
text = once(text, 'OBSERVER = "tools/build_hia_current_composition_ndu.py"',
            'OBSERVER = "tools/build_hia_current_base_ndu.py"')
text = once(text, 'EVIDENCE = "docs/hia_current_composition_ndu_evidence/"\nPREVIOUS = EVIDENCE + "predecessor-contract.json"',
            'EVIDENCE = "docs/hia_current_base_ndu_evidence/"\nPREVIOUS = "docs/hia_current_composition_ndu_evidence/predecessor-contract.json"')
for old, new in (
    ('RANK: (18102, "a948698ecef6379fcfa7ca1c28a09057b2aab5a10586712980383e0c59d79966"),', 'RANK: None,'),
    ('REPORT: (40880, "4495d42047157e69b7923a9146f5e00c34d7e6c9b545e2c04292dff2de36e8ef"),', 'REPORT: None,'),
    ('CALLS: (20914, "044b3a6e7c77aa6ae0993f5dc3ee6daed5b0a94e368396063a6ee5459ccf619c"),', 'CALLS: None,'),
    ('AUTHORITY: (114992, "0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924"),',
     'AUTHORITY: (115076, "e7f397672b56dd9a0cd5db61bad16b79954520a19ea658db20f4fdf3e77c4a38"),'),
    ('OBSERVER: (34094, "19bddd2913950b9c9f7f517e2729822b1c27ccb8a9947c0988c87e73bb6c402e"),', 'OBSERVER: None,'),
    ('REPORT_EXPANDED = (263201, "21480e49f4c012a24dec3b7cc1053263993cea2c1b745af20c0802d02078ea8d")', 'REPORT_EXPANDED = None'),
    ('CALLS_EXPANDED = (141810, "ae318ad9c287e43bb25d708ad06d97154be690be5e82f0c0208a1eb8e8e4d810")', 'CALLS_EXPANDED = None'),
    ('OBSERVED_HEAD = "2e364aa1602cbdf56e81c85b3a2b6debf8715466"', 'OBSERVED_HEAD = None'),
    ('OBSERVED_TREE = "68efee672ef5d8d1de5e2e05d74a12b7ab255916"', 'OBSERVED_TREE = None'),
    ('OBSERVED_SOURCE_MAP = "9003cba1ba9136d6a67d94d557ea040e554a487f2bbce7d193942eff9a166922"',
     'OBSERVED_SOURCE_MAP = None\nOBSERVED_SOURCE_FILES = None\nOBSERVED_SOURCE_MAP_BYTES = None\nOBSERVED_CAPTURE_COUNT = None\nOBSERVED_SOURCE_BASE = "1c220c2be4a640d2861fea48610cb55d8998d1d3"\nOBSERVED_ROOT_RECEIPT = (1919, "17911a1aed245c9f3409817046301aca805aa976126c84bd52d06902f1ded51c")'),
):
    text = once(text, old, new)

guard = '''def _require_bound():
    """Unbound drafts cannot select an author or consume a previous observation."""
    def digest(value, length):
        return (type(value) is str and len(value) == length
                and all(character in "0123456789abcdef" for character in value))
    for name, value in tuple(PINS.items()) + (("expanded report", REPORT_EXPANDED),
                                            ("expanded calls", CALLS_EXPANDED)):
        require(type(value) is tuple and len(value) == 2 and type(value[0]) is int
                and 0 < value[0] <= 16 << 20 and digest(value[1], 64),
                "actual current-base observation is not bound: " + name)
    require(digest(OBSERVED_HEAD, 40) and digest(OBSERVED_TREE, 40)
            and digest(OBSERVED_SOURCE_BASE, 40) and digest(OBSERVED_SOURCE_MAP, 64),
            "actual current-base source identity is not bound")
    require(all(type(value) is int and value > 0 for value in
                (OBSERVED_SOURCE_FILES, OBSERVED_SOURCE_MAP_BYTES, OBSERVED_CAPTURE_COUNT)),
            "actual current-base source/capture counts are not bound")


'''
text = once(text, 'class Capture:\n', guard+'class Capture:\n')
text = once(text, '    raw = captured.read(AUTHORITY)\n    if pin(raw) in (PINS[AUTHORITY], CURRENT_AUTHORITY_WRITER_PIN):\n        return raw\n',
            '    raw = captured.exact(AUTHORITY)\n')
text = once(text, 'def checked_observation(captured):\n', 'def checked_observation(captured):\n    _require_bound()\n')
text = once(text, 'and report["source_head"] == OBSERVED_HEAD and report["source_tree"] == OBSERVED_TREE\n',
            'and report["source_head"] == OBSERVED_HEAD and report["source_tree"] == OBSERVED_TREE\n            and report["source_base"] == OBSERVED_SOURCE_BASE\n')
text = once(text, '{"bytes": 4241306, "files": 11221, "sha256": OBSERVED_SOURCE_MAP}',
            '{"bytes": OBSERVED_SOURCE_MAP_BYTES, "files": OBSERVED_SOURCE_FILES,\n                                        "sha256": OBSERVED_SOURCE_MAP}')
text = once(text, 'len(report["postflight"]["captured_inputs"]) == 325',
            'len(report["postflight"]["captured_inputs"]) == OBSERVED_CAPTURE_COUNT')
text = once(text, '    require([row["name"] for row in report["phases"]] == list(PHASES)',
            '    require(report["root_receipt"] == {"bytes": OBSERVED_ROOT_RECEIPT[0],\n                                        "sha256": OBSERVED_ROOT_RECEIPT[1]},\n            "actual seven-root receipt differs")\n    require([row["name"] for row in report["phases"]] == list(PHASES)')
text = once(text, '"tools._captured_current_composition_ndu_observer"',
            '"tools._captured_current_base_ndu_observer"')
text = once(text, '    expected_paths = 1914 if pin(authority_raw) == CURRENT_VM_AUTHORITY_PIN else 1913\n',
            '    expected_paths = 1914\n')
text = once(text, '    captured = Capture(root, read)\n', '    _require_bound()\n    captured = Capture(root, read)\n')
text = once(text, '    authority_capture = Capture(ROOT)\n', '    _require_bound()\n    authority_capture = Capture(ROOT)\n')
ast.parse(text)
save('source/'+NEW, text.encode())

worker = inputs['tools/generate_hia_native_worker_sources.py'].decode()
worker = once(worker, "choices=('current-composition-ndu-v1',)",
              "choices=('current-composition-ndu-v1', 'current-base-ndu-v1')")
worker = once(worker, "            command = [sys.executable, '-m', 'tools.hia_current_composition_ndu_profile',\n                       '--profile', args.ndu_profile]",
              "            selector = ('tools.hia_current_base_ndu_profile'\n                        if args.ndu_profile == 'current-base-ndu-v1'\n                        else 'tools.hia_current_composition_ndu_profile')\n            command = [sys.executable, '-m', selector, '--profile', args.ndu_profile]")
save('source/tools/generate_hia_native_worker_sources.py', worker.encode())
cold = inputs['tools/hia_native_cold_prepare.py'].decode()
cold = once(cold, 'choices=("current-composition-ndu-v1",)',
            'choices=("current-composition-ndu-v1", "current-base-ndu-v1")')
save('source/tools/hia_native_cold_prepare.py', cold.encode())

registrations = ('tools/build_hia_current_base_ndu.py', NEW,
                 'tests/test_hia_current_base_ndu_profile.py',
                 'docs/HIA_CURRENT_BASE_NDU_PROFILE.md',
                 'docs/hia_current_base_ndu_evidence/report.json.gz',
                 'docs/hia_current_base_ndu_evidence/native-calls.json.gz')
manifest = inputs['MANIFEST.in'].decode()
anchor = 'include docs/hia_current_composition_ndu_evidence/predecessor-contract.json\n'
manifest = once(manifest, anchor, anchor+''.join('include '+name+'\n' for name in registrations))
save('source/MANIFEST.in', manifest.encode())
contract = inputs['tools/hia_selfhost_contract.py'].decode()
anchor = "    'docs/hia_current_composition_ndu_evidence/predecessor-contract.json',\n"
contract = once(contract, anchor, anchor+''.join('    '+repr(name)+',\n' for name in registrations))
save('source/tools/hia_selfhost_contract.py', contract.encode())

checks = {'schema': 'hepta.audit.unbound-current-base-ndu-selector.v1',
          'status': 'UNBOUND_SOURCE_DRAFT_ONLY', 'product_executed': False,
          'historical_qualification_reused': False,
          'input_pins': {name: pin(raw) for name, raw in inputs.items()},
          'preserved_old_selector_bytes': True,
          'unbound_fields': ['PINS[RANK]', 'PINS[REPORT]', 'PINS[CALLS]', 'PINS[OBSERVER]',
                             'REPORT_EXPANDED', 'CALLS_EXPANDED', 'OBSERVED_HEAD', 'OBSERVED_TREE',
                             'OBSERVED_SOURCE_MAP', 'OBSERVED_SOURCE_FILES',
                             'OBSERVED_SOURCE_MAP_BYTES', 'OBSERVED_CAPTURE_COUNT'],
          'registrations': registrations}
old_tree = ast.parse(inputs[OLD]); new_tree = ast.parse(text)
old_defs = {n.name: ast.get_source_segment(inputs[OLD].decode(), n) for n in old_tree.body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
new_defs = {n.name: ast.get_source_segment(text, n) for n in new_tree.body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
preserved = ('require', 'pin', 'canonical', '_object', '_json', '_stamp', 'Capture',
             '_captured_namespace', '_author_view', '_Source', '_Root')
if not all(old_defs[name] == new_defs[name] for name in preserved):
    raise ValueError('original capture/author body changed')
checks['whole_definition_bytes_preserved'] = list(preserved)
checks['changed_definitions'] = sorted(name for name in old_defs if old_defs[name] != new_defs[name])
checks['new_definitions'] = sorted(set(new_defs)-set(old_defs))
checks['draft_outputs'] = {str(path.relative_to(HERE/'source')): pin(path.read_bytes())
                          for path in sorted((HERE/'source').rglob('*')) if path.is_file()}
for name, raw in inputs.items():
    if (DONOR/name).read_bytes() != raw:
        raise ValueError('donor changed during pure source preparation: '+name)
save('STATIC.json', (json.dumps(checks, indent=2, sort_keys=True)+'\n').encode())
save('SELECTOR_FROM_RETAINED.diff', ''.join(difflib.unified_diff(inputs[OLD].decode().splitlines(True),
      text.splitlines(True), fromfile=OLD, tofile=NEW)).encode())
print(json.dumps(checks, indent=2, sort_keys=True))
