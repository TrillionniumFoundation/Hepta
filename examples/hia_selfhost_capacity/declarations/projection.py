"""Return nested record loans to scalar callers with independently chosen buffer sizes."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import ctypes
from itertools import product
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path.cwd()))
from hepta.hia_program import verify_program, HIAProgramRejected
from hepta.hia_program_runtime import execute_program

IMAGE = '1c92bc0efa3059bbecb4a8ccbb64eab6ae655d2ae38bf1aa5b65f453d5a50367'
PINS = {
    "read": (
        "225e2bb405aeaf28c4f259b9e87afe58ef51caf499ddbefc05fe4623575a6169",
        "4cd1d04d5680176e23a6d414895f8d45c66513f3a6254014f79c6b4f02e262a4",
        "37284500d90130791fe2eb044087da746034da7af2bf1cfd619b0995f116daf5"
    ),
    "mut": (
        "4d2e055c6c18aec9ac13524cc1afffd3ac5a5952ad1830764b537df868cdaa45",
        "657466286916b80212f289acb890284bdf7dd00a922d0e28913531b0bf3c61f6",
        "37284500d90130791fe2eb044087da746034da7af2bf1cfd619b0995f116daf5"
    )
}
NAMES = ('lead','first','last')
MODES = (b'elaborate\n', b'composite\n')


def need(ok,message):
    if not ok:
        raise ValueError(message)


def encode(document):
    return json.dumps(document,separators=(',',':')).encode()


def digest(data):
    return sha256(data).hexdigest()


def named(name,typ):
    return dict(name=name,type=typ)


def record(name,fields):
    return dict(name=name,kind='record',params=[],fields=fields)


def op(code, args, out=(), **attrs):
    return dict(op=code,args=args,out=list(out),attrs=attrs)


def function(name, params, returns, effects, ops, result):
    block = dict(id='start',params=params,ops=ops,term=dict(op='ret',values=[result]))
    return dict(name=name,params=params,returns=returns,effects=effects,entry='start',blocks=[block])


def projection(mode):
    typ = mode+'buf'
    pair = [named('first',typ),named('last',typ)]
    holder = [named('lead',typ),named('pair','Views')]
    doc = dict(schema='hepta.hia.composite.v4',module='projection_'+mode,
               types=[record('Views',pair),record('Holder',holder)],functions=[])
    for index,name in enumerate(NAMES):
        selected = 'project_'+name
        path = ['pair',name] if index else ['lead']
        helper = function(selected,[named('bundle','Holder')],[typ],[],
                          [op('record.unpack',['bundle'],holder),op('record.unpack',['pair'],pair)],name)
        helper['return_loans'] = [dict(param='bundle',fields=path)]
        operations = []
        for i in range(3):
            owner = 'owner'+str(i)
            operations.extend([op('buffer.new',['size'+str(i)],[named(owner,'buffer')]),
                               op('borrow.'+mode,[owner],[named('view'+str(i),typ)])])
        operations.extend([
            op('record.make',['view1','view2'],[named('stored','Views')]),
            op('record.make',['view0','stored'],[named('holder','Holder')]),
            op('call',['holder'],[named('selected',typ)],function=selected),
            op('buffer.len',['selected'],[named('length','usize')]),
            op('loan.end',['selected']),
            op('record.unpack',['holder'],holder),
            op('record.unpack',['pair'],pair)])
        for i,field in enumerate(NAMES):
            operations.extend([op('loan.end',[field]),op('owner.drop',['owner'+str(i)])])
        caller = function('size_'+name,[named('size'+str(i),'usize') for i in range(3)],
                          ['usize'],['alloc','read','write','trap'],operations,'length')
        doc['functions'].extend([helper,caller])
    return doc


def submit(command,raw,expected=0):
    proc = subprocess.run([command],input=raw,capture_output=True,env={'PATH':''},timeout=180)
    need(proc.returncode==expected and bool(proc.stdout)==(expected==0) and not proc.stderr,
         f'{command.name} required {expected}, got {proc.returncode} for {digest(raw)}')
    return proc.stdout


def altered(source):
    for index,name in enumerate(NAMES):
        doc = deepcopy(source)
        helper = doc['functions'][index*2]
        helper['return_loans'][0]['fields'] = ['lead'] if index else ['pair','last']
        yield name+'_other_path',doc
        doc = deepcopy(source)
        helper = doc['functions'][index*2]
        helper['blocks'][0]['term']['values'] = [NAMES[(index+1)%3]]
        yield name+'_different_value',doc
        doc = deepcopy(source)
        caller = doc['functions'][index*2+1]
        operations = caller['blocks'][0]['ops']
        del operations[next(i for i,ins in enumerate(operations) if ins['op']=='loan.end')]
        yield name+'_retain_child',doc


def refusals(compiler,source):
    rows = {}
    for label,doc in altered(source):
        raw = encode(doc)
        try:
            verify_program(raw)
        except HIAProgramRejected as exc:
            code = exc.code
        else:
            raise ValueError('expected source rejection '+label)
        for mode in MODES:
            submit(compiler,mode+raw,2)
        rows[label] = dict(original_code=code,source_sha256=digest(raw),elaborate_exit=2,composite_exit=2)
    need(len(rows)==9,'three controls per projection')
    return rows


def examples():
    return list(product((0,1,2,7,64),repeat=3))+[
        (127,1024,65535),(65536,4096,255),(255,65536,4095)]


def execute(reference,image):
    with TemporaryDirectory() as directory:
        td = Path(directory)
        obj,so = td/'candidate.o',td/'candidate.so'
        obj.write_bytes(image)
        subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',so,obj],
                       cwd=td,check=True,timeout=20,env={'PATH':'/usr/bin:/bin'})
        target = ctypes.CDLL(str(so))
        observed = []
        for index,name in enumerate(NAMES):
            symbol = 'size_'+name
            need(not hasattr(target,'project_'+name),'helper exported')
            operation = getattr(target,symbol)
            operation.argtypes = [ctypes.c_size_t]*3
            operation.restype = ctypes.c_size_t
            for sizes in examples():
                vm = execute_program(reference,symbol,list(sizes))
                value = operation(*sizes)
                need(vm['status']=='returned' and list(vm['values'])==[sizes[index]] and value==sizes[index],
                     f'{symbol} {sizes}')
                observed.append([symbol,list(sizes),value])
        return dict(cases=len(observed),results_sha256=digest(encode(observed)))


def inspect(out,kind):
    compiler = out/'second/compiler'
    source = projection(kind)
    raw = encode(source)
    expected = verify_program(raw)
    wire = submit(compiler,MODES[0]+raw)
    actual = verify_program(wire)
    doc = json.loads(wire)
    need(doc==expected.as_dict() and actual.canonical_bytes==expected.canonical_bytes,
         'identical expanded Core')
    need(sorted(doc['exports'])==sorted('size_'+name for name in NAMES),'scalar exports only')
    table = {fn['name']:fn for fn in doc['functions']}
    contracts = {}
    for index,name in enumerate(NAMES):
        fn = table['project_'+name]
        need([p['type'] for p in fn['params']]==[kind+'buf']*3,'flat borrowed arguments')
        formal = fn['params'][index]['name']
        need(fn['return_loans']==[formal],'formal after field selection')
        contracts[name] = dict(slot=index,formal=formal,source_path=source['functions'][2*index]['return_loans'][0])
    image = submit(compiler,MODES[1]+raw)
    prior = out/'prior-compiler'
    need(digest(prior.read_bytes())=='a65737305209059cdac6bf5a6d4cb92f6ef55c89c191fbb3b65d605a195f1d08',
         'previous image')
    need(submit(prior,wire)==image and submit(prior,MODES[1]+raw)==image and submit(compiler,wire)==image,
         'same object through previous and direct Core commands')
    need((digest(raw),digest(wire),digest(image))==PINS[kind],'pinned program and object on '+kind)
    invalid = refusals(compiler,source)
    return dict(kind=kind,source_sha256=digest(raw),wire_sha256=digest(wire),canonical_sha256=expected.sha256,
                object_sha256=digest(image),object_bytes=len(image),contracts=contracts,
                exports=doc['exports'],refused=invalid,**execute(expected,image))


def run(out):
    need(digest((out/'second/compiler').read_bytes())==IMAGE,'current image')
    inputs = examples()
    rows = [inspect(out,kind) for kind in PINS]
    count = sum(row['cases'] for row in rows)
    need(len(inputs)==128 and len(rows)==2 and count==768,'complete cases')
    return dict(schema='hepta.hia.selfhost-capacity.origins-projection.v1',compiler_sha256=IMAGE,
                driver_sha256=digest(Path(__file__).read_bytes()),inputs_sha256=digest(encode(inputs)),
                rows=rows,cases=count,refusals=sum(len(row['refused']) for row in rows),
                platform='Linux x86-64',default_changed=False)


if __name__=='__main__':
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        result = run(Path(sys.argv[1]).resolve(strict=True))
    print(json.dumps(result,indent=2,sort_keys=True))
