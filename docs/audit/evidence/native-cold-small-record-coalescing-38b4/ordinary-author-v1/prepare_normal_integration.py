"""Stage the ordinary-author integration without modifying the actual baseline.

This partial development overlay is not a native qualification. Exact edits
retain complete inverses. All original checking statements are preserved.
"""
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
SOURCE = Path('/tmp/runtime-aa912-journal-component-38b4/source')
STAGE = HERE / 'normal-integration'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def publish(name, raw):
    path = STAGE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise ValueError('stage must be new: ' + name)
    path.write_bytes(raw)
    assert path.read_bytes() == raw
    return pin(raw)


CHANGES = {
    'tools/generate_hia_cold_qualification_driver.py': [
        ('                  codec_lz_dictionary=None):',
         '                  codec_lz_dictionary=None, small_records=None):'),
        ("    from tools.hia_cold_chunk_digest_memo import add_digest_memo\n",
         "    # This final private layer requires the complete current word profile.\n"
         "    # Disabling an earlier layer retains its historical author.\n"
         "    complete_small_record_profile = all((word, digest_memo, raw_index_bypass,\n"
         "                                         codec_word_reductions, codec_lz_dictionary))\n"
         "    if small_records is None:\n"
         "        small_records = complete_small_record_profile\n"
         "    if type(small_records) is not bool:\n"
         "        raise ValueError('small_records must be an explicit boolean')\n"
         "    if small_records and not complete_small_record_profile:\n"
         "        raise ValueError('small records require the complete current word profile')\n"
         "    from tools.hia_cold_chunk_digest_memo import add_digest_memo\n"),
        ('    return guarded_driver_frame(text) if word else text\n',
         '    text = guarded_driver_frame(text) if word else text\n'
         '    if small_records:\n'
         '        from tools.hia_cold_small_record_coalescing import coalesce_small_records\n'
         '        text = coalesce_small_records(text)\n'
         '    return text\n'),
    ],
    'tests/test_hia_cold_lz_dictionary.py': [
        ('after = functions(driver.policy_source(codec_lz_dictionary=True))',
         'after = functions(driver.policy_source(codec_lz_dictionary=True, small_records=False))'),
    ],
    'tests/test_hia_cold_journal_raw_bypass.py': [
        ('new = functions(driver.policy_source(digest_memo=memo, raw_index_bypass=True))',
         'new = functions(driver.policy_source(digest_memo=memo, raw_index_bypass=True, small_records=False))'),
    ],
}
report = {'schema': 'hepta.audit.small-record-normal-integration-stage.v1',
          'baseline': 'aa91273099b1b7e4b358d7e4e19bb2b3263753d3',
          'partial_development_overlay': True, 'native_executed': False,
          'production_default_updated': False, 'files': {}, 'changes': {}}
for name, replacements in CHANGES.items():
    raw = (SOURCE / name).read_bytes()
    text = raw.decode()
    for old, new in replacements:
        assert text.count(old) == 1, name
        text = text.replace(old, new, 1)
    current = text
    for old, new in reversed(replacements):
        assert text.count(new) == 1, name
        text = text.replace(new, old, 1)
    assert text.encode() == raw
    report['files'][name] = publish(name, current.encode())
    report['changes'][name] = {'before': pin(raw), 'after': pin(current.encode()),
                               'complete_inverse_equal': True, 'replacements': replacements}

COPIES = [
    'tools/hia_cold_qualification_driver_syscalls.S',
    'tests/test_hia_cold_codec_word_reductions.py',
    'tests/test_hia_cold_driver_frame.py',
    'tests/test_hia_cold_codec_loops.py',
    'tests/test_hia_cold_bulk_word.py',
    'examples/hia_bootstrap/cold_master_archive.hepta',
    'examples/hia_bootstrap/seed_bulk_backend.hepta',
    'examples/hia_bootstrap/seed_div_bulk_backend.hepta',
]
for name in COPIES:
    report['files'][name] = publish(name, (SOURCE / name).read_bytes())
report['files']['tools/hia_cold_small_record_coalescing.py'] = publish(
    'tools/hia_cold_small_record_coalescing.py', (HERE / 'hia_cold_small_record_coalescing.py').read_bytes())
report['files']['examples/hia_bootstrap/cold_qualification_driver.hepta'] = publish(
    'examples/hia_bootstrap/cold_qualification_driver.hepta', (HERE / 'CANDIDATE_DRIVER.hepta').read_bytes())
publish('tests/__init__.py', b'')
encoded = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
(STAGE / 'STAGE.json').write_bytes(encoded)
print(json.dumps({'stage': str(STAGE), 'files': len(report['files']),
                  'report': pin(encoded), 'actual_baseline_edited': False}, sort_keys=True))
