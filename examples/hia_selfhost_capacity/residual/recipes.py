"""Select only the named entry and syntax profiles in the pinned plan."""
import json
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from plan import proposal
from check import check
from reborrow import checked, need

HERE = Path(__file__).resolve().parent
BLOCK = Path('examples/hia_block_arguments')


def scalar(core):
    doc = core.as_dict()
    if doc['schema'] in ('hepta.hia.program.v6', 'hepta.hia.program.v7'):
        doc['schema'] = 'hepta.hia.program.v8'
    if 'exports' not in doc:
        need(core.scalar_entrypoints, 'no public scalar')
        doc['exports'] = sorted(core.scalar_entrypoints)
    candidate = verify_program(doc)
    need(candidate.as_dict() == doc and candidate.as_dict()['functions'] == core.as_dict()['functions'],
         'changed body or signature')
    return render_assembly(candidate).encode()


def triple(core, key):
    # Reproduce the existing profile's wire spelling. The caller also checks its pinned bytes.
    fn, = [f for f in core.as_dict()['functions'] if f['name'] == key]
    kinds = [v['type'] for v in fn['params']]
    need(kinds in (['readbuf'], ['readbuf','mutbuf'], ['readbuf','mutbuf','u32'])
         and fn['returns'] == ['u32'], 'unexpected triple')
    args = ','.join(['a','b','z'][:len(kinds)])
    load = ('  idx:usize = const() {"value":0}\n  w:u64 = buffer.load.u64.le(c,idx)\n'
            '  z:u32 = int.cast(w) {"mode":"wrap"}\n') if len(kinds) == 3 else ''
    effects = ','.join(fn['effects'])
    sig = '(a:readbuf,b:mutbuf,c:mutbuf)'
    return (f'fn through{sig} -> (u32) effects({effects}) entry(start)\nblock start{sig}\n'
            + load + '  code:u32 = call(' + args + ') {"function":"' + key + '"}\n  ret(code)\nend\n').encode()


def bridge(core, kind, key):
    if kind == 'borrowed entry':
        helper = triple(core, key)
    else:
        need(kind in ('read', 'slot', 'update'), 'unrecognized signature')
        helper = (HERE / (kind + '.hia.inc')).read_bytes()
        if kind != 'slot':
            helper += (HERE / 'index.hia.inc').read_bytes()
    head, body = render_assembly(core).encode().split(b'\n', 1)
    text = head.rsplit(b' ', 1)[0] + b' selfhost_elf\n' + helper + body
    adapted = assemble_program(text).as_dict()
    original = core.as_dict()
    adapted['functions'] = adapted['functions'][-len(original['functions']):]
    adapted['module'] = original['module']
    need(original == adapted, 'wrapper changed the original program')
    return text


def prepare(row, core):
    name, profile = row['name'], row['profile']
    if profile == 'existing':
        records = json.loads((BLOCK/'evidence.json').read_bytes())['rows']
        old, = [r for r in records if r['path'] == name]
        need(old['original'] == core.sha256, 'legacy Core drift')
        for case in old['outputs']:
            kind, key = case['profile'], case['key']
            detail = {}
            if kind == 'borrowed entry':
                data = bridge(core, kind, key)
            elif kind == 'block plan':
                plans = json.loads((BLOCK/'plans.json').read_bytes())
                plan, = [p for p in plans if p['path'] == name]
                candidate, raw, _, _ = proposal(core.as_dict(), plan)
                detail['lemmas'] = check(core.as_dict(), candidate.as_dict(), plan)
                head, body = raw.split(b'\n', 1)
                data = head.rsplit(b' ', 1)[0] + b' selfhost_elf\n' + body
                detail['flat'] = (raw, old['flat']['sha256'])
            else:
                need(kind in ('explicit scalar exports', 'explicit v6 to v8'), 'unknown historical plan')
                data = scalar(core)
            yield kind, key, data, case, detail
    elif profile == 'shared':
        candidate, count = checked(core)
        yield profile, 'scalar', render_assembly(candidate).encode(), None, dict(shared_calls=count, negative_controls=3)
    elif profile == 'scalar':
        yield profile, 'scalar', scalar(core), None, {}
    else:
        yield profile, 'f0', bridge(core, profile, 'f0'), None, {}
