"""Independently reissue all HIA-to-AArch64 tools and check each standard layout."""
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CATALOG = '75a64ecd0328e9f3afcff105139a4b7ced3f0bbc2021cdb1cca48a093f9ba4d8'
BASE = 'ab62bdac8ee1ed2058d6f0203d9864a89435ed52656cc6c502171b3cd744658a'
PRIOR = '729bd52a78f43e0855ed8369243d4e91cc44aa113721081e32e3097cfdd0e08b'
GUARDIAN = 'fcf4a3e230b81d5b6cc807532f3472cf6ac15465e085ba5e3fcaa8fa260774a8'
COMMAND = struct.pack('<8Q', 5, 0, 0, 0, 0, 0, 0, 0)
STAGES = {'dual_syntax': 'syntax', 'front8': 'gate8', 'dual_core': 'core_src',
          'dual_json': 'json_src', 'dual_backend': 'dual', 'finish8': 'finish8_src'}
TOOLS = {'station6': 'station_src', 'adapter6': 'adapter_text', 'archive6': 'archive6_exec',
         'pack5_direct': 'pack5_exec', 'pack6_direct': 'pack6_exec', 'archive5_direct': 'archive5_exec'}
ARM = {'arm_graph': 'arm_graph_exec', 'dual_core': 'core_src', 'arm_lower': 'arm_lower_exec',
       'arm_emit': 'arm_emit_src'}
DIRECT = {**STAGES, 'front6': 'gate6', 'finish6': 'finish_src', 'front7': 'gate7',
          'finish7': 'finish7_src', **TOOLS, **ARM, 'arm_pack': 'arm_pack_src'}
FRONT = '5c8b9392c16395f778cfd490bcc9bd7870d96bf34f5f4ee49c4a5019582e7ec0'
ENVELOPE = 'af421537fcd2f92332bfa93dfbf363e7e82bd1cae3fae8ca0689554c61033919'


def digest(raw):
    return sha256(raw).hexdigest()


def need(valid, reason):
    if not valid:
        raise ValueError(reason)


def catalog():
    table = (HERE/'evolve.inc').read_bytes()
    need(digest(table) == CATALOG, 'fixed approvals')
    rows = re.findall(r'\{"(\w+)", "([^"]*)", "([a-f0-9]{64})", ([A-Z]+), (\d+)\}', table.decode())
    pins = {k: (h, int(n), role) for k, _, h, role, n in rows}
    need(len(rows) == len(pins) == 254 and rows[-1][0] == 'approver', 'role order')
    return rows, pins


def guardian(path):
    prior = path.read_bytes()
    core = prior[prior.index(b'fn f1('):]
    for old, new in ((31242, 32141), (31248, 32147), (47433, 49631), (321, 635), (50, 288)):
        core = core.replace(('{"value":%d}' % old).encode(), ('{"value":%d}' % new).encode())
    raw = (path.parent.parent/'byte_cycle/commands.hepta.inc').read_bytes()+core+(HERE/'approve.hepta.inc').read_bytes()
    need(digest(raw) == GUARDIAN, 'guardian source')
    return raw


