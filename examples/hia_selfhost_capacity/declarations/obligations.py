"""Symbolic checks for exactly two initializer functions in the actual HIA Core."""
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
import z3

SOURCE = {'compiler':'f923701f1b0945b42c74590af552c76d952c23ae61f751e796a6cc81e3ff8b45',
          'wide':'05258beb4e04b752111fe6560eee205529752cbb3e4357030760a13dd6f06c27'}
IMAGE = {'compiler':'1c92bc0efa3059bbecb4a8ccbb64eab6ae655d2ae38bf1aa5b65f453d5a50367',
         'wide':'33758efb2748dce71af98d70e57d60f18e45e80951e2ef4898c49d166e5e3315'}
BASE = 'ece206cf786e22138b6fc3684724f8630e1d6cc3fc383a91c0cb1e308fbef6f2'
READER = '84549adc7bd1c014fa6804c3847b6028707ce31df3ba89f8465588e4111a14e9'
NAMES = ('qtyped','qdeclaration_counts')
WIDTH = {'u32':32,'usize':64,'u64':64}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def invoke(command,data):
    result = subprocess.run([command],input=data,env={'PATH':''},timeout=180,
                            capture_output=True,check=True)
    need(result.stdout and not result.stderr,command.name)
    return result.stdout


def bind(out):
    for name,pin in IMAGE.items():
        need(digest((out/'second'/name).read_bytes())==pin,'image '+name)
    reader = (out/'reader.hepta').read_bytes()
    need(digest(reader)==READER and digest((out/'base-wide').read_bytes())==BASE,'reader inputs')
    need(invoke(out/'base-wide',reader)==(out/'reader').read_bytes(),'reader')
    programs,hashes = [],{}
    for name,pin in SOURCE.items():
        source = (out/(name+'.hepta')).read_bytes()
        need(digest(source)==pin,'source '+name)
        wire = invoke(out/'reader',source)
        need(wire==(out/(name+'.json')).read_bytes(),'parsed '+name)
        need(digest(invoke(out/'second/wide',wire))==IMAGE[name],'native image '+name)
        document = json.loads(wire)
        need(document['schema']=='hepta.hia.program.v9','Core schema')
        functions = document['functions']
        table = {f['name']:f for f in functions}
        need(len(functions)==len(table)==939,'unique declarations')
        programs.append({key:table[key] for key in NAMES})
        hashes[name] = digest(wire)
    need(programs[0]==programs[1],'same two Core definitions')
    return programs[0],hashes


class Memory:
    """Independent 64-bit little-endian words at nonoverlapping constant offsets."""
    def __init__(self,prefix,size):
        self.prefix,self.size = prefix,size

    def word(self,offset):
        need(type(offset) is int and 0<=offset<2**64-8 and offset%8==0,'fixed aligned word')
        return z3.BitVec(self.prefix+str(offset),64)


def evaluate(fn,params,table,path,access,stack=()):
    need(fn not in stack and fn in NAMES,'only nonrecursive initializer calls')
    f = table[fn]
    blocks = {b['id']:b for b in f['blocks']}
    need(len(blocks)==len(f['blocks']) and f['returns']==['bool'],'single boolean')

    def edge(block,args,guard,seen):
        need(block not in seen,'acyclic blocks')
        body = blocks[block]
        env = {p['name']:a for p,a in zip(body['params'],args,strict=True)}
        for ins in body['ops']:
            args = [env[x] for x in ins['args']]
            dst, = ins['out']
            typ = dst['type']
            op = ins['op']
            if op=='const':
                literal = ins['attrs']['value']
                value = z3.BoolVal(literal) if typ=='bool' else z3.BitVecVal(literal,WIDTH[typ])
            elif op=='buffer.len':
                value = args[0].size
            elif op=='buffer.load.u64.le':
                source,at = args
                address = z3.simplify(at).as_long()
                value = source.word(address)
                access.append(z3.Implies(guard,z3.UGE(source.size,address+8)))
            elif op=='int.cast':
                need(ins['attrs']=={'mode':'wrap'} and args[0].size()==32 and typ=='u64',
                     'widening conversion')
                value = z3.ZeroExt(32,args[0])
            elif op=='call':
                value = evaluate(ins['attrs']['function'],args,table,guard,access,stack+(fn,))
            else:
                meaning = {'compare.eq':lambda x,y:x==y, 'compare.le':z3.ULE,
                           'compare.ge':z3.UGE, 'compare.gt':z3.UGT,
                           'int.add.wrap':lambda x,y:x+y, 'int.sub.wrap':lambda x,y:x-y,
                           'bool.and':z3.And,'bool.or':z3.Or}
                need(op in meaning,'unsupported '+op)
                value = meaning[op](*args)
            need(z3.is_bool(value) if typ=='bool' else value.size()==WIDTH[typ], 'sort')
            need(dst['name'] not in env,'fresh definition')
            env[dst['name']] = value
        term = body['term']
        if term['op']=='ret':
            result, = term['values']
            return env[result]
        need(term['op']=='branch','conditional branch')
        test = env[term['cond']]

        def enter(target,condition):
            return edge(target['target'],[env[x] for x in target['args']],
                        z3.And(guard,condition),seen+(block,))
        return z3.If(test,enter(term['then'],test),enter(term['else'],z3.Not(test)))

    return edge(f['entry'],params,path,())


