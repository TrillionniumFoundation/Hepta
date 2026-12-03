from pathlib import Path
import ast, base64, hashlib, json, re, zlib

ROOT = Path('/tmp/u15-source-failures-readback-a0c846c577cc/source-review')
CURRENT = Path('/tmp/unified-source-u15-v3-readback-a0c846c577cc/changed-source')
REL = 'tools/generate_hia_cold_toolchain_build.py'
original = (ROOT / 'before' / REL).read_bytes()
assert hashlib.sha1(b'blob '+str(len(original)).encode()+b'\0'+original).hexdigest() == '4ac681fba22707df4de3ef5606519e91900466d3'

history = {}
for role, function, current_pin, previous_pin in (
    ('core_admission', 'f32', '79cc9309040f3d48e840b313bfed75673f4b082fd23cd95c3bb9c399ba4eb4e2', '68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c'),
    ('json_canonical', 'f12', '5911f2842c10822306f30c27b1b279d28510d736b3a382f0c2b27473dad7f82e', '531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d'),
):
    path = 'examples/hia_bootstrap/seed_front_bulk/'+role+'.hepta'
    old = (ROOT/'before'/path).read_bytes()
    current = (CURRENT/path).read_bytes()
    assert hashlib.sha256(current).hexdigest() == current_pin
    # The complete preimage is the fresh original Git blob; bind it below.
    assert hashlib.sha256(old).hexdigest() == previous_pin
    if role == 'json_canonical':
        assert hashlib.sha1(b'blob '+str(len(old)).encode()+b'\0'+old).hexdigest() == 'd42e087272f4594afa6a5ed0087f70c8005d921e'
    def functions(raw):
        matches = list(re.finditer(rb'^fn ([a-z0-9_]+)\(', raw, re.M))
        return {m[1].decode(): (m.start(), matches[i+1].start() if i+1<len(matches) else len(raw)) for i,m in enumerate(matches)}
    a, b = functions(old), functions(current)
    assert list(a) == list(b)
    changed = [name for name in a if old[slice(*a[name])] != current[slice(*b[name])]]
    assert changed == [function]
    old_start, old_end = a[function]
    start, end = b[function]
    assert old_start == start and old[:start] == current[:start] and old[old_end:] == current[end:]
    before_function, after_function = old[old_start:old_end], current[start:end]
    restored = current[:start]+before_function+current[end:]
    assert restored == old and restored[:start]+after_function+restored[start+len(before_function):] == current
    history['seed_front_bulk/'+role] = {
        'current_bytes':len(current), 'current_sha256':hashlib.sha256(current).hexdigest(),
        'historical_bytes':len(old), 'historical_sha256':hashlib.sha256(old).hexdigest(),
        'function':function, 'offset':start, 'current_function_bytes':len(after_function),
        'current_function_sha256':hashlib.sha256(after_function).hexdigest(),
        'historical_function_bytes':len(before_function), 'historical_function_sha256':hashlib.sha256(before_function).hexdigest(),
        'historical_function_zlib_base64':base64.b64encode(zlib.compress(before_function,9)).decode(),
    }

helper = '''
# These are source predecessors of two explicitly optimized frontend functions.
# Runtime plans validate the complete captured current source, reconstruct the
# exact predecessor, and validate that complete predecessor before emitting the
# original bootstrap lane. The derived lane separately projects current bytes.
FRONTEND_SOURCE_HISTORY = @HISTORY@


def frontend_source_predecessor(current, role):
    """Return a checked source preimage, never a compiler image or observation."""
    from base64 import b64decode
    from zlib import decompress
    row = FRONTEND_SOURCE_HISTORY[role]
    if len(current) != row['current_bytes'] or sha256(current).hexdigest() != row['current_sha256']:
        raise ValueError('complete current frontend source differs: ' + role)
    start = row['offset']
    end = start + row['current_function_bytes']
    if not 0 < start < end < len(current):
        raise ValueError('frontend source inverse bounds: ' + role)
    current_function = current[start:end]
    historical_function = decompress(b64decode(row['historical_function_zlib_base64'], validate=True))
    if (sha256(current_function).hexdigest() != row['current_function_sha256']
            or len(historical_function) != row['historical_function_bytes']
            or sha256(historical_function).hexdigest() != row['historical_function_sha256']):
        raise ValueError('complete frontend function inverse differs: ' + role)
    historical = current[:start] + historical_function + current[end:]
    if (len(historical) != row['historical_bytes']
            or sha256(historical).hexdigest() != row['historical_sha256']):
        raise ValueError('complete historical frontend source differs: ' + role)
    if historical[:start] + current_function + historical[start+len(historical_function):] != current:
        raise ValueError('frontend source inverse does not round trip: ' + role)
    return historical, historical_function

'''.replace('@HISTORY@', json.dumps(history, indent=4))

