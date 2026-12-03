import ctypes
import hashlib
import json
import pathlib
import sys
import time

BASE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(BASE / 'author-subset'))
from tools.generate_hia_cold_document import bulk_word_document
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage

compiler_bytes = (BASE.parent / 'native-D3-formal-47142578422/compiler-02/hia-formal-cold.native-cold/cold/qualification/base/B3.flat').read_bytes()
compiler_sha = hashlib.sha256(compiler_bytes).hexdigest()
assert compiler_sha == 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
compiler = NativeHiaJsonImage(compiler_bytes, compiler_sha)
old_report = json.loads((BASE / 'microbuild-01/report.json').read_text())
out = BASE / 'microbuild-local-02'
out.mkdir(mode=0o700, exist_ok=True)


def build(label, source, module):
    doc = bulk_word_document(source, module)
    body = render_assembly(doc).encode()
    source_buffer = ctypes.create_string_buffer(body)
    output = ctypes.create_string_buffer(1 << 20)
    work = ctypes.create_string_buffer(1 << 20)
    started = time.monotonic()
    length = int(compiler._entry(source_buffer, len(body), output, len(output), work, len(work)))
    assert 0 < length < 1 << 20, length
    image = output.raw[:length]
    (out / (label + '.hepta')).write_bytes(body)
    (out / (label + '.flat')).write_bytes(image)
    row = {'source_bytes': len(body), 'source_sha256': hashlib.sha256(body).hexdigest(),
           'image_bytes': len(image), 'image_sha256': hashlib.sha256(image).hexdigest(),
           'functions': len(doc['functions']), 'blocks': sum(len(f['blocks']) for f in doc['functions']),
           'ops': sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
           'compile_seconds': time.monotonic() - started}
    print(json.dumps({'label': label, **row}), flush=True)
    return row


for name in ('baseline', 'candidate'):
    source = (BASE / 'microbuild-01' / (name + '-probe.py')).read_text()
    actual = build(name + '-original-readback', source, 'codec_' + name)
    for key in ('source_bytes', 'source_sha256', 'image_bytes', 'image_sha256'):
        assert actual[key] == old_report['products'][name][key], (name, key, actual, old_report['products'][name])

source = (BASE / 'microbuild-01/candidate-probe.py').read_text()
before = '            move_within(w, 940000 + out, pos, amount)'
after = '''            if amount < 8:
                mask = (1 << (amount * 8)) - 1
                preserved = word_load(w, 940000 + out) & (mask ^ 18446744073709551615)
                word_store(w, 940000 + out, preserved | (word_load(w, pos) & mask))
            else:
                move_within(w, 940000 + out, pos, amount)'''
assert source.count(before) == 1
source = source.replace(before, after)
(out / 'candidate-probe.py').write_text(source)
candidate = build('candidate', source, 'codec_candidate')
baseline = (out / 'baseline-original-readback.flat').read_bytes()
(out / 'baseline.flat').write_bytes(baseline)
report = dict(old_report)
report.update(products={'baseline': old_report['products']['baseline'], 'candidate': candidate},
              candidate_source_sha256='7f80110a03c64a8db270cfea9c53bc8c6587ee8f812a06aeee158afb75ebd27b',
              scope='development component only; both original author results reproduced exactly from fixed Git blobs; unknown AI395 job not replayed',
              host_author_source_identity='exact D3 blob subset, no complete checkout or source qualification claim',
              passed=True)
(out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'passed': True, 'report': str(out / 'report.json')}), flush=True)