def prove(table):
    n = z3.BitVec('n',32)
    initial = z3.Bool('initial')
    reply = Memory('reply',z3.BitVecVal(67108864,64))
    session = Memory('session',z3.BitVec('length',64))
    access = []
    result = evaluate('qtyped',[reply,n,session,initial],table,z3.BoolVal(True),access)
    need(len(access)==16,'all expected loads')
    magic,status,answer,size,cached,active,steps,reserved = [reply.word(i*8) for i in range(8)]
    registry,error,total,count,charged,declared,ready,_,enabled = [
        session.word(100663296+i*8) for i in range(9)]
    empty = z3.And(declared==0,cached==0,steps==0)
    partial = z3.And(enabled==1,z3.UGT(declared,0),z3.ULE(declared,steps))
    allowed = z3.And(
        initial,z3.UGE(session.size,100663368),
        magic==3544421251336456520,status==0,answer==0,active==0,reserved==0,
        z3.UGT(n,64),z3.ULE(n,131072),size==z3.ZeroExt(32,n)-64,
        registry==3544424549871339848,error==0,ready==1,z3.ULE(enabled,1),
        cached==count,steps==charged,z3.ULE(cached,128),z3.ULE(steps,32768),
        z3.ZeroExt(1,total)==z3.ZeroExt(1,count)+16,z3.Or(empty,partial))
    answers = {}

    def check(name,query,expected=z3.unsat):
        solver = z3.SolverFor('QF_BV')
        solver.set(timeout=30000)
        solver.add(query)
        status = solver.check()
        need(status==expected,name+' returned '+str(status))
        answers[name] = str(status)

    check('read_outside_allocation',z3.Not(z3.And(*access)))
    check('unexpected_acceptance',z3.And(result,z3.Not(allowed)))
    check('unexpected_refusal',z3.And(allowed,z3.Not(result)))
    check('unpaid_declaration',z3.And(result,z3.UGT(declared,charged)))
    check('active_instantiation',z3.And(result,active!=0))
    check('empty_initializer',z3.And(result,empty,enabled==0),z3.sat)
    check('symbolic_initializer',z3.And(result,declared==1,steps==62,cached==0),z3.sat)
    check('counter_limits',z3.And(result,declared==1,steps==32768,cached==128),z3.sat)
    return dict(queries=answers,word_loads=len(access),reply_bytes=67108864,
                symbolic_session_length=True,word_bits=64)


def run(out):
    table,hashes = bind(out)
    formula_input = json.dumps(table,sort_keys=True,separators=(',',':')).encode()
    return dict(schema='hepta.hia.declaration-contract.v1',source_sha256=SOURCE,image_sha256=IMAGE,
                wire_sha256=hashes,checked_functions=NAMES,core_slice_sha256=digest(formula_input),
                driver_sha256=digest(Path(__file__).read_bytes()),solver=version('z3-solver'),
                initializer_predicate_only=True,machine_code_refinement_proven=False,**prove(table))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
