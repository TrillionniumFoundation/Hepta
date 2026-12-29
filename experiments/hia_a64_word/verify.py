"""Cross-assemble the A64 word reader and compare its new casts to checked Core."""
from pathlib import Path
import hashlib,json,subprocess,sys
from tempfile import TemporaryDirectory
from struct import pack

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT)]
from word_source import derive,BASE
from hepta import hia_agent_assembly as asm


def pin(raw):
    return hashlib.sha256(raw).hexdigest()


def need(test,label):
    if not test:
        raise ValueError(label)


def example(src,dst,mode='checked'):
    raw=f"""hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn convert(s:readbuf,o:mutbuf,t:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,t:mutbuf)
  at:usize = const() {{"value":0}}
  input:u64 = buffer.load.u64.le(s,at)
  first:{src} = int.cast(input) {{"mode":"wrap"}}
  next:{dst} = int.cast(first) {{"mode":"{mode}"}}
  output:u64 = int.cast(next) {{"mode":"wrap"}}
  _ = buffer.store.u64.le(o,at,output)
  n:u32 = const() {{"value":8}}
  ret(n)
end
""".encode()
    if src=='u64':
        raw=raw.replace(b'  first:u64 = int.cast(input) {"mode":"wrap"}\n',b'').replace(b'int.cast(first)',b'int.cast(input)')
    if dst=='u64':
        raw=raw.replace(b'  output:u64 = int.cast(next) {"mode":"wrap"}\n',b'').replace(b'(o,at,output)',b'(o,at,next)')
    return raw


def run(x,xa,a,q,direct):
    for p,expected in ((x,'f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a'),
                       (xa,'5c7424165247157bcd11dc71b14ee8abce90e9675042b875396aa74ea21b44af'),
                       (a,'29f8b4f5f01389a04e46b16574b7ea658f2dd979c30404571740a00b7bf41f27')):
        need(pin(p.read_bytes())==expected,'tool')
    src=derive()
    core=asm.assemble_program(src)
    print('source',len(src),pin(src),core.sha256,file=sys.stderr,flush=True)
    with TemporaryDirectory() as tmp:
        def call(cmd,packet):
            p=subprocess.run(cmd,input=packet,capture_output=True,cwd=tmp,env={'PATH':''},timeout=90)
            need(p.returncode>=0 and not p.stderr,'process')
            return p.returncode,p.stdout
        def emit(cmd,packet):
            rc,image=call(cmd,packet)
            need(rc==0 and image,'emit '+str(cmd[-1])+' '+str(rc))
            return image
        def stage(name,image):
            p=Path(tmp)/name
            p.write_bytes(image)
            p.chmod(0o500)
            return p
        native=emit([q,a],src)
        need(native==emit([xa],src),'cross')
        arm=stage('arm',native)
        cross=stage('cross',emit([x],src))
        for cmd in ([q,arm],[cross]):
            need(emit(cmd,src)==native,'fixed point')
        print('native',len(native),pin(native),pin(cross.read_bytes()),file=sys.stderr,flush=True)
        record=[]
        original=(ROOT/'examples/hia_selfhost_capacity/calls/body.hepta').read_bytes()
        need(pin(original)=='c0cb4515b82eb56c86173a2435089a402c035b678c62afac70ecb1c4ae8bc947','original')
        inputs=[('admit',original,original.replace(b'int.cast(length) {"mode":"checked"}',
                                                    b'int.cast(length) {"mode":"wrap"}'))]
        for left,right in [('usize','u64'),('u64','usize')]:
            inputs.append((left,example(left,right),example(left,right,'wrap')))
        samples=[0,1,255,1<<31,(1<<32)-1,1<<32,1<<63,(1<<64)-1]
        flats=[('composite_function_admit','d5fa65972687f59ca3f6f925f5c346c2d79621f246953b78baa115784cdf5ceb'),
               ('composite_outer_owner','11d0de46af73de6ed18b0a37a2039c8859f5052dd8833f138547f9227f0ab2e9')]
        for label,body,same in inputs:
            doc=asm.assemble_program(body)
            other=asm.assemble_program(same)
            need(doc.sha256!=other.sha256,'distinct Core')
            need(call([q,a],body)==(2,b''),'old refusal')
            want=emit([q,a],same)
            for v in (body,asm.render_assembly(doc).encode(),same):
                need(emit([q,arm],v)==emit([cross],v)==want,'same width')
            y=stage('trial-'+label,want)
            xbin=stage('xtrial-'+label,emit([x],body))
            if label=='admit':
                for name,h in flats:
                    data=(direct/(name+'.hepta.flat')).read_bytes()
                    need(pin(emit([q,y],data))==pin(emit([xbin],data))==h,'body')
            else:
                for v in samples:
                    b=pack('<Q',v)
                    need(emit([q,y],b)==emit([xbin],b)==b,'preservation')
            record.append(dict(label=label,core=doc.sha256,wrap_core=other.sha256,arm=pin(want),
                               x86=pin(xbin.read_bytes()),input=pin(body)))
        narrowed=example('usize','u32')
        asm.assemble_program(narrowed)
        base=emit([q,a],narrowed)
        need(base==emit([q,arm],narrowed)==emit([cross],narrowed),'narrowing unchanged')
        tr=stage('narrow',base)
        for v in samples:
            buf=pack('<Q',v)
            rc,data=call([q,tr],buf)
            need((rc==0 and data==buf) if v<1<<32 else (rc==86 and not data),'narrow range')
        return dict(schema='hia.experimental.equal-word.v1',source=pin(src),core=core.sha256,
                    seed_source=BASE,qemu=pin(q.read_bytes()),x86=pin(cross.read_bytes()),arm=pin(native),
                    cases=record,boundaries=samples,narrowing=pin(base),default_changed=False,
                    physical=False,translation_proved=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),indent=2,sort_keys=True))
