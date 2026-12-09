"""Exact naming successor for three development-only Python AST templates.

The generated HIA programs and retained execution records are unchanged. These
finite byte relations recover prior comparison data after capturing the actual
current inputs; they grant no native execution or installation qualification.
"""
from hashlib import sha256
from pathlib import Path

SOURCE_BASE = '7dffa867f8fa6cea68ecc1eafb373196850c0468'
SELF = 'tools/hia_darwin_authoring_templates.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
RENAMES = {
    'authoring/aarch64_darwin_cold_admission/admission.hia':
        'authoring/aarch64_darwin_cold_admission/admission.py.txt',
    'authoring/aarch64_darwin_cold_construction/construction.hia':
        'authoring/aarch64_darwin_cold_construction/construction.py.txt',
    'authoring/aarch64_darwin_leaf_owner/policy.hia':
        'authoring/aarch64_darwin_leaf_owner/policy.py.txt',
}
SUPPORT_FILES = (
    'tests/test_hia_darwin_authoring_templates.py',
    SELF,
)
SOURCE_INPUT_FILES = (
    'tests/test_hia_cli_source_input.py',
    'tools/generate_hia_explicit_source_input.py',
    'examples/hia_bootstrap/core_cli/source_input.hepta',
    'tests/test_hia_explicit_source_input.py',
)
TEMPLATE_MANIFEST = {
    'bytes': 210455,
    'sha256': 'fa3deb7f7e241c94f6a9c96bad163aa0e10cbfb876551e855646210d16c45bcb',
}
SOURCE_INPUT_PRODUCER = 'hepta/hia_nominal_program_native.py'
SOURCE_INPUT_CALLER = 'tests/test_hia_agent_installed_resources.py'
SOURCE_INPUT_RESOURCE = 'examples/hia_bootstrap/core_cli/source_input.hepta'
SOURCE_INPUT_RESOURCE_PIN = {'bytes': 243504, 'sha256': '59f9f8450844ed1c74e015f3d645c35ac03409b2e62e0f6d7d04bc624606f9f3'}
SOURCE_INPUT_ORIGINAL = {
    SOURCE_INPUT_PRODUCER:
        (26012, '3a19ddd7a995188fd5d954e1e70bd3744d8543fda2149c32011fdbb09eac4d53'),
    SOURCE_INPUT_CALLER:
        (116998, '39d82cab36749d97ccd575a80337da9ef43c5046fe91041720eb013914f1f3ee'),
}
SOURCE_INPUT_SOURCE_EDITS = {
    SOURCE_INPUT_PRODUCER: (
        ('    "core_edit/publication_assembly", "elf_static_linker",',
         '    "core_edit/publication_assembly", "core_cli/source_input", "elf_static_linker",'),
        ('    "examples/hia_bootstrap/core_nominal_report_json.hepta",\n'
         '    "examples/hia_bootstrap/core_edit/publication_frontend.hepta",',
         '    "examples/hia_bootstrap/core_nominal_report_json.hepta",\n'
         '    "examples/hia_bootstrap/core_cli/source_input.hepta",\n'
         '    "examples/hia_bootstrap/core_edit/publication_frontend.hepta",'),
    ),
    SOURCE_INPUT_CALLER: (
        ('            self.assertEqual(len(expected),495)',
         '            self.assertEqual(len(expected),496)'),
    ),
}
ORIGINAL = {
    'MANIFEST.in': (210345, 'b85bc40fda3d86441c3dccf417be5d4e2ecb9c4743d49ac91cb8969e74762873'),
    'tools/hia_native_package_custody.py':
        (21319, 'ac2facaf724571503442eb9cbdf7767488c1e45cab3d5adf5eb4ee44220041dc'),
    'authoring/aarch64_darwin_cold_admission/generate.py':
        (8755, 'a3e5347d5f8686dfeec7104a294d19a07ebfe0e6153dc76fb3ce8177230be461'),
    'authoring/aarch64_darwin_cold_construction/generate.py':
        (13109, 'bb21787568346d31b45878d2a10523d6e61a852047e7d9fd4dd99619a201596e'),
    'authoring/aarch64_darwin_leaf_owner/generate.py':
        (13398, '72fcb46c74884983ffd231173ea9e84c68a329afcc99ac3c55a2a5ad66e29f5a'),
    'authoring/aarch64_darwin_cold_admission/admission.hia':
        (9352, '244df3d2b7dc5459469cac55f54f2672bf9abc9f6b10488e9cf3d37606c88852'),
    'authoring/aarch64_darwin_cold_construction/construction.hia':
        (14270, 'e7b5b39e28451c49e9d41ae288fc6fb8c0b64ca21960930d16c110451fe137bf'),
    'authoring/aarch64_darwin_leaf_owner/policy.hia':
        (23449, '19e336d504f61220501c9dfb6d7ec98340a77427efec3112005d85daef28cddc'),
}
EDITS = {
    'MANIFEST.in': tuple((old, new, 1) for old, new in RENAMES.items()),
    'tools/hia_native_package_custody.py': tuple((old, new, 1) for old, new in RENAMES.items()),
    'authoring/aarch64_darwin_cold_admission/generate.py':
        (('admission.hia', 'admission.py.txt', 2),),
    'authoring/aarch64_darwin_cold_construction/generate.py':
        (('construction.hia', 'construction.py.txt', 2),
         ('authored-complete-policy.hia', 'authored-complete-policy.py.txt', 1)),
    'authoring/aarch64_darwin_leaf_owner/generate.py':
        (('policy.hia', 'policy.py.txt', 2),),
}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('authoring migration requires immutable complete bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def bind_reader(read):
    if read(SELF) != EXECUTED_SOURCE or Path(__file__).read_bytes() != EXECUTED_SOURCE:
        raise ValueError('authoring migration executed source differs')


def current_path(previous):
    return RENAMES.get(previous, previous)


def source_input_manifest_predecessor(raw):
    """Recover the complete name-migrated manifest before four explicit inputs."""
    pin(raw)
    suffix = ''.join('include ' + name + '\n' for name in SOURCE_INPUT_FILES).encode()
    if not raw.endswith(suffix):
        raise ValueError('explicit source-input support suffix differs')
    previous = raw[:-len(suffix)]
    if pin(previous) != TEMPLATE_MANIFEST or previous + suffix != raw:
        raise ValueError('complete explicit source-input manifest predecessor differs')
    return previous


def predecessor(name, raw):
    """Compose two exact data relations, retaining the physical current capture."""
    if name == 'MANIFEST.in':
        raw = source_input_manifest_predecessor(raw)
    if name in SOURCE_INPUT_ORIGINAL:
        return source_input_source_predecessor(name, raw)
    return template_predecessor(name, raw)


def source_input_source_predecessor(name, raw):
    """Recover one exact full source before its separately declared input addition."""
    pin(raw)
    if name not in SOURCE_INPUT_ORIGINAL:
        raise ValueError('unknown explicit source-input producer')
    previous = raw
    for before, after in SOURCE_INPUT_SOURCE_EDITS[name]:
        before, after = before.encode(), after.encode()
        if previous.count(after) != 1 or before in previous:
            raise ValueError('explicit source-input producer splice differs: ' + name)
        previous = previous.replace(after, before)
    if (len(previous), sha256(previous).hexdigest()) != SOURCE_INPUT_ORIGINAL[name]:
        raise ValueError('complete explicit source-input producer predecessor differs: ' + name)
    replay = previous
    for before, after in SOURCE_INPUT_SOURCE_EDITS[name]:
        replay = replay.replace(before.encode(), after.encode())
    if replay != raw:
        raise ValueError('complete explicit source-input producer replay differs: ' + name)
    return previous


def nominal_resource_views(raw):
    """Return explicit retained/current tuples from their complete source bytes."""
    import ast
    identity = pin(raw)
    original = SOURCE_INPUT_ORIGINAL[SOURCE_INPUT_PRODUCER]
    if (identity['bytes'], identity['sha256']) == original:
        previous = raw
    else:
        previous = source_input_source_predecessor(SOURCE_INPUT_PRODUCER, raw)
    def resources(source):
        nodes = [node.value for node in ast.parse(source).body
                 if isinstance(node, ast.Assign) and any(
                     isinstance(target, ast.Name) and target.id == 'PACKAGE_RESOURCES'
                     for target in node.targets)]
        if len(nodes) != 1:
            raise ValueError('one complete nominal resource declaration required')
        return ast.literal_eval(nodes[0])
    retained, current = resources(previous), resources(raw)
    expected = retained if raw == previous else (
        *retained[:1], SOURCE_INPUT_RESOURCE, *retained[1:])
    if (type(retained) is not tuple or len(retained) != 10
            or len(set(retained)) != 10 or SOURCE_INPUT_RESOURCE in retained
            or current != expected):
        raise ValueError('complete nominal source-input resource relation differs')
    return retained, current


def template_predecessor(name, raw):
    """Recover only the named exact predecessor; never change physical capture."""
    pin(raw)
    if name not in ORIGINAL:
        return raw
    prior = raw
    suffix = ''.join('include ' + item + '\n' for item in SUPPORT_FILES).encode()
    if name == 'MANIFEST.in':
        if not prior.endswith(suffix):
            raise ValueError('authoring migration support suffix differs')
        prior = prior[:-len(suffix)]
    for old, new, count in EDITS.get(name, ()):
        old, new = old.encode(), new.encode()
        if prior.count(new) != count or old in prior:
            raise ValueError('authoring migration path relation differs: ' + name)
        prior = prior.replace(new, old)
    expected = ORIGINAL[name]
    if (len(prior), sha256(prior).hexdigest()) != expected:
        raise ValueError('complete authoring predecessor differs: ' + name)
    replay = prior
    for old, new, _ in EDITS.get(name, ()):
        replay = replay.replace(old.encode(), new.encode())
    if name == 'MANIFEST.in':
        replay += suffix
    if replay != raw:
        raise ValueError('complete authoring forward replay differs: ' + name)
    return prior


def extend_profile(previous, raw_manifest):
    """Keep old profile records intact and publish a separately bound successor."""
    from copy import deepcopy
    prior = predecessor('MANIFEST.in', raw_manifest)
    if previous['current_manifest'] != pin(prior):
        raise ValueError('authoring migration caller endpoint differs')
    result = deepcopy(previous)
    names = result['additional_sdist_support']
    if set(SOURCE_INPUT_FILES).intersection(names + result['original_sdist_support']):
        raise ValueError('explicit source-input support already declared')
    if (any(names.count(name) != 1 for name in RENAMES)
            or set(RENAMES.values()).intersection(names)
            or set(SUPPORT_FILES).intersection(names)):
        raise ValueError('authoring migration caller path inventory differs')
    result['additional_sdist_support'] = ([current_path(name) for name in names]
                                          + list(SUPPORT_FILES) + list(SOURCE_INPUT_FILES))
    result['current_manifest'] = pin(raw_manifest)
    result['authoring_template_successor'] = {
        'source_base': SOURCE_BASE, 'renames': dict(RENAMES),
        'complete_physical_current': pin(raw_manifest),
        'complete_retained_comparison': pin(prior),
        'complete_name_migration_manifest': dict(TEMPLATE_MANIFEST),
        'complete_inverse_and_forward_replay_verified': True,
        'historical_execution_records_changed': False,
        'native_execution_qualified': False,
    }
    result['source_input_package_successor'] = {
        'additional_sdist_support': list(SOURCE_INPUT_FILES),
        'reference_wheel_nominal_resource': SOURCE_INPUT_RESOURCE,
        'reference_wheel_resource_pin': SOURCE_INPUT_RESOURCE_PIN,
        'retained_nominal_resource_count': 10,
        'current_nominal_resource_count': 11,
        'current_baseline_count': 408,
        'retained_complete_inventory_count': 495,
        'current_complete_inventory_count': 496,
        'complete_physical_current': pin(raw_manifest),
        'complete_retained_comparison': dict(TEMPLATE_MANIFEST),
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'native_execution_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    return result