def audit(root, seed, scratch):
    base = root/'experiments/hia_worker_public_f0'
    for name, approved in [('byte_pack/audit_pack.py', BASE), ('byte_syntax/observe.py', PRIOR)]:
        need(digest((base/name).read_bytes()) == approved, 'audit dependency '+name)
    sys.path[:0] = [str(base/'byte_pack'), str(base/'byte_syntax')]
    import audit_pack
    import observe
    old = observe.Experiment(root, seed, scratch)
    old.build()
    from hepta.hia_agent_assembly import assemble_program
    from tools.generate_hia_native_filter import template
    from tools.generate_hia_core_admission_cli import MAGIC
    from tools.qualify_hia_selfhost_cli import inspect_executable
    import graph_model
    rows, pins = catalog()
    data = {}
    refusals = {}

    def keep(k, raw):
        need(pins[k][:2] == (digest(raw), len(raw)), 'unapproved '+k)
        if k in data:
            need(data[k] == raw, 'unstable '+k)
        data[k] = raw
        return raw

    def run(app, raw, refuse=False):
        h, _, role = pins[app]
        need(role == 'EXE', 'execution role')
        out = old.native.call(scratch, data[app], h, raw, refusal=refuse)
        if refuse:
            refusals[app] = refusals.get(app, 0)+1
        return out

    def request(app, keys, reverse):
        items = [data[k] for k in keys]
        blob = items[0] if len(items) == 1 else b''.join(
            bytes(16)+x for x in sorted(items, key=digest, reverse=reverse))
        return (COMMAND if app == 'approver' else b'')+blob

    def issue(app, target, *keys, reverse=False):
        return keep(target, run(app, request(app, keys, reverse)))

    for k, path, _, role, _ in rows:
        if role == 'SOURCE':
            keep(k, ((HERE/path[1:]) if path.startswith('@') else root/path).read_bytes())
        elif k in old.data and pins[k][:2] == (digest(old.data[k]), len(old.data[k])):
            keep(k, old.data[k])
    gd = guardian(base/'byte_guardian/guardian.hepta')
    flat = old.run('seed', gd)
    issue('dual_backend', 'adapter6', 'adapter_text')
    keep('approver', run('adapter6', struct.pack('<QQ', MAGIC, len(flat))+flat))
    for stage in ['bind6', 'anchor6']:
        keep(stage, old.run('seed', data[stage+'_src']))
    issue('dual_backend', 'station6', 'station_src')
    issue('station6', 'hot6', 'front_src', 'entry', 'extra6')
    issue('bind6', 'norm6', 'hot6', 'signature')
    issue('anchor6', 'gate6', 'norm6')

    direct = base/'byte_arm64/direct'
    sys.path[:0] = [str(direct), str(direct.parent), str(base/'byte_graphs')]
    need(digest((direct/'envelope.py').read_bytes()) == ENVELOPE, 'envelope reference')
    need(digest((direct/'front.json').read_bytes()) == FRONT, 'target corpus')
    import envelope
    import front
    import rebuild
    import test_reference
    import emulate
    import graphs
    import qualify

    def author(reverse):
        for version in ('7', '8'):
            entry, suffix = 'entry'+version, 'suffix'+version
            current = issue('approver', 'gate'+version, entry, 'gate6', suffix, reverse=reverse)
            lo = data['gate6'].index(b'  decimal:u64')
            hi = data['gate6'].index(b'fn f74(')
            need(current == data[entry]+data['gate6'][lo:hi]+data[suffix], 'source assembly')
            slots = [1563+41*i for i in range(8)]
            canonical = bytearray(current)
            for pos in slots:
                canonical[pos:pos+11] = b'10000000000'
            for pos, word in zip(slots, struct.unpack('<8I', sha256(canonical).digest()), strict=True):
                need(current[pos:pos+11] == str(10**10+word).encode(), 'self identity')
        for target, key in [('arm_graph_exec', 'graph_src'), ('arm_lower_exec', 'arm_lower_src'),
                            ('archive6_exec', 'archive6_src'), ('pack5_exec', 'pack5_src'),
                            ('pack6_exec', 'pack6_src'), ('archive5_exec', 'archive_src')]:
            tool = 'approver' if target.startswith('arm_') or target == 'archive6_exec' else 'station6'
            result = issue(tool, target, key)
            prefix, body = data[key].split(b'\n', 1)
            need(result == prefix.rsplit(b' ', 1)[0]+b' selfhost_exec\n'+body, 'profile selection')

    def combine(reverse):
        issue('approver', 'first8', 'dual_syntax', 'front8', 'finish8', reverse=reverse)
        raw = issue('approver', 'packet8', 'first8', 'dual_core', 'dual_json', 'dual_backend', reverse=reverse)
        bodies = [data[k][542:] for k in STAGES]
        sizes = list(map(len, bodies))
        head = struct.pack('<8s7Q', b'HIA6CP01', *sizes[1:5], 2, sizes[0], sizes[5])
        need(raw == head+b''.join(bodies), 'six-stage frame')
        issue('approver', 'packet8', 'packet8')
        app = issue('pack6_direct', 'program8', 'packet8')
        audit_pack.check_image(observe, app, bodies)
        return digest(app)

    author(False)
    for target, key in STAGES.items():
        issue('dual_backend', target, key)
    for stem in ('pack6', 'arm_pack'):
        source, target = ('pack6_exec', 'pack6_direct') if stem == 'pack6' else ('arm_pack_src', stem)
        key = 'pack6_ordinary' if stem == 'pack6' else 'arm_pack_raw'
        raw = issue('dual_backend', key, source)
        lifted = issue('finish8', target, key)
        header, hole = template(output_bytes=64 << 20, workspace_bytes=32 << 20)
        expected = bytearray(header)
        struct.pack_into('<QQ', expected, 96, len(lifted), len(lifted))
        struct.pack_into('<i', expected, hole, 489-hole-4)
        need(expected+raw[542:] == lifted, 'tool entry')
        for pos in (8, 24, 96, 104, 489, 542, len(raw)//2, len(raw)-1):
            run('finish8', audit_pack.altered(raw, pos), True)
    seed_image = combine(False)
    generations = []
    for reverse in (True, False, True):
        author(reverse)
        for target, source in DIRECT.items():
            issue('program8', target, source)
            inspect_executable(data[target])
        stamps = {}
        for n, name in ((3, 'wire_map'), (4, 'arm_map')):
            keys = list(ARM)[:n]
            image = issue('arm_pack', name, *keys, reverse=reverse)
            expected = envelope.expected([data[k][542:] for k in keys])
            need(image == expected, 'AArch64 compiler composition')
            inspect_executable(image)
            stamps[name] = digest(image)
        stamps['program8'] = combine(reverse)
        need(stamps['program8'] == seed_image, 'six-stage handoff')
        generations.append(stamps)
    need(generations[0] == generations[1] == generations[2], 'generation drift')

    def frame(keys):
        return b''.join(bytes(16)+data[k] for k in keys)

    accepted = {}
    approvals = {}
    layout_hashes = {}
    words = re.findall(rb'  digest([01])_([0-3]):u64 = const\(\) \{"value":(\d+)\}', data['arm_pack_src'])
    need(len(words) == 8, 'whole-identity count')
    for n, role in ((3, 'wire_map'), (4, 'arm_map')):
        keys = tuple(ARM)[:n]
        inputs = set()
        for ordering in itertools.permutations(keys):
            blob = frame(ordering)
            keep(role, run('arm_pack', blob))
            inputs.add(digest(blob))
        need(len(inputs) == (6 if n == 3 else 24), 'missing physical layout')
        accepted[role] = len(inputs)
        blob = frame(keys)
        fixed = [int(v) for i, j, v in words if int(i) == n-3]
        need(sha256(blob).digest() == struct.pack('<4Q', *fixed), 'whole-identity commitment')
        approvals[role] = digest(blob)
        layout_hashes[role] = [digest(request('arm_pack', keys, reverse)) for reverse in (False, True)]
        at = 0
        for key in keys:
            size = len(data[key])
            for position in (at, at+15, at+16, at+112, at+16+size//2, at+15+size):
                run('arm_pack', audit_pack.altered(blob, position), True)
            at += 16+size
        for raw in [blob[:-1], blob+b'\x00', frame(keys[1:]), frame(keys[:-1]+keys[:1])]:
            # A four-component prefix can be the other legitimate program. Here
            # the first component is always missing or duplicated.
            run('arm_pack', raw, True)
        forged = bytearray(blob)
        for width in (0, 1, 541, (1 << 64)-1, len(data['dual_core'])):
            struct.pack_into('<Q', forged, 112, width)
            run('arm_pack', bytes(forged), True)
    for key in ('gate8', 'finish8_src', 'arm_graph_exec', 'arm_lower_exec',
                'arm_pack_src', 'arm_emit_src'):
        raw = data[key]
        for altered in (raw[:-1], audit_pack.altered(raw, len(raw)//2)):
            run('program8', altered, True)
    for i in range(8):
        run('program8', audit_pack.altered(data['gate8'], 1563+i*41+10), True)
    for source in ('graph_src', 'arm_lower_src', 'arm_pack_raw', 'packet8'):
        run('program8', data[source], True)
    for keys in [('entry8', 'gate6', 'suffix8'), ('graph_src',), ('arm_lower_src',),
                 ('dual_syntax', 'front8', 'finish8'), ('first8', 'dual_core', 'dual_json', 'dual_backend'),
                 ('packet8',)]:
        for reverse in (False, True):
            payload = request('approver', keys, reverse)
            for offset in (8, 63, 64, len(payload)//2, len(payload)-1):
                run('approver', audit_pack.altered(payload, offset), True)
            run('approver', payload[:-1], True)
    earlier = json.loads((direct/'front.json').read_bytes())
    reference = {**earlier['cases'], **earlier['variants']}
    examples = rebuild.examples(qualify)
    examples.update({k: pair[0] for k, pair in front.variations(examples['classify']).items()})
    examples['boolean'] = test_reference.EXAMPLE.replace(b'  branch pred', b'''  flag:bool = const() {"value":true}
  on:bool = compare.eq(pred,flag)
  choice:bool = select(on,pred,on)
  branch choice''')
    examples['square_max'] = data['example_square_max']
    need(len(examples) == 76 and examples.keys() == reference.keys(), 'target corpus')
    observed = {}
    for name, doc in sorted(examples.items()):
        row = reference[name]
        need(digest(doc) == row['source'], 'unapproved graph')
        wire = run('wire_map', doc)
        image = run('arm_map', doc)
        need((digest(wire), digest(image)) == (row['wire'], row['image']), 'cross-generation target')
        unit = assemble_program(doc)
        need(wire == rebuild.encode(unit) and image == rebuild.emit(wire), 'reference bytes')
        values, ticks = graph_model.domain(unit, graph_model.bounds(unit))
        need(ticks == row['vm_ticks'] and digest(values) == row['domain'], 'domain')
        front.observe_image(emulate, image, values, row['call_sites'])
        observed[name] = [digest(wire), digest(image), digest(values)]
    for pair in (qualify.controls(qualify.corpus()), graph_model.controls(graphs.examples(qualify))):
        for group in pair:
            for doc in group.values():
                for tool in ('wire_map', 'arm_map'):
                    run(tool, doc, True)
    return {'schema': 'hia.public-f0.arm-cycle.audit.v1', 'catalog': CATALOG,
            'seed_image': seed_image, 'generations': generations, 'permutations': accepted,
            'approvals': approvals, 'layouts': layout_hashes,
            'direct': {k: pins[k][:2] for k in DIRECT}, 'approver': pins['approver'][:2],
            'target_hashes': observed, 'target_corpus': FRONT, 'pairs': 256*len(observed),
            'emulated_write_sizes': [256, 255], 'hardware': False, 'refusals': refusals}


if __name__ == '__main__':
    if (len(sys.argv) != 4 or sys.argv[1] != '--approve-compiler-selftest'
            or not sys.flags.isolated or not sys.flags.dont_write_bytecode or sys.flags.optimize):
        raise SystemExit(2)
    with tempfile.TemporaryDirectory(prefix='hia-audit-') as tmp:
        result = audit(Path(sys.argv[2]), Path(sys.argv[3]), Path(tmp))
        print(json.dumps(result, sort_keys=True, indent=2))
