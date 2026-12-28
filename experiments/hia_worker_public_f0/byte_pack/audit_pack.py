"""Verify HIA packer self-issuance and all fixed byte layouts in a sealed observer."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CATALOG = '77caf67b78dd437f39131ab53ef69648edb082e2e41eb9e3e71c47786619d9a7'
PRIOR = '729bd52a78f43e0855ed8369243d4e91cc44aa113721081e32e3097cfdd0e08b'
HEADER = '0bfea35f8ffb4df84c3d6e712ae91d8596ddca42f7834ab2bb28f33e6c47c69f'
BRANCHES = (183, 230, 273, 295, 349, 357, 368, 443, 454, 462, 473, 548, 556,
            652, 663, 674, 682, 693, 763, 774, 783, 797, 810, 823)
STAGES = {'dual_syntax': 'syntax', 'front6': 'gate6', 'dual_core': 'core_src',
          'dual_json': 'json_src', 'dual_backend': 'dual', 'finish6': 'finish_src'}
TOOLS = {'pack5': 'pack5_src', 'pack6': 'pack6_src', 'archive5': 'archive_src'}


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def altered(raw, offset):
    changed = bytearray(raw)
    changed[offset] ^= 1
    return bytes(changed)


def catalog():
    table = (HERE/'evolve.inc').read_bytes()
    need(digest(table) == CATALOG, 'unexpected fixed approvals')
    rows = re.findall(r'\{"(\w+)", "([^"]*)", "([a-f0-9]{64})", ([A-Z]+), (\d+)\}', table.decode())
    pins = {k: (h, int(n), role) for k, _, h, role, n in rows}
    need(len(pins) == len(rows) == 254, 'slot count')
    return rows, pins


def check_image(obs, image, parts):
    from tools.qualify_hia_selfhost_cli import inspect_executable
    inspect_executable(image)
    need(image[1087:] == b''.join(parts), 'six program bodies')
    pos = 1087
    raw = bytearray(image[:pos])
    raw[96:112] = bytes(16)
    for offset, body in zip((338, 432, 537, 641, 752, 882), parts, strict=True):
        delta = struct.unpack_from('<i', raw, offset)[0]
        need(raw[offset-1] == 232 and offset+4+delta == pos, 'stage call')
        raw[offset:offset+4] = bytes(4)
        pos += len(body)
    need(digest(raw) == HEADER, 'wrapper normalization')
    # Remove just the new stage, restore each branch targeting an old exit,
    # then apply the independent four-to-five stage oracle.
    five = raw[:827]+raw[965:]
    for offset in BRANCHES:
        distance = struct.unpack_from('<i', five, offset)[0]
        need(965 <= offset+4+distance < 1087, 'pre-existing exit')
        struct.pack_into('<i', five, offset, distance-138)
    obs.check_header(five)
    need(raw[827:848] == five[372:393], 'save size and clear workspace')
    need(raw[848:886] == five[304:342], 'same bounded byte ABI')
    need(raw[886:890] == bytes.fromhex('4d 8d a4 24') and raw[890:894] == five[314:318],
         'select final output buffer')
    need(raw[894:965] == five[756:827], 'repeat size and ET_EXEC checks')


def audit(root, seed, scratch):
    prior = root/'experiments/hia_worker_public_f0/byte_syntax'
    need(digest((prior/'observe.py').read_bytes()) == PRIOR, 'prior observer')
    sys.path.insert(0, str(prior))
    import observe
    old = observe.Experiment(root, seed, scratch)
    old.build()
    from hepta.hia_agent_assembly import assemble_program
    from tools.qualify_hia_selfhost_cli import inspect_executable
    from tools.generate_hia_native_filter import template
    rows, pins = catalog()
    data = {}
    refusals = {}

    def keep(key, raw):
        need(pins[key][:2] == (digest(raw), len(raw)), 'unapproved '+key)
        if key in data:
            need(data[key] == raw, 'unstable reissue '+key)
        data[key] = raw
        return raw

    def run(app, raw, reject=False):
        pin, _, role = pins[app]
        need(role == 'EXE', 'test data cannot run')
        result = old.native.call(scratch, data[app], pin, raw, refusal=reject)
        if reject:
            refusals[app] = refusals.get(app, 0)+1
        return result

    def issue(app, target, *keys, reverse=False):
        items = [data[key] for key in keys]
        if len(items) == 1:
            raw = items[0]
        else:
            raw = b''.join(bytes(16)+part for part in sorted(items, key=digest, reverse=reverse))
        return keep(target, run(app, raw))

    for k, path, _, role, _ in rows:
        if role == 'SOURCE':
            keep(k, ((HERE/path[1:]) if path.startswith('@') else root/path).read_bytes())
        elif k in old.data and pins[k][:2] == (digest(old.data[k]), len(old.data[k])):
            keep(k, old.data[k])
    for k in ['bind6', 'anchor6']:
        keep(k, old.run('seed', data[k+'_src']))
    issue('dual_backend', 'station6', 'station_src')
    issue('station6', 'hot6', 'front_src', 'entry', 'extra6')
    issue('bind6', 'norm6', 'hot6', 'signature')
    issue('anchor6', 'gate6', 'norm6')
    issue('dual_backend', 'front6', 'gate6')
    issue('dual_backend', 'finish6', 'finish_src')
    descriptions = {}
    for name, original in TOOLS.items():
        src = issue('station6', name+'_exec', original)
        expected = data[original].split(b'\n', 1)
        need(src == expected[0].rsplit(b' ', 1)[0]+b' selfhost_exec\n'+expected[1], 'module profile')
        canonical = assemble_program(src)
        raw = issue('dual_backend', name+'_ordinary', name+'_exec')
        direct = issue('finish6', name+'_direct', name+'_ordinary')
        flat = run('dual_backend', data[original])
        need(raw[542:] == direct[489:] == flat, 'changed machine code '+name)
        inspect_executable(raw)
        inspect_executable(direct)
        header, hole = template(output_bytes=64 << 20, workspace_bytes=32 << 20)
        expected = bytearray(header)
        struct.pack_into('<QQ', expected, 96, len(direct), len(direct))
        struct.pack_into('<i', expected, hole, 489-hole-4)
        need(len(expected) == 489 and expected+flat == direct, 'filter envelope '+name)
        for i in [0, 8, 24, 96, 104, 489, 542, len(raw)//2, len(raw)-1]:
            run('finish6', altered(raw, i), True)
        run('finish6', raw[:-1], True)
        descriptions[name] = {'source_core': canonical.sha256, 'standard': pins[name+'_ordinary'][:2],
                              'large': pins[name+'_direct'][:2], 'body_sha256': digest(flat)}

    def package(reverse):
        for label, inputs in [
                ('adapter6', ('adapter_text',)), ('station6', ('station_src',)),
                ('archive6_flat', ('archive6_src',))]:
            issue('dual_backend', label, *inputs)
        issue('station6', 'archive6_request', 'archive6_flat')
        issue('adapter6', 'archive6', 'archive6_request')
        issue('archive6', 'first6', 'dual_syntax', 'front6', 'finish6', reverse=reverse)
        packet = issue('archive6', 'packet6', 'first6', 'dual_core', 'dual_json', 'dual_backend',
                       reverse=reverse)
        pieces = [data[k][542:] for k in STAGES]
        lengths = [len(x) for x in pieces]
        meta = struct.pack('<8s7Q', b'HIA6CP01', *lengths[1:5], 2, lengths[0], lengths[5])
        need(packet == meta+b''.join(pieces), 'archive ordering')
        issue('archive6', 'packet6', 'packet6')
        six = issue('pack6_direct', 'program6', 'packet6')
        check_image(observe, six, pieces)
        issue('archive5_direct', 'dual_first', 'dual_syntax', 'dual_front', reverse=reverse)
        issue('archive5_direct', 'dual_packet', 'dual_first', 'dual_core', 'dual_json',
              'dual_backend', reverse=reverse)
        issue('archive6', 'dual_packet', 'dual_packet')
        five = issue('pack5_direct', 'dual_combined', 'dual_packet')
        need(five == old.data['dual_combined'], 'legacy compiler')
        return [digest(five), digest(six)]

    generations = [package(False)]
    for reverse in [True, False]:
        for target, source in STAGES.items():
            issue('program6', target, source)
        for name in TOOLS:
            issue('program6', name+'_direct', name+'_exec')
        generations.append(package(reverse))
    need(len(set(map(tuple, generations))) == 1, 'compiler drift')

    for bad in ['gate', 'adapter_text', 'archive6_src', 'hot6', 'norm6', *TOOLS.values()]:
        run('program6', data[bad], True)
    for key in [*STAGES.values(), *(name+'_exec' for name in TOOLS)]:
        raw = data[key]
        for mutation in (raw[:-1], altered(raw, len(raw)//2)):
            run('program6', mutation, True)
    for k in ('pack5', 'pack6'):
        current, other = ('packet6', 'dual_packet') if k == 'pack6' else ('dual_packet', 'packet6')
        packet = data[current]
        # The two HIA packers enforce frame shape. The reissued archive is also
        # responsible for allowing only the two approved complete packet identities.
        for position in [0, 63, 128, len(packet)//2, len(packet)-1]:
            run('archive6', altered(packet, position), True)
        run('archive6', packet[:-1], True)
        tool = k+'_direct'
        run(tool, data[other], True)
        run(tool, packet[:-1], True)
        for off in range(0, 64 if k == 'pack6' else 56, 8):
            run(tool, altered(packet, off), True)
    for key in old.users:
        result = issue('program6', 'app_'+key, 'example_'+key)
        need(result == old.run('dual_combined', old.users[key]), 'legacy user image')
        domain = bytes(range(256))
        need(run('app_'+key, domain) == bytes(map(old.formulas[key], domain)), 'domain result')
    for name in observe.PROGRAMS:
        issue('dual_syntax', name+'_expanded', name+'_draft')
        for suffix in ('draft', 'expanded'):
            issue('program6', name+'_encoder', name+'_'+suffix)
    return {'schema': 'hia.public-f0.byte-pack.audit.v1', 'catalog': CATALOG,
            'generations': generations, 'components': {k: pins[k][:2] for k in STAGES},
            'tools': descriptions, 'refusals': refusals, 'users': len(old.users),
            'domain_pairs': len(old.users)*256, 'encoders': len(observe.PROGRAMS),
            'standalone_archive6': pins['archive6'][:2], 'direct_archive6': False}


if __name__ == '__main__':
    if (len(sys.argv) != 4 or sys.argv[1] != '--approve-compiler-selftest'
            or not sys.flags.isolated or not sys.flags.dont_write_bytecode or sys.flags.optimize):
        raise SystemExit(2)
    with tempfile.TemporaryDirectory(prefix='hia-reissue-') as tmp:
        result = audit(Path(sys.argv[2]), Path(sys.argv[3]), Path(tmp))
        print(json.dumps(result, sort_keys=True, indent=2))
