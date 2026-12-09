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


def predecessor(name, raw):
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
    if (any(names.count(name) != 1 for name in RENAMES)
            or set(RENAMES.values()).intersection(names)
            or set(SUPPORT_FILES).intersection(names)):
        raise ValueError('authoring migration caller path inventory differs')
    result['additional_sdist_support'] = [current_path(name) for name in names] + list(SUPPORT_FILES)
    result['current_manifest'] = pin(raw_manifest)
    result['authoring_template_successor'] = {
        'source_base': SOURCE_BASE, 'renames': dict(RENAMES),
        'complete_physical_current': pin(raw_manifest),
        'complete_retained_comparison': pin(prior),
        'complete_inverse_and_forward_replay_verified': True,
        'historical_execution_records_changed': False,
        'native_execution_qualified': False,
    }
    return result
