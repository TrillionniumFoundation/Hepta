"""Compare typed link inputs, exact component bodies and all registration exchanges."""
from pathlib import Path
import json
import os
import struct
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0,str(BASE))
from functions import audit_packets as packets
from composite.audit import call,digest,need,HEAD,ROOT,asm,refusal,verify_program

LINK = '4fe07985260f81a4cca59936aac87a311d41d9aca1a4892a1883bbb7265fa4c0'
IMAGE = '66cfe55cae690c3b6bc59e7c065b74c834d443ab2995611d0c5d4ee387a493e5'


def inputs(cold,pin,owners,direct,first,session,previous,build):
    roles,custody = packets.inputs(cold,pin,owners,direct,first,session,previous)
    pins = {
        HERE/'rebuild.sh':'f24387da9c1bb28f9f427127ad03fbbe1073a1fd15ce42913cee91e6822c28b7',
        HERE/'body.hepta':'c0cb4515b82eb56c86173a2435089a402c035b678c62afac70ecb1c4ae8bc947',
        HERE/'edits.hia.inc':'92bddf69616bec6f64d9cd6294a288be32f9a6bff8462004ad391311c8a21593',
        HERE/'join.hia.inc':'cc90396ec2c5f462bdb399b76474f526ec252494b74643c74d579c96746273ea',
        HERE/'modules.hia.inc':'3281d07d30cae0d30925db2322990e4b6d53fea1284fb2e1524d9f89714b8021',
        HERE/'resize.hepta':'fcbb894d8b9f341a541eb9d662096e8cdde5f165e1859509febe0907ad5375e6',
        BASE/'functions/audit_packets.py':'8936b38e01822d04869b1d7bf4664167479761bb82dc0956cde14120c527299a',
        BASE/'functions/evidence.json':'49be38023848996d9a97abbc0ff77304f93d1653cd478e3975c767f0d8dc7b16',
        build/'borrowed.hepta':'1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715',
        build/'borrowed':'a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb',
        build/'borrowed.link.hepta':LINK,
        build/'borrowed.link':'7e63ccece55436a1ae15fc25936998423fbdaad03cd55a1c7138ca543c189d49',
        build/'borrowed.body':'dbad5a29779cbdf7780172bd37f07c4f6ce6785905e86fc0e353a9047bebf361',
        build/'pipeline':IMAGE,
        build/'borrowed.admission':packets.IMAGES['admission'],
    }
    for path,expected in pins.items():
        need(digest(path.read_bytes())==expected,'changed '+path.name)
    for suffix in ('body','link.hepta','link','admission','pipeline'):
        need((build/('tuples.'+suffix)).read_bytes()==(build/('borrowed.'+suffix)).read_bytes(),suffix)
    need((build/'borrowed.pipeline').read_bytes()==(build/'pipeline').read_bytes(),'pipeline')
    return roles,custody


def delta(build):
    before = (build/'borrowed.hepta').read_bytes()
    source = (build/'borrowed.link.hepta').read_bytes()
    edits = (HERE/'edits.hia.inc').read_bytes()
    last,parts = 0,[]
    for _ in range(6):
        header,edits = edits.split(b'\n',1)
        left,right,n = map(int,header.split())
        need(last<=left<=right<=len(before) and 0<=n<=len(edits),'splice bounds')
        parts.extend([before[last:left],edits[:n]])
        last,edits = right,edits[n:]
    need(not edits and b''.join(parts)+before[last:]==source,'HIA author')
    initial,final = asm.assemble_program(before),asm.assemble_program(source)
    def functions(core):
        return {f['name']:f for f in core.as_dict()['functions']}
    old,new = functions(initial),functions(final)
    changed = {k for k in old.keys() & new.keys() if old[k]!=new[k]}
    need(changed=={'dispatch','f0','f1'} and old.keys()-new.keys()=={'frontend'} and
         new.keys()-old.keys()=={'signature','bind','member'},'unexpected function')
    return dict(source_sha256=LINK,core_sha256=final.sha256,functions=len(new),
                lines=len(source.splitlines()),changed=sorted(changed),source_bytes=len(source),
                body_core_sha256=asm.assemble_program((HERE/'body.hepta').read_bytes()).sha256)


def composition(direct,previous,build,cwd):
    small = (previous/'borrowed.admission.hepta').read_bytes().split(b'fn a0(',1)[0]
    control = small+(HERE/'modules.hia.inc').read_bytes()
    merged = (HERE/'join.hia.inc').read_bytes()
    need(control==(build/'admission.hia.inc').read_bytes(),'control source')
    records = []
    wrapper = (direct/'composite_function_admit.hepta.flat').read_bytes()[:78]
    for code,source,files,offsets,program in [
        ('a',control,[('a0','composite_function_admit'),('b0','composite_outer_owner')],
         [21640,22079],'borrowed.admission'),
        ('m',merged,[('m0','envelope'),('m1','admission')],[824,1996],'pipeline'),
    ]:
        prefix = call(build/'borrowed.link',source,cwd)
        call(build/'borrowed',source,cwd,2)
        image = (build/program).read_bytes()
        need(image.startswith(prefix) and prefix[:6]==b'\x7fELF\x02\x01' and
             struct.unpack_from('<QQ',prefix,96)==(len(image),len(image)),'ELF shape')
        cursor = len(prefix)
        declarations = []
        for (key,module),at in zip(files,offsets,strict=True):
            if code=='a':
                src = (direct/(module+'.hepta')).read_bytes()
                binary = (direct/(module+'.hepta.flat')).read_bytes()
                skip = 78
            else:
                src = (previous/('borrowed.'+module+'.hepta')).read_bytes()
                binary = (previous/module).read_bytes()
                skip = 620
            entry = asm.assemble_program(src).as_dict()['functions'][0]
            need([p['type'] for p in entry['params']]==['readbuf','mutbuf','mutbuf'] and
                 entry['returns']==['u32'],'calling convention')
            effects = ','.join(entry['effects'])
            body = call(build/'borrowed.body',binary,cwd)
            need(binary[skip-78:skip]==wrapper and binary[skip:]==body and
                 image[cursor:cursor+len(body)]==body,'module span')
            need(prefix[at]==232 and at+5+struct.unpack_from('<i',prefix,at+1)[0]==cursor,
                 'relative displacement')
            declarations.append(f'fn {key}(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects({effects}) {len(body)}\n')
            records.append(dict(program=program,alias=key,origin=module,source_sha256=digest(src),
                                original_sha256=digest(binary),body_sha256=digest(body),
                                bytes=len(body),skip=skip,call=at,target=cursor,prefix_sha256=digest(prefix)))
            cursor += len(body)
        need(cursor==len(image) and source.endswith(''.join(declarations).encode()),'ABI or extent')
    need((previous/'admission').read_bytes()==(build/'borrowed.admission').read_bytes(),'monolithic')
    return records