method = '''    def frontend_history_pair(self, role, profile):
        """Emit historical bootstrap and current derived source lanes separately."""
        row = FRONTEND_SOURCE_HISTORY[role]
        raw = (self.build.root / (BOOT + role + '.hepta')).read_bytes()
        historical, historical_function = frontend_source_predecessor(raw, role)
        p = self.p
        current = self.source(BOOT + role + '.hepta')
        observed = p.sha256(current)
        expected = p.literal(bytes.fromhex(row['current_sha256']))
        p.compare(observed, expected, label=role + ':complete-current-source-identity')
        p.drop(observed, expected)
        start = row['offset']
        end = start + row['current_function_bytes']
        prefix = p.slice(current, 0, start)
        function = p.literal(historical_function, label=role + ':historical-function-source')
        suffix = p.slice(current, end, len(raw)-end)
        predecessor = p.concat(prefix, function, suffix, label=role + ':source-predecessor-from-current')
        observed = p.sha256(predecessor)
        expected = p.literal(bytes.fromhex(row['historical_sha256']))
        p.compare(observed, expected, label=role + ':complete-historical-source-identity')
        p.drop(prefix, function, suffix, observed, expected)
        core = call(p, self.A, predecessor, argv=('hia-seed-assembly', '--agent-compact'),
                    label=role + ':historical-source-to-Core')
        p.drop(predecessor)
        projected = self.projected(core)
        original = call(p, self.seed(profile), projected,
                        label=role + ':independent-' + profile + '-machine-emission')
        p.drop(core, projected)
        current_core = self.core(role)
        current_projected = self.projected(current_core)
        cached = call(p, self.seed('cold-bulk-word'), current_projected,
                      label=role + ':derived-current-frontend-machine-emission')
        p.drop(current_core, current_projected)
        self.flats[role] = original
        return original, cached

'''

text = original.decode()
edits = [
    ('PROJECTOR_FRONT = "seed_front_bulk/evaluate_reference_wire"\n', 'PROJECTOR_FRONT = "seed_front_bulk/evaluate_reference_wire"\n'+helper),
    ('    def frontend_pair(self, role, profile):\n', method+'    def frontend_pair(self, role, profile):\n'),
    ('            raise ValueError("dual frontend emission requires one fresh frontend source")\n        core = self.core(role)\n', '            raise ValueError("dual frontend emission requires one fresh frontend source")\n        if role in FRONTEND_SOURCE_HISTORY:\n            return self.frontend_history_pair(role, profile)\n        core = self.core(role)\n'),
    ('        """Emit both frontends from one current, observed source projection.\n\n        The original emission still rebuilds the exact historical root. The\n        extra emission is a separate native call through the freshly rebuilt\n        cold backend, with its own process receipt and complete journal.\n        """', '        """Emit bootstrap and derived frontends from explicitly admitted source views.\n\n        Reviewed source successors reconstruct a completely pinned predecessor\n        for the historical root, then independently project the current source\n        for the derived frontend. Other roles retain their original single\n        projection. Every native emission keeps its receipt and full journal.\n        """'),
]
for before, after in edits:
    assert text.count(before) == 1
    text = text.replace(before, after, 1)
inverse = text
for before, after in reversed(edits):
    assert inverse.count(after) == 1
    inverse = inverse.replace(after, before, 1)
assert inverse.encode() == original
ast.parse(text)
destination = ROOT/'after'/REL
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_text(text)
report = {
    'schema':'hepta.current-frontend-source-predecessor-author.v1',
    'whole_inverse_equal_original_author':True,
    'original_author':{'bytes':len(original),'sha256':hashlib.sha256(original).hexdigest()},
    'candidate_author':{'bytes':len(text.encode()),'sha256':hashlib.sha256(text.encode()).hexdigest()},
    'history':history,
    'edits':[{'before':a,'after':b} for a,b in edits],
    'qualification':False,
}
(ROOT/'author-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('history','edits')}))
