"""Regenerate tool sources with HIA. Check short tags and selective copy admission."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE)]
from canonical import ROOT,asm
from compare_views import fixed,need,pin,emit,COMPILER,PICK,DIRECT,X86,QEMU,STATUS,SELECTOR,views,REFERENCE
from compat_source import derive

NEW={'splice':('8aa5eb2ff48c4d758c7fd65395193794e64e6a423f765bf90c07ae170cc29115',
               '92e51b1aba02319f629705952e6f4e9e786aebe77b35fa259fe4655fb57bd505'),
     'bounded':('17648943c3add617236b58f32a4490fa54ef2cf1a50b6d09ffbac17e838543e9',COMPILER),
     'arm':('176b3630c9308fe4b35fa7127dae32062925f4312615eb8a3366bdc70c632c46',DIRECT),
     'selector':('7aa2bf76ef401cf0a32b89be56682e4cfa8bc03280bb14b6fe887010451bc216',PICK)}


def run(x,old_a,qemu,old_s,borrowed,pairs,out):
    for path,sig in ((x,X86),(old_a,STATUS),(qemu,QEMU),(old_s,SELECTOR)):
        fixed(path,sig)
    orig={'bounded':fixed(borrowed,'1a00c47abc4b952c9eaae959ef9e5b9833458d30db26f1ea82a34ec54df24715'),
          'arm':fixed(HERE.parent/'hia_a64_status/status.hepta','9643db0fcc43864e05828031958a70c715c9be46dfa344e377b97e17db4344c6'),
          'selector':fixed(HERE.parent/'hia_wide_direct/selector.hepta','31c073f9dbf2cfeca72b3468debeb08fceedfc7a5851e5184e305255675929b8')}
    author=fixed(ROOT/'examples/hia_selfhost_capacity/borrowed/author.hepta',
                 '6e222bbc5be6219fe5e278f03cf37a594a0fa0a4a192a77ebbf7140bb2190b13')
    reports={}
    calls=[]
    out.mkdir(mode=0o700)
    with TemporaryDirectory() as tmp:
        def command(cmd,data):
            rc,body=emit(cmd,data,tmp)
            need(not rc and body,'expected successful tool')
            return body
        def stage(key,source):
            expected,binary=NEW[key]
            need(pin(source)==expected,key)
            core=asm.assemble_program(source)
            (out/(key+'.hepta')).write_bytes(source)
            p=out/(key+'.bin')
            cmd=[qemu,old_a] if key=='arm' else [x]
            stages=[]
            for i in range(4 if key=='arm' else 1):
                image=command(cmd,source)
                need(pin(image)==binary,key+' image')
                stages.append(pin(image))
                if not i:
                    p.write_bytes(image)
                    p.chmod(0o500)
                    cmd=cmd[:-1]+[p]
            reports[key]=dict(stages=stages,core=core.sha256,source=expected)
            return cmd
        splice=stage('splice',(HERE/'header.inc').read_bytes()+author.split(b'\n',9)[9])
        cmds={}
        src={}
        for key,raw in orig.items():
            data=raw+(HERE/(key+'.inc')).read_bytes()
            src[key]=command(splice,data)
            cmds[key]=stage(key,src[key])
            need(emit(splice,data[:-1],tmp)==(2,b''),'short edit')
        need(derive()==src['arm'],'independent ARM derivation')
        for key in ('bounded','selector','splice'):
            body=(out/(key+'.hepta')).read_bytes()
            for _ in range(3):
                need(pin(command(cmds['bounded'],body))==NEW[key][1],'second x86 compilation')
        def test(tag,cmd,data,status,expect=None):
            rc,result=emit(cmd,data,tmp)
            need(rc==status and (expect is None or result==expect),tag+' '+str(rc))
            calls.append(dict(label=tag,request=pin(data),status=rc,output=pin(result)))
            return result
        docs=json.loads(fixed(HERE/'source.json',REFERENCE))
        for r in docs['rows']:
            if not r['path'].endswith(('mcp_input_diagnostic.hepta','mcp_sdk_request.hepta','mcp_service_setup.hepta')):
                continue
            plain,short=views(pairs,r)
            for mode in (b'F',b'O'):
                ref=command([old_s],mode+plain)
                need(ref.startswith(b'HBR1hia-asm.v1 '),'original frame')
                test('preserve HBR1',cmds['selector'],mode+plain,0,ref)
                tag=test('explicit HBR2',cmds['selector'],mode+short,0)
                need(tag.startswith(b'HBR2hia-asm.v2 '),'compact frame')
                product=command([x],ref)
                test('v2 product',cmds['bounded'],tag,0,product)
                test('old program',cmds['bounded'],ref,0,product)
                test('old tag on v2',cmds['bounded'],b'HBR1'+tag[4:],2)
                test('new tag on v1',cmds['bounded'],b'HBR2'+ref[4:],2)
                test('unsupported tag',cmds['bounded'],b'HBR3'+tag[4:],2)
                test('ordinary recursion',cmds['bounded'],tag[4:],2)
                test('old reader', [x],tag,2)
        toggle=(HERE.parent/'hia_a64_assembler/toggle.hepta').read_bytes()
        for k in (b'HBR2',b'HBR2hia-',b'HBR2'+toggle):
            test('short or tagged executable',cmds['bounded'],k,2)
        plain=(ROOT/'examples/hia_selfhost_capacity/continuation/share.hepta').read_bytes()
        source=b'buffer.copy(out,data,count)'
        for bad in (b'buffer.copy(data,out,count)',b'buffer.copy(out,data,known)',b'buffer.copy(out,data)',
                    b'buffer.copy(out,data,count,count)'):
            test('copy signature',cmds['arm'],plain.replace(source,bad),2)
        signed=(ROOT/'benchmarks/hia_upstream_factorial/floor_reference.hepta').read_bytes()
        normal=command([qemu,old_a],signed)
        row=next(r for r in docs['rows'] if r['path'].endswith('/floor_reference.hepta'))
        short=views(pairs,row)[1]
        test('signed v6',cmds['arm'],short,0,normal)
        for v in (b'0',b'5',b'7',b'60',b'6x'):
            test('unsupported signed version',cmds['arm'],short.replace(b'program.v6 ',b'program.v'+v+b' '),2)
        need(len(calls)==67,'checked boundary count')
    return dict(schema='hia.experimental.compact-readers.v1',checker=pin(Path(__file__).read_bytes()),
                status='PASS',sources=reports,edits={p.name:pin(p.read_bytes()) for p in sorted(HERE.glob('*.inc'))},
                derivation=pin((HERE/'compat_source.py').read_bytes()),calls=calls,rejections=sum(c['status']==2 for c in calls),
                tested_outputs_executed=False,product_default_changed=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),indent=2,sort_keys=True))