def controls(previous,build,cwd):
    data = (HERE/'join.hia.inc').read_bytes()
    body,first,second=data.rsplit(b'\n',3)[:3]
    prefix=body+b'\n'
    fn0,fn1=first+b'\n',second+b'\n'
    bad=dict(
        incomplete=prefix+fn0,
        absent=prefix,
        order=prefix+fn1+fn0,
        later=data+body[body.index(b'fn pipeline('):].replace(b'pipeline',b'unused')+b'\n',
        name=data.replace(b'm0',b'x0'),
        extent=data.replace(b'880007',b'880006'),
        foreign=data.replace(b'406576',b'218727'),
        effects=prefix+fn0.replace(b'alloc,',b'')+fn1,
        count=prefix+fn0.replace(b',v2:mutbuf',b'')+fn1,
        returns=prefix+fn0.replace(b'(u32)',b'(u64)')+fn1,
        param=prefix+fn0.replace(b'v1:mutbuf',b'v1:readbuf')+fn1,
        caller=data.replace(b'call(s,t,o)',b'call(s,t)'),
        version=data.replace(b'program.v9',b'program.v8'),
        format=data.replace(b'selfhost_exec',b'flat'),
    )
    for key,value in bad.items():
        need(value!=data,key)
        call(build/'borrowed.link',value,cwd,2)
    example = (previous/'admission').read_bytes()
    mismatched = dict(truncated=example[:-1],prefix=example[620:],
                      file_size=example[:96]+bytes(8)+example[104:],
                      mem_size=example[:104]+bytes(8)+example[112:],
                      wrapper=example[:542]+bytes(8)+example[550:])
    for value in mismatched.values():
        call(build/'borrowed.body',value,cwd,2)
    invalid = {}
    for name in ('generic_owned_enum','cooperative_task'):
        raw = (ROOT/('examples/hia_program/'+name+'.hepta')).read_bytes()
        for key,value in packets.audit_session.invalid_cases(raw):
            call(build/'pipeline',value,cwd,2)
            invalid[name+'.'+key] = digest(value)
    late = (ROOT/'examples/hia_program/generic_owned_enum.hepta').read_bytes().replace(
        b'"variant": "ok"',b'"variant": "xx"')
    need(refusal(verify_program,late)=='E_HIA_TYPE','full verifier')
    result = call(build/'pipeline',late,cwd)
    need(result==call(previous/'admission',call(previous/'envelope',late,cwd),cwd),'late control')
    return dict(declarations={k:digest(v) for k,v in bad.items()},inputs=invalid,
                shape={k:digest(v) for k,v in mismatched.items()},late_error_sha256=digest(late))


def run(cold,pin,owners,direct,first,session,previous,build):
    args = cold,pin,owners,direct,first,session,previous,build
    roles,custody = inputs(*args)
    compiler = delta(build)
    rows = []
    expected = json.loads((BASE/'functions/evidence.json').read_bytes())['rows']
    with tempfile.TemporaryDirectory() as cwd:
        records = composition(direct,previous,build,cwd)
        checks = controls(previous,build,cwd)
        for row in json.loads((BASE/'parameters/evidence.json').read_bytes())['rows']:
            observation = packets.compare(owners,roles,direct,session,previous,cwd,row)
            raw = (ROOT/row['name']).read_bytes()
            if row['variant']=='sorted':
                raw = json.dumps(json.loads(raw),sort_keys=True).encode()
            product = call(build/'pipeline',raw,cwd)
            need(product==call(previous/'admission',call(previous/'envelope',raw,cwd),cwd) and
                 digest(product)==observation['product_sha256'],'linked product')
            rows.append(observation)
    need(rows==expected and len(rows)==10 and inputs(*args)==(roles,custody),'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.bound-links.v1',head=HEAD,cold_sha256=pin,
                driver_sha256=digest(Path(__file__).read_bytes()),compiler=compiler,components=records,
                controls=checks,rows=rows,monolithic_match=True,image_sha256=IMAGE,
                image_bytes=(build/'pipeline').stat().st_size,initialization_only=True,default_changed=False)


if __name__=='__main__':
    cold,pin,*paths = sys.argv[1:]
    with patch.dict(os.environ,{'PATH':'/usr/bin:/bin'},clear=True):
        report = run(Path(cold).resolve(strict=True),pin,*(Path(p).resolve(strict=True) for p in paths))
    print(json.dumps(report,sort_keys=True,indent=2))
