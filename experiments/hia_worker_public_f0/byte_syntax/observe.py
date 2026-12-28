"""Rebuild the three approved five-component HIA compilers in a private observer."""
from hashlib import sha256
from itertools import permutations
import json
import os
from pathlib import Path
import platform
import re
import resource
from statistics import median
import struct
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
CATALOG = 'd94f48126f21fc0f350af6b7734310de9e58ca1de8aa289a359cd038fc3c5326'
TOOLS = {
    'byte_handoff/fixed.py': 'b524133b4f8cbc1e21b4adaa48cb8c42de5ab026f606e6be68d4d6d882760acf',
    'byte_evolve/audit.py': '1adbb60c4a644319a7fa333c0d406a0117acc00cda67cbcab2537dcb62acbcf6',
    'byte_address/audit_address.py': '5125c7c5bc3e8ff9c28c1088ecfefacf2baf2c971a577984d2beaf496bc3eef6',
}
PROFILES = ('wide', 'literal', 'dual')
UNITS = dict(syntax='syntax', front='gate', core='core_src', json='json_src', backend='dual')
PROGRAMS = ('short', 'arm', 'classic')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()



def check_header(header):
    from tools.generate_hia_core_workspace_pipeline import template
    original, offsets = template()
    require(len(original) == 855 and tuple(offsets.values()) == (338, 443, 547, 658),
            'original workspace adapter')
    # The five-stage wrapper adds a single 94-byte expansion step. Four
    # pre-existing forward branches cross it. Follow the established ET_EXEC
    # profile for Core frontend and output checks.
    used = bytearray(header[:310]+header[404:])
    for offset in (183, 230, 273, 295):
        displacement = struct.unpack_from('<i', used, offset)[0]
        struct.pack_into('<i', used, offset, displacement-94)
    for offset in (526, 713):
        require(used[offset] == 2, 'wrong ET_EXEC profile')
        used[offset] = 1
    require(used == original, 'changed workspace or mandatory Core stages')


