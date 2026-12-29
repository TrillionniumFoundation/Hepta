"""Check the two added HIA functions under an abstract word-read and SSA-type interface."""
import json
from pathlib import Path
import sys

import z3 as z

sys.path.insert(0,str(Path(__file__).resolve().parent))
from regress import digest, need, asm

WORD = z.BitVecSort(64)
REJECT = -1
OPS = {
    'compare.eq': lambda a,b: a == b, 'compare.ge': z.UGE, 'compare.le': z.ULE,
    'compare.lt': z.ULT, 'compare.ne': lambda a,b: a != b,
    'int.add.wrap': lambda a,b: a+b, 'int.mul.wrap': lambda a,b: a*b,
    'bool.and': z.And, 'bool.or': z.Or, 'bool.not': z.Not, 'select': z.If,
}


def word(n):
    return z.BitVecVal(n, 64)


def evaluate(op, env, call):
    args = [env[k] for k in op['args']]
    name = op['op']
    if name == 'const':
        value = op['attrs']['value']
        result = z.BoolVal(value) if type(value) is bool else word(value)
    elif name == 'call':
        result = call(op['attrs']['function'], args)
    else:
        result = OPS[name](*args)
    target, = op['out']
    env[target['name']] = result


def prove(build):
    data = (build/'shared.hepta').read_bytes()
    need(digest(data)=='69235bf309cffbf8e4ca186132e5952c150ae3401ad226de4732d87904faa4ac', 'compiler source')
    core = asm.assemble_program(data)
    funcs = {f['name']:f for f in core.as_dict()['functions']}
    index, kind, value, view, other, root, root2, mode = z.BitVecs('index kind value view other root root2 mode',64)
    w = z.Array('workspace',WORD,WORD)
    base = word(4096)+index*word(320)
    result = []

    def solve(label, query, expected=z.unsat):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(z.ULT(index,192),query)
        actual = solver.check()
        need(actual == expected, 'failed query '+label+' '+str(actual))
        result.append(dict(label=label,status=str(actual)))

    def call(key, args):
        if key=='f37':
            return z.Select(*args)
        if key=='f9':
            need(args[0].eq(w) and (args[1].eq(value) or args[1].eq(view)), 'type lookup')
            return kind
        if key=='f35':
            need(args[0].eq(w) and z.is_true(z.simplify(args[1]==16)), 'wrong refusal code')
            return word(REJECT)
        need(key=='shared_signature', 'unsupported external call')
        return run(key, args)

    def run(function, args, block='start', depth=0):
        need(depth<48, 'unexpected path length')
        code, = [b for b in funcs[function]['blocks'] if b['id']==block]
        env = {p['name']:v for p,v in zip(code['params'],args,strict=True)}
        for op in code['ops']:
            evaluate(op,env,call)
        term = code['term']
        if term['op']=='ret':
            output, = term['values']
            return env[output]

        def follow(edge):
            return run(function,[env[name] for name in edge['args']],edge['target'],depth+1)
        if term['op']=='jump':
            return follow(term)
        need(term['op']=='branch','unknown terminator')
        c = z.simplify(env[term['cond']])
        if z.is_true(c):
            return follow(term['then'])
        if z.is_false(c):
            return follow(term['else'])
        return z.If(c, follow(term['then']), follow(term['else']))

    def slice_of(name, block, keep, env, result):
        body, = [b for b in funcs[name]['blocks'] if b['id']==block]
        for op in body['ops']:
            if op['out'] and op['out'][0]['name'] in keep:
                evaluate(op,env,call)
        return env[result]

    opcode = z.BitVec('opcode',64)
    callmode = slice_of('f6','b4',('v73','v74','v86','callmode','argmode'),{'v58':opcode},'argmode')
    solve('call opcode only',callmode!=z.If(opcode==358,word(2),word(0)))
    reject = z.Bool('duplicate_error')
    early = slice_of('f4','b12',('callmode','mutable','callsite','candidate','defer','eager','invalid'),
                     {'v116':reject,'v111':mode,'v114':kind},'invalid')
    solve('duplicate hook',early!=z.And(reject,z.Not(z.And(mode==2,kind==7))))
    conflict = slice_of('f58','b14',('sameroot','sameview','kind','writable','mutable','defer','eager','v129'),
                        {'v107':w,'v111':view,'v112':other,'v125':root,'v128':root2},'v129')
    solve('same root with distinct views preserved',
          conflict!=z.And(root==root2,z.Or(view!=other,kind!=7)))

    for n in range(1,17):
        args = [w[569344+i*8] for i in range(n)]
        count = z.Sum(*[z.If(a==value,1,0) for a in args])
        got = run('actual_type',[w,value,base,word(n)])
        allowed = z.BoolVal(False)
        if n in (2,3,4):
            # Enumerate the admitted formal type lists separately from the implementation.
            types = {2:[6,6], 3:[6,6,2], 4:[2,6,6,2]}[n]
            positions = [i for i,t in enumerate(types) if t==6]
            left,right = positions
            allowed = z.And(w[640]==1,w[256]==0,w[1032]==0, count==2,
                args[left]==value,args[right]==value,
                *[w[base+48+i*8]==t for i,t in enumerate(types)],
                z.Or(w[base+184]==2,z.And(w[base+184]==3,w[base+208]==4)),
                w[base+192]==6,w[base+200]==6,
                w[base+216]==left+1,w[base+224]==right+1)
            solve('nonempty profile '+str(n),z.And(kind==7,allowed,got==6),z.sat)
        fallback = z.If(allowed,word(6),word(REJECT))
        expected = z.If(z.Or(kind!=7,count==1),kind,fallback)
        solve('actual type arity '+str(n),z.And(count>=1,got!=expected))

    return dict(schema='hepta.hia.shared-local-queries.v1', queries=result, core=core.sha256,
                solver=z.get_version_string(),source_sha256=digest(data),
                driver_sha256=digest(Path(__file__).read_bytes()),machine_translation_proved=False)


if __name__=='__main__':
    print(json.dumps(prove(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
