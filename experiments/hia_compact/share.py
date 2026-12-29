"""Replay two additions and check the actual copy loop in the AArch64 share ELF."""
import importlib.util
import json
from pathlib import Path
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory
import z3

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from compare_views import COMPILER,DIRECT,REF,emit,fixed,pin,need,QEMU,files_at
from canonical import ROOT
D=ROOT/'examples/hia_selfhost_capacity/continuation'
TOOLS={
    'author':['27421d03f71dd593e7a7b4fc66c4a12b59dde56bdab2cd9af0b99ce2902a2e32',
              '492be1e47f260ab4b18995ef96e8c907dbad1bf9820ecc591d052f397f836f6e'],
    'share':['fc343d8decb37f1f7cd599f25a0e0a1fa871ef55a0ae2ca2e06c2c16bc2609c7',
             'f7c90b8d3bb0214678f312187e3457a5a28eeb20a93ef8496e4ec8e579f45087']}
MERGED='40dcbdc6a970dbe0eb3e38e783096d6172939dffe2b2549cacf2dca6a90a6ad5'
FINAL='27f4abd62efb15e5eb402862f40635043d00e4fd7727adf53744723e1c5aa8cc'


def proof(data):
    path=HERE.parent/'hia_a64_owner_proof/prove.py'
    model='46918fc5f399d7c2e443d03364d5f4d2dc209a19ce2a8ba84a1d232506b4709b'
    fixed(path,model)
    spec=importlib.util.spec_from_file_location('copy_model',path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    offset=0x20d0
    words=unpack_from('<22I',data,offset)
    # Use the concrete source/destination of this ELF. Stack slot values
    # at the cut are preconditions. The earlier owner proof uses other slots.
    m.STAGE=0x500000
    m.DEST=0x710000
    m.COPYSLOTS=(1136,1120,1152,1144,1128)
    need(m.STAGE+m.CAP<m.DEST and pin(data)==TOOLS['share'][1],'image')
    queries=m.copy(words)
    need(words[6]==0x54000089 and len(queries)==10,'length guard')
    changed=words[:6]+(0x54000083,)+words[7:]
    witness=m.copy(changed,mutant=True)
    return dict(model=model,offset=offset,word_count=22,window=pin(data[offset:offset+88]),
                source=m.STAGE,destination=m.DEST,capacity=m.CAP,slots=m.COPYSLOTS,
                unsat=queries,control=witness,z3=z3.get_version_string(),
                assumes='The five slots at the cut hold these disjoint pointers, both lengths at most 1 MiB, '
                        'and the unsigned count. The loop has exclusive access. Trap syscalls terminate.')


def run(x,a,qemu,base):
    for tool,expected in ((x,COMPILER),(a,DIRECT),(qemu,QEMU)):
        fixed(tool,expected)
    files=files_at(REF)[1]
    logs=[]
    with TemporaryDirectory() as tmp:
        def build(name):
            raw=files[str((D/(name+'.hepta')).relative_to(ROOT))]
            programs=[]
            for i,command in enumerate(([x],[qemu,a])):
                rc,code=emit(command,raw,tmp)
                need(not rc and pin(code)==TOOLS[name][i],name)
                f=Path(tmp)/(name+str(i))
                f.write_bytes(code)
                f.chmod(0o500)
                programs.append([f] if i==0 else [qemu,f])
            def invoke(data,expected=0):
                left,right=[emit(program,data,tmp) for program in programs]
                need(left==right and left[0]==expected,name+' pair')
                logs.append(dict(name=name,source=pin(raw),input=pin(data),output=pin(left[1]),status=expected))
                return left[1]
            return invoke
        author=build('author')
        share=build('share')
        stream=b'hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n'
        stream+=b''.join((D/(k+'.hia.inc')).read_bytes() for k in ['entry','frames','serialize'])
        for key in ['borrowed.packet','composite_constructor_owner','composite_constructor_render','composite_types']:
            stream+=author((base/(key+'.hepta')).read_bytes())
        need(pin(stream)==MERGED,'constructed canonical source')
        short=share(stream)
        need(pin(short)==FINAL and len(short)==650816,'alias elimination')
        share(stream[:-1],2)
        share(stream[:-1]+bytes([stream[-1]^1]),2)
        image=fixed(Path(tmp)/'share1',TOOLS['share'][1])
    return dict(schema='hia.experimental.alias-sharing.v1',head=REF,checker=pin(Path(__file__).read_bytes()),
                tools=TOOLS,x86=COMPILER,arm=DIRECT,emulator=QEMU,status='PASS',logs=logs,proof=proof(image),
                merged=MERGED,final=FINAL,full_equivalence=False,physical_run=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