class Experiment:
    def __init__(self, root, seed, scratch):
        base = root / 'experiments/hia_worker_public_f0'
        self.base = base
        self.scratch = scratch
        for path, pin in TOOLS.items():
            require(digest((base/path).read_bytes()) == pin, 'observer dependency ' + path)
        sys.path[:0] = [str(base/p) for p in ['byte_handoff', 'byte_evolve', 'byte_address']] + [str(root)]
        import fixed
        import audit
        import audit_address
        self.audit, self.address = audit, audit_address
        g, q, model, self.native, _, old, *_ = fixed.load(root)
        roster = (HERE/'evolve.inc').read_bytes()
        require(digest(roster) == CATALOG, 'source or image approval changed')
        rows = re.findall(r'\{"(\w+)", "([^"]*)", "([a-f0-9]{64})", ([A-Z]+), (\d+)\}', roster.decode())
        self.pins = {k: (h, int(n), role) for k, _, h, role, n in rows}
        require(len(rows) == len(self.pins) == 254, 'invalid registry')
        self.data = {}
        for k, path, _, role, _ in rows:
            if role == 'SOURCE':
                src = HERE/path[1:] if path.startswith('@') else root/path
                self.keep(k, src.read_bytes())
        require(seed.resolve(strict=True) == seed, 'use canonical absolute seed path')
        self.keep('seed', seed.read_bytes())
        old.validate_seed(self.data['seed'], root)
        self.users = {**g.examples(q), **q.corpus()}
        self.formulas = {**model.functions(), **q.independent_examples()}
        self.loop = q.inputs()['loop.hepta.inc']
        require(len(self.users) == 28 and self.users.keys() == self.formulas.keys(), 'corpus')
        for k, raw in self.users.items():
            require(self.data['example_'+k] == raw, k)

    def keep(self, key, data):
        require((digest(data), len(data)) == self.pins[key][:2], 'unauthorized result ' + key)
        if key in self.data:
            require(self.data[key] == data, 'unstable bytes ' + key)
        self.data[key] = data
        return data

    def run(self, tool, data, refusal=False):
        pin, _, role = self.pins[tool]
        require(role in ('SEED', 'EXE'), 'not executable')
        return self.native.call(self.scratch, self.data[tool], pin, data, refusal=refusal)

    def issue(self, tool, result, *keys):
        parts = sorted([self.data[k] for k in keys], key=digest)
        raw = parts[0] if len(parts) == 1 else b''.join(bytes(16)+part for part in parts)
        return self.keep(result, self.run(tool, raw))

    def pack(self, profile):
        k = profile+'_'
        self.issue('archive', k+'first', k+'syntax', k+'front')
        self.issue('archive', k+'packet', k+'first', k+'core', k+'json', k+'backend')
        result = self.issue('pack5', k+'combined', k+'packet')
        parts = [self.data[k+label][542:] for label in UNITS]
        expected = struct.pack('<8s6Q', b'HIA5CP01', *map(len, parts[1:]), 2, len(parts[0]))
        require(self.data[k+'packet'] == expected+b''.join(parts), 'frame order')
        header = bytearray(result[:949])
        require(header[96:112] == struct.pack('<2Q', len(result), len(result)), 'ELF length')
        header[96:112] = bytes(16)
        begin = 949
        for offset, body in zip((338, 432, 537, 641, 752), parts):
            require(header[offset-1] == 232 and
                    struct.unpack_from('<i', header, offset)[0] == begin-offset-4, 'stage call')
            header[offset:offset+4] = bytes(4)
            begin += len(body)
        require(result[949:] == b''.join(parts), 'image bodies')
        require(digest(header) == '079c03d100bba20b0f4f59876403fe42fcac3dddb6c1c5a7a8f102ebfdc99cd0',
                'five-stage native filter')
        check_header(header)

    def build(self):
        j = self.issue
        for tool in ('imm_check', 'imm_apply', 'addr_check', 'addr_apply', 'stamp', 'bind',
                     'anchor', 'compose5', 'editor'):
            j('seed', tool, tool+'_src')
        j('editor', 'classic_src', 'original')
        j('editor', 'unsigned_src', 'classic_src', 'u32_patch')
        j('editor', 'compact_src', 'unsigned_src', 's32_patch')
        j('seed', 'direct', 'compact_src')
        j('direct', 'compact', 'compact_src')
        for tool in ('joiner', 'composer'):
            j('compact', tool, 'join_src' if tool == 'joiner' else 'composer_src')
        j('composer', 'adapter_text', 'adapter_raw')
        j('compact', 'adapter', 'adapter_text')
        for stage in ('archive', 'pack5'):
            j('seed', stage+'_flat', stage+'_src')
            j('compose5', stage+'_request', stage+'_flat')
            j('adapter', stage, stage+'_request')
        j('editor', 'core_src', 'admission')
        j('editor', 'json_src', 'json')
        j('editor', 'graph_material', 'graph_entry', 'parser', 'policy', 'graph_extension')
        j('joiner', 'graph_src', 'graph_material')
        j('editor', 'front_src', 'own_entry', 'graph_src', 'identity_src')
        j('compose5', 'syntax', 'route', 'expand')
        j('compose5', 'hot', 'front_src', 'entry', 'extra')
        j('imm_check', 'pred17', 'f17')
        j('imm_apply', 'imm', 'compact_src', 'pred17')
        j('addr_check', 'pred20', 'f20')
        j('addr_apply', 'dual', 'imm', 'pred20', 'address')
        j('stamp', 'signature', 'dual')
        j('bind', 'norm', 'hot', 'signature')
        j('anchor', 'gate', 'norm')
        for profile, engine in zip(PROFILES, ('seed', 'compact', 'wide_backend')):
            for unit, key in UNITS.items():
                j(engine, profile+'_'+unit, key)
            self.pack(profile)

    def examples(self):
        for role, key in UNITS.items():
            yield 'compiler', role, key, 'dual_'+role
        for name in PROGRAMS:
            yield 'author', name, name+'_draft', name+'_encoder'
        for name in self.users:
            yield 'user', name, 'example_'+name, 'app_'+name



