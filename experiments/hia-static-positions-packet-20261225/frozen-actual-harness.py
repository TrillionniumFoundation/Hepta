"""Frozen prospective proof; do not execute during exclusive timing."""
import argparse, ctypes, hashlib, importlib.util, json, struct
from pathlib import Path
from hepta.hia_assembly_source_positions import decode_positions
H=lambda x:hashlib.sha256(x).hexdigest()
CAP=1<<20; BASE=65536; OLD_OUT=8<<20; RECORD=128; ROWCAP=(CAP-BASE)//RECORD
LIMIT=0xfffffffe; INVALID=0xffffffff
HEADER=struct.Struct('<8s8Q')
FIELDS=(0,48,112,136,144,208,240)
def req(v,m):
    if not v:raise AssertionError(m)
def module(path):
    spec=importlib.util.spec_from_file_location('prior_frozen_harness',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def call(img,raw,outcap,wcap,initial_positions):
    inp=ctypes.create_string_buffer(raw,max(1,len(raw)))
    out=ctypes.create_string_buffer(outcap);w=ctypes.create_string_buffer(wcap)
    if initial_positions:struct.pack_into('<Q',w,136,1)
    ctypes.memset(out,165,outcap)
    rc=img._entry(inp,len(raw),out,outcap,w,wcap)
    req(inp.raw[:len(raw)]==raw,'input bytes changed')
    values={str(i):struct.unpack_from('<Q',w,i)[0] for i in FIELDS if wcap>=i+8}
    success=0<rc<=outcap
    prefix=ctypes.string_at(out,rc) if success else b''
    count=values.get('144',0)
    if success and initial_positions:req(BASE+count*RECORD<=wcap,'original recorded extent within owned workspace')
    records=ctypes.string_at(ctypes.addressof(w)+BASE,count*RECORD) if success and initial_positions else b''
    meta={'return_u64':rc,'fields':values,'output_sha256':H(prefix),'record_sha256':H(records),
          'output_unchanged':ctypes.string_at(out,outcap)==b'\xa5'*outcap,
          'workspace_unchanged':ctypes.string_at(w,wcap)==bytes(wcap) if not initial_positions else None}
    return meta,prefix,records
def oracle(old,raw):
    # Original full positions contract, including exact record cap len(raw)+1.
    r,core,records=call(old,raw,OLD_OUT,BASE+(len(raw)+1)*RECORD,True)
    f=r['fields'];rc=r['return_u64'];count=f['144']
    req(f['208']==3 and f['136']==1 and count<=len(raw)+1,'exact original positions protocol')
    if rc in (INVALID,LIMIT):
        req(not core and not records,'original public failure emits neither payload')
        rows=0;size=0
    else:
        req(rc==f['0']==len(core)>0 and len(records)==count*RECORD,'exact original Core/record extents')
        rows=count;size=rc
    packet=HEADER.pack(b'HIAPOS03',rc,3,f['240'],f['48'],f['112'],len(raw),size,rows)+records
    return r,packet
def dense(n,extra):
    # Fixed sparse search, not assuming per-op record count; each individual
    # source explicit. v1 allows a syntax-only fixture with many const ops.
    s='hia-asm.v1 hepta.hia.program.v9 position_capacity\n'
    if extra in (1,2):s+='exports(f0)\n'
    s+='fn f0() -> (u64) effects() entry(b0)\nblock b0()\n'
    for i in range(n):s+=f'  v{i}:u64 = const() {{"value":{i}}}\n'
    if extra==2:s+='  _ = nop()\n'
    s+='  ret(v0)\nend\n'
    return s.encode()
def main():
    p=argparse.ArgumentParser()
    for n in ('compiler','cold','observer','old-parser','flat-source','exec-source','prior-proof','prior-harness','output'):
        p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
    a=p.parse_args();D=a.output;D.mkdir()
    prev=module(a.prior_harness)
    for f,pin in ((a.compiler,prev.B3),(a.cold,prev.COLD),(a.observer,prev.OBSERVER),(a.old_parser,prev.OLD_IMAGE)):
        req(H(f.read_bytes())==pin,'exact historical/source artifact pin')
    admission=prev.admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());req(len(admission)==5418,'original historical source admission')
    prev.build.NATIVE_OBSERVER=a.observer;arts={}
    for name,source,ext in [('flat',a.flat_source,'.image.bin'),('exec',a.exec_source,'.elf')]:
        first,_=prev.build.compile_stage(D,name+'-first',a.compiler,source.read_bytes(),output_extension=ext)
        second,_=prev.build.compile_stage(D,name+'-second',a.compiler,source.read_bytes(),workspace_fill=255,output_extension=ext)
        req(first.read_bytes()==second.read_bytes(),'two actual builds exact');arts[name]=first
    elf=arts['exec'];elf.chmod(0o700);elf_bytes=elf.read_bytes();inspection=prev.cli.inspect_executable(elf_bytes)
    old_bytes=a.old_parser.read_bytes();new_bytes=arts['flat'].read_bytes()
    old=prev.NativeHiaJsonImage(old_bytes,prev.OLD_IMAGE);new=prev.NativeHiaJsonImage(new_bytes,H(new_bytes))
    prev.rx(old,old_bytes);prev.rx(new,new_bytes)
    def static(name,raw,payload,status,args=()):
        req(H(elf.read_bytes())==inspection['sha256'],'exact purpose-built filter')
        receipt,out=prev.cli.execute(D,'exec-'+name,elf,raw,empty_path=True,arguments=args)
        req(receipt['returncode']==status and receipt['cleanup']['complete'] and receipt['stderr_hex']=='' and out==payload,('static packet',name,receipt['returncode'],status))
        return receipt
    rows=[];controls=[]
    def compare(name,raw,prior=None):
        r,pkt=oracle(old,raw) if prior is None else prior
        f=r['fields'];count=f['144'];success=r['return_u64'] not in (INVALID,LIMIT)
        scope=(f['0']<CAP and count<=ROWCAP and (success or count<min(ROWCAP,len(raw)+1)))
        got,out,_=call(new,raw,CAP,CAP,False)
        expected=pkt if scope else b''
        req(out==expected and got['return_u64']==(len(pkt) if scope else LIMIT),('flat exact shared/saturation domain',name,r,got))
        nodes=None
        if scope and success:
            ref_nodes=decode_positions(raw,pkt[HEADER.size:]);new_nodes=decode_positions(raw,out[HEADER.size:])
            req(ref_nodes==new_nodes and len(ref_nodes)==count,'ordinary exact normalized position rows')
            nodes=H(json.dumps(ref_nodes,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode())
        if scope:
            lex=prev.ordinary_lex(raw)
            if lex is not None:req((f['240'],f['112'])==lex,'ordinary lexical reason/line')
        observed=static(name,raw,expected,0 if scope else 3)
        row={'case':name,'raw_sha256':H(raw),'raw_bytes':len(raw),'original':r,'scope':scope,
             'flat':got,'static':observed,'expected_packet_sha256':H(expected),'ordinary_nodes_sha256':nodes}
        rows.append(row);return row
    # Every original actual report shared row, no regenerated raw fixture.
    report=json.loads((a.prior_proof/'REPORT.json').read_text())
    req(len(report['rows'])==253,'original actual #2111 shared rows')
    for row in report['rows']:
        name=row['case'];raw=(a.prior_proof/('exec-'+name)/'stdin.raw').read_bytes()
        req(H(raw)==row['input_sha256'] and len(raw)==row['input_bytes'],'exact prior raw input custody')
        compare('prior-'+name,raw)
    # Frozen dense search candidates; save all observed exact source hashes,
    # counts and statuses before asserting intended available boundaries.
    search=[];found={}
    for n in range(2555,2563):
        for extra in (0,1,2):
            raw=dense(n,extra);r,pkt=oracle(old,raw)
            c=r['fields']['144'];search.append({'n':n,'extra':extra,'raw_sha256':H(raw),'original':r})
            if r['return_u64'] not in (INVALID,LIMIT) and r['fields']['0']<CAP and c in (7679,7680,7681) and c not in found:
                found[c]=(raw,r,pkt)
    (D/'DENSE-SEARCH.json').write_text(json.dumps(search,indent=2,sort_keys=True)+'\n')
    for c,(raw,r,pkt) in sorted(found.items()):compare('exact-record-count-'+str(c),raw,(r,pkt))
    req(set(found)=={7679,7680,7681},('prospective exact dense capacity controls',sorted(found)))
    raw=found[7681][0];req(raw.endswith(b'  ret(v0)\nend\n'),'fixed late syntax control')
    late=raw[:-len(b'  ret(v0)\nend\n')]+b'  ret v0\nend\n'
    # Even if its malformed terminator reduces count, the separate dense
    # family larger than threshold must demonstrate actual prior late refusal.
    late=dense(2562,0)[:-len(b'  ret(v0)\nend\n')]+b'  ret v0\nend\n'
    r,pkt=oracle(old,late);req(r['return_u64']==INVALID and r['fields']['144']>=ROWCAP,'actual old late malformed after saturation')
    compare('dense-late-malformed',late,(r,pkt))
    large=prev.large_source_family(200);r,pkt=oracle(old,large)
    req(r['return_u64'] not in (INVALID,LIMIT) and r['fields']['0']>CAP,'actual original Core >1MiB')
    compare('large-private-core-and-records',large,(r,pkt))
    # Explicitly avoid claiming isolated private output saturation unless
    # actual full original record count is within static record capacity.
    valid=dense(1,0);r,pkt=oracle(old,valid)
    for n in (0,1,71):
        got,out,_=call(new,valid,n,CAP,False);req(got['return_u64']==LIMIT and not out and got['output_unchanged'] and got['workspace_unchanged'],'flat short output preflight')
        controls.append({'case':'flat-output-'+str(n),'actual':got})
    for n in (0,1,BASE-1):
        got,out,_=call(new,valid,CAP,n,False);req(got['return_u64']==LIMIT and not out and got['output_unchanged'] and got['workspace_unchanged'],'flat short workspace preflight')
        controls.append({'case':'flat-workspace-'+str(n),'actual':got})
    for n,expect in ((len(pkt)-1,b''),(len(pkt),pkt)):
        got,out,_=call(new,valid,n,CAP,False);req(out==expect and got['return_u64']==(len(pkt) if expect else LIMIT),'exact record packet output cap')
        controls.append({'case':'flat-record-packet-output-'+str(n),'actual':got})
    n=BASE+r['fields']['144']*RECORD
    got,out,_=call(new,valid,CAP,n,False);req(out==pkt,'exact workspace record extent')
    controls.append({'case':'flat-exact-workspace','actual':got})
    got,out,_=call(new,valid,CAP,n-1,False);req(got['return_u64']==LIMIT and not out,'one workspace byte short')
    controls.append({'case':'flat-one-short-workspace','actual':got})
    over=b'x'*(CAP+1);got,out,_=call(new,over,CAP,CAP,False);req(got['return_u64']==LIMIT and not out and got['output_unchanged'] and got['workspace_unchanged'],'raw overcap')
    controls.append({'case':'raw-overcap','flat':got,'static':static('raw-overcap',over,b'',3)})
    controls.append({'case':'unexpected-argument','static':static('argument',b'',b'',64,('unexpected',))})
    prev.rx(old,old_bytes);prev.rx(new,new_bytes);req(elf.read_bytes()==elf_bytes,'same static artifact readback')
    result={'status':'PASS_SHARED_POSITION_DOMAIN','historical_admitted_sources':len(admission),'old_parser_sha256':prev.OLD_IMAGE,
            'new_flat_sha256':H(new_bytes),'new_exec_sha256':H(elf_bytes),'static_inspection':inspection,
            'new_flat_source_sha256':H(a.flat_source.read_bytes()),'new_exec_source_sha256':H(a.exec_source.read_bytes()),
            'two_native_builds_each_identical':True,'rows':rows,'transport_controls':controls,'record_cap':ROWCAP,'raw_cap':CAP,
            'private_Core_cap':CAP,'output_cap':CAP,'workspace_cap':CAP,'output_Core_payload':False,
            'generated_Core_or_machine_program_executed':False,'default_or_admission_changed':False}
    (D/'REPORT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({**{k:v for k,v in result.items() if k not in ('rows','transport_controls')},'rows':len(rows),'transport_controls':len(controls)},sort_keys=True))
if __name__=='__main__':main()
