"""Independent direct-tool, packet and self-identity checks. No unknown ELF is started."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CATALOG = '58580ed5cbeebc2509f51cd0d4cd58e966869ff0c6151faefa5cd17d484e12dd'
BASE = 'ab62bdac8ee1ed2058d6f0203d9864a89435ed52656cc6c502171b3cd744658a'
PRIOR = '729bd52a78f43e0855ed8369243d4e91cc44aa113721081e32e3097cfdd0e08b'
GUARDIAN = '7b9acbf6ba6796eaa627aa54265996df2d03f01c3d6361fbee9cf07f69325fdb'
COMMAND = struct.pack('<8Q', 5, 0, 0, 0, 0, 0, 0, 0)
STAGES = {'dual_syntax': 'syntax', 'front7': 'gate7', 'dual_core': 'core_src',
          'dual_json': 'json_src', 'dual_backend': 'dual', 'finish7': 'finish7_src'}
TOOLS = {'station6': 'station_src', 'adapter6': 'adapter_text', 'archive6': 'archive6_exec',
         'pack5_direct': 'pack5_exec', 'pack6_direct': 'pack6_exec', 'archive5_direct': 'archive5_exec'}
DIRECT = {**STAGES, 'front6': 'gate6', 'finish6': 'finish_src', **TOOLS}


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
    for old, new in ((31242, 31920), (31248, 31926), (47433, 48518), (321, 476), (50, 158)):
        core = core.replace(('{"value":%d}' % old).encode(), ('{"value":%d}' % new).encode())
    raw = (HERE/'commands.hepta.inc').read_bytes()+core+(HERE/'approve.hepta.inc').read_bytes()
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
    from hepta.hia_program_runtime import _Machine, _Owner, _View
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

    def author(reverse):
        front = issue('approver', 'gate7', 'entry7', 'gate6', 'suffix7', reverse=reverse)
        lo, hi = (data['gate6'].index(key) for key in (b'  decimal:u64', b'fn f74('))
        need(front == data['entry7']+data['gate6'][lo:hi]+data['suffix7'], 'front body')
        canonical = bytearray(front)
        slots = [1563+41*i for i in range(8)]
        for at in slots:
            canonical[at:at+11] = b'10000000000'
        for at, limb in zip(slots, struct.unpack('<8I', sha256(canonical).digest()), strict=True):
            need(front[at:at+11] == str(10**10+limb).encode(), 'front self reference')
        for k, path in [('pack5', 'pack5_src'), ('pack6', 'pack6_src'),
                        ('archive5', 'archive_src'), ('archive6', 'archive6_src')]:
            raw = issue('approver' if k == 'archive6' else 'station6', k+'_exec', path)
            header, body = data[path].split(b'\n', 1)
            need(raw == header.rsplit(b' ', 1)[0]+b' selfhost_exec\n'+body, 'module role')

    def package(reverse):
        issue('archive5_direct', 'dual_first', 'dual_syntax', 'dual_front', reverse=reverse)
        issue('archive5_direct', 'dual_packet', 'dual_first', 'dual_core', 'dual_json',
              'dual_backend', reverse=reverse)
        issue('archive6', 'dual_packet', 'dual_packet')
        five = issue('pack5_direct', 'dual_combined', 'dual_packet')
        need(five == old.data['dual_combined'], 'predecessor')
        result = [digest(five)]
        for version, tool, stages in [('6', 'archive6', audit_pack.STAGES), ('7', 'approver', STAGES)]:
            first, packet = 'first'+version, 'packet'+version
            issue(tool, first, 'dual_syntax', 'front'+version, 'finish'+version, reverse=reverse)
            issue(tool, packet, first, 'dual_core', 'dual_json', 'dual_backend', reverse=reverse)
            bodies = [data[k][542:] for k in stages]
            sizes = list(map(len, bodies))
            meta = struct.pack('<8s7Q', b'HIA6CP01', *sizes[1:5], 2, sizes[0], sizes[5])
            need(data[packet] == meta+b''.join(bodies), 'packet layout')
            issue(tool, packet, packet)
            image = issue('pack6_direct', 'program'+version, packet)
            audit_pack.check_image(observe, image, bodies)
            result.append(digest(image))
        return result

    author(False)
    for target, key in DIRECT.items():
        if target in TOOLS and target not in ('adapter6', 'station6'):
            continue
        issue('dual_backend', target, key)
    for name in ('pack5', 'pack6', 'archive5', 'archive6'):
        target = name if name == 'archive6' else name+'_direct'
        raw = issue('dual_backend', name+'_ordinary', name+'_exec')
        new = issue('finish7', target, name+'_ordinary')
        header, hole = template(output_bytes=64 << 20, workspace_bytes=32 << 20)
        expected = bytearray(header)
        struct.pack_into('<QQ', expected, 96, len(new), len(new))
        struct.pack_into('<i', expected, hole, 489-hole-4)
        need(expected+raw[542:] == new, 'filter envelope')
        inspect_executable(new)
        for at in (8, 24, 96, 104, 489, 542, len(raw)//2, len(raw)-1):
            run('finish7', audit_pack.altered(raw, at), True)
        run('finish7', raw[:-1], True)
    issue('dual_backend', 'archive6_flat', 'archive6_src')
    generations = [package(False)]
    for reverse in (True, False):
        for target, key in DIRECT.items():
            issue('program7', target, key)
        issue('station6', 'archive6_request', 'archive6_flat')
        need(run('adapter6', data['archive6_request']) == data['archive6'], 'independent filter')
        author(reverse)
        generations.append(package(reverse))
    need(len(set(map(tuple, generations))) == 1, 'compiler drift')
    for key in set(DIRECT.values()):
        raw = data[key]
        for payload in [raw[:-1], audit_pack.altered(raw, len(raw)//2)]:
            run('program7', payload, True)
    for i in range(8):
        run('program7', audit_pack.altered(data['gate7'], 1563+41*i+10), True)
    for key in ['gate7', 'finish7_src', *[TOOLS[k] for k in ('archive6', 'station6', 'adapter6')]]:
        run('program6', data[key], True)
    for key in ['archive6_src', 'archive6_ordinary', 'gate', 'hot6', 'norm6', 'imm', 'compact_src']:
        run('program7', data[key], True)
    for reverse in (False, True):
        for keys in [('entry7', 'gate6', 'suffix7'), ('archive6_src',),
                     ('dual_syntax', 'front7', 'finish7'), ('first7', 'dual_core', 'dual_json', 'dual_backend'),
                     ('packet7',)]:
            accepted = request('approver', keys, reverse)
            for at in [8, 63, 64, 128, len(accepted)//2, len(accepted)-1]:
                run('approver', audit_pack.altered(accepted, at), True)
            run('approver', accepted[:-1], True)
    for key in ['dual_packet', 'packet6']:
        run('approver', COMMAND+data[key], True)
    run('archive6', data['packet7'], True)
    domain = bytes(range(256))
    for key in old.users:
        issue('program7', 'app_'+key, 'example_'+key)
        need(run('app_'+key, domain) == bytes(map(old.formulas[key], domain)), 'byte map '+key)
    for name in observe.PROGRAMS:
        issue('dual_syntax', name+'_expanded', name+'_draft')
        for kind in ('draft', 'expanded'):
            issue('program7', name+'_encoder', name+'_'+kind)
        # The sealed observer assumes a request longer than 56 bytes.
        # Check all two-byte requests in Core and retain the native trace separately.
        checked = assemble_program(data[name+'_expanded'])
        for i in range(12):
            expected = old.pins[name+'_reply'+str(i)][:2]
            machine = _Machine(checked, 1024, 0, None, 1)
            src = _Owner(-1, bytearray(divmod(i, 2)))
            out = _Owner(-2, bytearray(32))
            temp = _Owner(-3, bytearray(64))
            count, = machine.invoke(machine.functions['f0'], [_View(src, False), _View(out, True), _View(temp, True)])
            reply = bytes(out.data[:count])
            need((digest(reply), len(reply)) == expected, 'encoder output')
    # Parameter and operator changes span distinct branches and a callee.
    # Only their Core is interpreted. The newly emitted ELF files remain DATA.
    versions = []
    source = old.users['classify']
    for index in range(12):
        low = index*18+3
        high = low+index+1
        xor = index % 2
        doc = source.replace(b'"value":57', b'"value":'+str(high).encode())
        doc = doc.replace(b'"value":48', b'"value":'+str(low).encode())
        if xor:
            doc = doc.replace(b'int.sub.wrap', b'bit.xor')
        checked = assemble_program(doc)
        limits = graph_model.bounds(checked)
        values, _ = graph_model.domain(checked, limits)
        expected = bytes((x ^ low if xor else x-low) if low <= x <= high else 255 for x in domain)
        need(values == expected, 'independent range rule')
        artifact = run('program7', doc)
        inspect_executable(artifact)
        need(artifact == run('program6', doc) == run('dual_combined', doc), 'program drift')
        versions.append([digest(doc), checked.sha256, digest(artifact), digest(values)])
    for field in zip(*versions, strict=True):
        need(len(set(field)) == len(versions), 'duplicate result')
    prohibited = graph_model.controls(old.users)
    for group in prohibited:
        for raw in group.values():
            run('program7', raw, True)
    for key in [b'call(x)', b'decimal(x,digit)', b'value":57']:
        run('program7', source.replace(key, b'broken'), True)
    return {'schema': 'hia.public-f0.byte-cycle.audit.v1', 'catalog': CATALOG,
            'approver': pins['approver'][:2], 'direct': {k: pins[k][:2] for k in DIRECT},
            'generations': generations, 'refusals': refusals,
            'users': len(old.users), 'native_pairs': len(old.users)*256,
            'encoders': len(observe.PROGRAMS), 'encoder_core_results': 36, 'rejected_graphs': sum(map(len, prohibited)),
            'variants': versions, 'variant_core_pairs': 256*len(versions), 'variant_elf_run': False}


if __name__ == '__main__':
    if (len(sys.argv) != 4 or sys.argv[1] != '--approve-compiler-selftest'
            or not sys.flags.isolated or not sys.flags.dont_write_bytecode or sys.flags.optimize):
        raise SystemExit(2)
    with tempfile.TemporaryDirectory(prefix='hia-audit-') as tmp:
        result = audit(Path(sys.argv[2]), Path(sys.argv[3]), Path(tmp))
        print(json.dumps(result, sort_keys=True, indent=2))