def child_cpu_ns():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return round((r.ru_utime + r.ru_stime)*1_000_000_000)


def summarize(rows):
    report = {}
    for category in ('compiler', 'author', 'expanded', 'user'):
        group = [row for row in rows if row[1] == category]
        item = {'pairs': len(group)}
        for timing, index in (('wall', 0), ('cpu', 1)):
            values = {p: [row[4][p][index] for row in group] for p in PROFILES}
            require(all(v > 0 for sample in values.values() for v in sample), 'timer resolution')
            item[timing+'_total_ns'] = {p: sum(v) for p, v in values.items()}
            item[timing+'_median_ns'] = {p: median(v) for p, v in values.items()}
            for ref in ('wide', 'literal'):
                ratios = [x/y for x, y in zip(values[ref], values['dual'])]
                item[timing+'_'+ref+'_over_dual'] = {
                    'faster': sum(v > 1 for v in ratios),
                    'median': round(median(ratios), 6),
                    'aggregate': round(sum(values[ref])/sum(values['dual']), 6),
                    'min': round(min(ratios), 6), 'max': round(max(ratios), 6),
                }
        report[category] = item
    return report


def measure(exp):
    # No executable, source or timing selector comes from the caller.
    core = max(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {core})
    require(os.sched_getaffinity(0) == {core}, 'single CPU required')
    sample = list(exp.examples())
    for name in PROGRAMS:
        exp.issue('dual_syntax', name+'_expanded', name+'_draft')
        sample.append(('expanded', name, name+'_expanded', name+'_encoder'))
    orders = list(permutations(PROFILES))
    rows = []
    # Prepare all validated references outside the measured region.
    for group, name, subject, target in sample:
        for label in PROFILES:
            exp.issue(label+'_combined', target, subject)
    for cycle in range(len(orders)):
        for position, (group, name, subject, target) in enumerate(sample):
            # Six permutations counterbalance every subject's order independently.
            sequence = orders[(position+cycle) % len(orders)]
            times = {}
            for label in sequence:
                app = label+'_combined'
                raw = exp.data[subject]
                start_cpu = child_cpu_ns()
                start = time.perf_counter_ns()
                output = exp.run(app, raw)
                elapsed = time.perf_counter_ns()-start
                cpu = child_cpu_ns()-start_cpu
                require(output == exp.data[target], 'benchmark result '+name)
                times[label] = [elapsed, cpu]
            rows.append([cycle, group, name, sequence, times])
    method = 'sealed input and process start through final stdout receipt, excluding comparison'
    cpu_label = next(line.split(':', 1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                     if line.startswith('model name'))
    return {'schema': 'hia.public-f0.syntax-timing.v1', 'scope': method, 'catalog': CATALOG,
            'host': {'system': platform.system(), 'machine': platform.machine(),
                     'python': platform.python_version(), 'cpu': cpu_label, 'logical_cpu': core},
            'images': {k: exp.pins[k+'_combined'][:2] for k in PROFILES},
            'cycles': len(orders), 'warmups': len(PROFILES)*len(sample),
            'durations': ['wall_ns', 'child_cpu_ns'], 'rows': rows, 'summary': summarize(rows)}



def edit_pairs(exp, fixed, policy):
    from hepta.hia_agent_assembly import assemble_program
    data = exp.data

    def packet(*parts):
        return b''.join(bytes(16)+part for part in sorted(parts, key=digest, reverse=True))

    def revised(first, second):
        part17 = exp.run('imm_check', first)
        part20 = exp.run('addr_check', second)
        immediate = exp.run('imm_apply', packet(data['compact_src'], part17))
        require(immediate == policy.source(data['compact_src'], first), 'f17 text')
        dual = exp.run('addr_apply', packet(immediate, data['address'], part20))
        require(dual == exp.address.reference(immediate, data['address'], second), 'f20 text')
        stamp = exp.run('stamp', dual)
        masked = exp.run('bind', packet(stamp, data['hot']))
        gate = exp.run('anchor', masked)
        require((masked, gate) == policy.bind(data['hot'], dual, fixed.SLOTS), 'new identity')
        return dual, gate

    require(revised(data['f17'], data['f20']) == (data['dual'], data['gate']), 'registered policy')
    fresh = []
    registered = {p[0] for p in exp.pins.values()}
    for i, rule in enumerate(policy.unlisted_rules()):
        op = ('le', 'lt', 'ne', 'ge', 'gt', 'eq')[i % 6]
        x = data['f17'].replace(b'4294967295', str(1000000000+i*104729).encode())
        x = x.replace(b'compare.le', ('compare.'+op).encode())
        y = rule.replace(b'literal', b'magnitude' if i % 2 else b'opcode')
        y = y.replace(b'v88', b'base' if i % 3 else b'reg')
        require(len(x) == len(data['f17']), 'first replacement width')
        compiler, gate = revised(x, y)
        require(all(digest(raw) not in registered for raw in [x, y, compiler, gate]), 'not novel')
        # No build or execution of unregistered compiler images.
        fresh.append([assemble_program(compiler).sha256, assemble_program(gate).sha256])
        if len(fresh) == 9:
            break
    smaller = exp.run('imm_check', data['f17'].replace(b'4294967295', b'123'))
    smaller_text = exp.run('imm_apply', packet(data['compact_src'], smaller))
    exp.run('addr_apply', packet(smaller_text, data['address'], data['pred20']), refusal=True)
    return fresh



def regroup(exp, reference, name, raw, sequence):
    # Alternate author input grouping, without changing any generated instruction.
    # The compiler output is compared as data. It never grants new execution approval.
    prefix = raw[:raw.index(b'  @store8 ')]
    tail = raw[raw.index(b'  written:u32'):]
    items = sequence.split()
    records = []
    for width in range(1, 8):
        lines = []
        for pos in range(0, len(items), width):
            part = items[pos:pos+width]
            code = ','.join(f'p{i}={value}' for i, value in enumerate(part, pos))
            lines.append(f'  @store8 out[{pos}:usize,{len(part)}] {code}\n')
        alternate = prefix+''.join(lines).encode()+tail
        ordinary = exp.data[name+'_expanded']
        require(len(alternate) < 4096 and alternate != raw, 'different bounded draft')
        require(reference._expand(alternate)[0] == ordinary, 'reference changes')
        require(exp.run('dual_syntax', alternate) == ordinary, 'native expansion changes')
        issued = exp.run('dual_combined', alternate)
        require(issued == exp.data[name+'_encoder'], 'new author grouping changed the result')
        records.append(digest(alternate))
    require(len(set(records)) == 7, 'duplicate grouping')
    return records


def audit_all(exp):
    from collections import Counter
    import fixed
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    policy = exp.base/'byte_policy'
    store = exp.base.parent/'hia_store8_authoring'
    pins = {
        policy/'audit_policy.py': 'a1f7ab097b4bf213b2bd96a2b302e31f81ba2d1fd154650ebb9d370fac8df239',
        store/'test_store8.py': 'de6060bf121c6b5d59fbcc0dd24138933cd33db83a463342f0cb04e7651ec32f',
        store/'store8.py': '0e5b18cf0c70e61b45a062c858d3dbaf3b29cf2e3360ea44a8e3df44db4187b2',
    }
    for path, pin in pins.items():
        require(digest(path.read_bytes()) == pin, 'different comparison source')
    sys.path[:0] = [str(policy), str(store)]
    import audit_policy
    import store8
    import test_store8 as reference
    data = exp.data
    fresh = edit_pairs(exp, fixed, audit_policy)
    encoders = {}
    negatives = 0
    for name, (path, pin, sequence) in zip(PROGRAMS, reference.ENCODERS):
        original = (reference.ROOT/path).read_bytes()
        require(digest(original) == pin, 'reference '+name)
        text, raw = reference.encoder_forms(original, sequence)
        require(data[name+'_draft'] == raw, 'author source')
        v2, v1, record = store8.check(raw, original)
        require((text, original) == (v2, v1), 'expanded and canonical text')
        for profile in PROFILES:
            require(exp.issue(profile+'_syntax', name+'_expanded', name+'_draft') == text, 'HIA expansion')
            for suffix in ('draft', 'expanded'):
                exp.issue(profile+'_combined', name+'_encoder', name+'_'+suffix)
            for j in range(6):
                invalid = (HERE/'invalid'/(name+str(j)+'.txt')).read_bytes()
                exp.run(profile+'_combined', invalid, refusal=True)
                negatives += 1
        variants = regroup(exp, store8, name, raw, sequence)
        checked = assemble_program(original)
        for i in range(12):
            source = bytes(divmod(i, 2))
            require(data['req'+str(i)] == source, 'request order')
            machine = reference._Machine(checked, 1024, 0, None, 1)
            inp = reference._Owner(-1, bytearray(source))
            out = reference._Owner(-2, bytearray(32))
            temp = reference._Owner(-3, bytearray(64))
            count, = machine.invoke(machine.functions['f0'], [reference._View(inp, False),
                                    reference._View(out, True), reference._View(temp, True)])
            # The native guardian runs the two-byte requests. This observer keeps its
            # existing minimum sealed request size and checks each expected answer.
            exp.keep(name+'_reply'+str(i), bytes(out.data[:count]))
        encoders[name] = {'regrouped_drafts': variants, 'canonical_sha256': pin, 'stores': len(record['items']),
                          'draft': len(raw), 'ordinary': len(v2), 'program': len(data[name+'_encoder'])}

    results = {}
    for group, name, source, output in exp.examples():
        result = results.setdefault(group, {'f17': Counter(), 'f20': Counter(), 'bytes': Counter()})
        if group == 'compiler':
            assemble_program(data[source])
            variants = [data[p+'_'+name] for p in PROFILES]
            for p in PROFILES:
                exp.issue(p+'_combined', output, source)
        else:
            if group == 'author':
                lowered = store8.check(data[source])[1]
            else:
                core = assemble_program(exp.loop + data[source].split(b'\n', 1)[1])
                lowered = render_assembly(core.as_dict()).encode()
                for p in PROFILES:
                    exp.issue(p+'_combined', output, source)
                expected = bytes(map(exp.formulas[name], range(256)))
                require(exp.run(output, bytes(range(256))) == expected, 'program domain '+name)
            variants = [exp.run(p, lowered) for p in ('seed', 'compact', 'dual_backend')]
            require(variants[-1] == data[output], 'compiler mismatch '+name)

        wide, literal, dual = variants
        result['bytes'].update({key: len(value) for key, value in zip(PROFILES, variants)})
        result['f17'].update(exp.audit.compare(exp.scratch, wide, literal, True))
        result['f20'].update(exp.address.compare(exp.audit, exp.scratch, literal, dual,
                                               exp.address.RULES['dense']))
    exp.pack('dual')
    return {'schema': 'hia.public-f0.syntax-audit.v1', 'images': {p: exp.pins[p+'_combined'][:2]
            for p in PROFILES}, 'comparisons': results, 'encoders': encoders,
            'rejected_edits': negatives, 'corpus': len(exp.users), 'domain_pairs': len(exp.users)*256,
            'new_policy_cores': fresh, 'nonregistered_execution': False}


if __name__ == '__main__':
    if (len(sys.argv) != 5 or sys.argv[1] != '--approve-compiler-selftest'
            or sys.argv[4] not in ('audit', 'measure') or not sys.flags.isolated
            or not sys.flags.dont_write_bytecode or sys.flags.optimize):
        raise SystemExit(2)
    with tempfile.TemporaryDirectory(prefix='hia-syntax-') as folder:
        trial = Experiment(Path(sys.argv[2]), Path(sys.argv[3]), Path(folder))
        trial.build()
        payload = audit_all(trial) if sys.argv[4] == 'audit' else measure(trial)
        print(json.dumps(payload, sort_keys=True, separators=(',', ':')))
