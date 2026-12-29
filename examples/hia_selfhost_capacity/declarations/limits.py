"""Exercise the two nominal declaration ceilings with actual unmodified source requests."""
from hashlib import sha256
from pathlib import Path
import json
import os
import struct
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path.cwd()))
from hepta.hia_program import verify_program,HIAProgramRejected
from hepta.hia_program_composite import _Types, MAX_INSTANTIATIONS, MAX_PARTIAL_DECLARATION_STEPS

HERE = Path(__file__).resolve().parent
FIRST = b'elaborate\n'
SECOND = b'composite\n'
IMAGES = {'second/compiler':'1c92bc0efa3059bbecb4a8ccbb64eab6ae655d2ae38bf1aa5b65f453d5a50367',
          'prior-compiler':'a65737305209059cdac6bf5a6d4cb92f6ef55c89c191fbb3b65d605a195f1d08',
          'probe':'e2376a0de708e3ff8c18e1e2f161bfe3d892dbabe9fdbf741fc8f62dbe1783c5'}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value,separators=(',',':')).encode()


def field(name,typ):
    return dict(name=name,type=typ)


def record(name,fields,params=()):
    return dict(name=name,kind='record',params=list(params),fields=fields)


def ref(name,*args):
    return dict(name=name,args=list(args))


def types(count):
    # One concrete base plus a different mask for every partial instance.
    bits = [field('bit'+str(i),'u8') for i in range(7)]
    result = [record('Many',bits)]
    for start in range(0,count-1,64):
        rows = []
        for mask in range(start,min(start+64,count-1)):
            names = [v['name'] for bit,v in enumerate(bits) if mask & (1<<bit)]
            rows.append(field('x'+str(mask),dict(partial='Many',initialized=names)))
        result.append(record('Mask'+str(start),rows))
    return result


def steps(count):
    # A depth-d tree costs 3 + sum(2**i * (2*i+3) for i in range(d+1)).
    # Each level extends its parent's symbolic argument by a distinct wrapper.
    # Extra unused root arguments add one reference visit each.
    near = count==32767
    depths = [9,8,7,5,1,1,0,0] if near else [9,8,7,5,1,1,1]
    padding = 3 if near else count-32768
    price = sum(3+sum((1<<i)*(2*i+3) for i in range(d+1)) for d in depths)+padding
    need(price==count,'declared tree cost')
    result = [record('Wrap'+str(i),[field('item','T')],['T']) for i in range(2)]
    fields = []
    for index,d in enumerate(depths):
        stem = 'Tree'+str(index)+'At'
        extra = padding if index==len(depths)-1 else 0
        for i in range(d+1):
            children = [] if i==d else [
                field('branch'+str(k),ref(stem+str(i+1),ref('Wrap'+str(k),'T'))) for k in range(2)]
            params = ['T']+['Pad'+str(u) for u in range(extra if i==0 else 0)]
            result.append(record(stem+str(i),children,params))
        base = ref(stem+'0','U',*(['u8']*extra))
        fields.append(field('root'+str(index),dict(partial=base,initialized=[])))
    result.append(record('Family',fields,['U']))
    return result


def run_process(command,source,code=0):
    p = subprocess.run([command],input=source,capture_output=True,timeout=180,env={'PATH':''})
    need(p.returncode==code and bool(p.stdout)==(code==0) and not p.stderr,
         f'{command.name} expected {code} on {digest(source)}, got {p.returncode}')
    return p.stdout


def observation(build, make, count, limit, failure):
    template = (HERE/'definition.v3.fixture').read_bytes()
    need(digest(template)=='ab79ffe929e59303e37c23ee78a767a6c0d80c13150656558c755769f4cf116b','fixture source')
    doc = json.loads(template)
    doc['types'] = definitions = make(count)
    raw = encode(doc)
    key = make.__name__+'_'+str(count)
    request = encode(dict(op='init',definitions=definitions,recursive_chain=True,partial_records=True))
    report = run_process(build/'probe',request)
    values = struct.unpack('<18QB',report)
    header,session,size,ok = values[:8],values[8:17],values[17],values[18]
    admitted = count<=limit
    error = 0 if admitted else failure
    slots,work = (min(count,limit),2*(count-1)) if make is types else (0,count)
    need(header==(3544421251336456520,error,0,size-64,slots,0,work,0) and ok==int(admitted),
         'HIA initializer '+key)
    need(session[:5]==(3544424549871339848,error,16+slots,slots,work) and
         session[6:]==(int(admitted),1,1), 'HIA state '+key)
    row = dict(case=key,source_sha256=digest(raw),source_bytes=len(raw),init_error=error,
               cache=slots,steps=work,declarations=session[5],admitted=admitted)
    current,prior = build/'second/compiler',build/'prior-compiler'
    if admitted:
        public = _Types(definitions,recursive_chain=True,partial_records=True)
        need((len(public.cache),len(public.active),public.partial_declaration_steps,
              len(public.declared_partials))==(slots,0,work,session[5]),'independent counters '+key)
        expected = verify_program(raw)
        for mode in (FIRST,SECOND):
            run_process(prior,mode+raw,2)
        wire = run_process(current,FIRST+raw)
        actual = verify_program(wire)
        need(actual.canonical_bytes==expected.canonical_bytes and expected.as_dict()==json.loads(wire),
             'same complete Core '+key)
        image = run_process(current,SECOND+raw)
        need(run_process(prior,wire)==image==run_process(current,wire),'same object '+key)
        row.update(wire_sha256=digest(wire),product_sha256=digest(image),canonical_sha256=actual.sha256)
    else:
        try:
            verify_program(raw)
        except HIAProgramRejected as exc:
            need(exc.code=='E_HIA_LIMIT',key+' public code '+exc.code)
            row.update(public_code=exc.code)
        else:
            raise ValueError('public type limit '+key)
        for mode in (FIRST,SECOND):
            run_process(prior,mode+raw,2)
            run_process(current,mode+raw,2)
    return row


def run(build):
    for name,pin in IMAGES.items():
        need(digest((build/name).read_bytes())==pin,name+' image')
    need((MAX_INSTANTIATIONS,MAX_PARTIAL_DECLARATION_STEPS)==(128,32768),'public limits')
    rows = [observation(build,make,count,limit,failure)
            for make,limit,failure in ((types,128,35),(steps,32768,25))
            for count in (limit-1,limit,limit+1)]
    good = [row for row in rows if row['admitted']]
    need(len(good)==4 and len({row['product_sha256'] for row in good})==1,
         'unused declarations preserve the same object')
    return dict(schema='hepta.hia.nominal-declaration-limits.v1',images=IMAGES,rows=rows,
                driver_sha256=digest(Path(__file__).read_bytes()),default_changed=False)


if __name__=='__main__':
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        evidence = run(Path(sys.argv[1]).resolve(strict=True))
    print(json.dumps(evidence,indent=2,sort_keys=True))
