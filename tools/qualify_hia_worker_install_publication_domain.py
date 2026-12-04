"""Qualify current Worker publication domains through original native seed roots.

The complete original author is recovered and pinned before execution.  The
historical protocols remain byte-identical.  Native controls compare all input,
output and four MiB workspace bytes, including same-directory duplicates and
the actual Store/Worker hia-mcp-service collision.  A component pass does not
claim an installed Worker or a complete source-qualified release.
"""
from pathlib import Path
import argparse,ast,ctypes,hashlib,json,os,struct,sys,time,types
sys.dont_write_bytecode=True
ORIGINAL_AUTHOR_SHA256="6d9105bfc9b697078ddb2841a163b27ad6a9cb2e27c5ce4520c43bcc894141eb"
SOURCE="tools/generate_hia_worker_install_owner.py"
ANCHOR="    policy,dag=raw_policies();words,constants=constant_source(protocol);old=(base.POLICY,base.DAG_POLICY,base.MAGICS['OWNER'])"
SUCCESSOR="    policy,dag=raw_policies()\n    if protocol == \"03\":\n        policy,dag=worker_publication_domain(policy,dag)\n    words,constants=constant_source(protocol);old=(base.POLICY,base.DAG_POLICY,base.MAGICS['OWNER'])"
def preceding_author(raw):
    """Recover the complete publication-domain author before CFG sharing."""
    expected="2f581d02a0e58fcc9f487b6fae9dc981e8abdb320299360c16375e072768b907"
    if hashlib.sha256(raw).hexdigest()==expected:
        return raw
    text=raw.decode();tree=ast.parse(text)
    matches=[node for node in tree.body if isinstance(node,ast.FunctionDef)
             and node.name=="compact_worker_publication_lookups"]
    call='    if stage and protocol == "03":\n        source=compact_worker_publication_lookups(source)\n'
    if len(matches)!=1 or text.count(call)!=1:
        raise ValueError("Worker CFG successor anchors differ")
    segment=ast.get_source_segment(text,matches[0])+"\n\n\n"
    if text.count(segment)!=1:
        raise ValueError("Worker CFG sharing author is not unique")
    restored=text.replace(segment,"").replace(call,"").encode()
    if hashlib.sha256(restored).hexdigest()!=expected:
        raise ValueError("complete publication-domain Worker predecessor differs")
    return restored


def original_author(raw):
    raw=preceding_author(raw)
    text=raw.decode();tree=ast.parse(text)
    helper=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=="worker_publication_domain")
    segment=ast.get_source_segment(text,helper)+"\n\n"
    if text.count(segment)!=1 or text.count(SUCCESSOR)!=1:
        raise ValueError("Worker publication successor anchors differ")
    restored=text.replace(segment,"").replace(SUCCESSOR,ANCHOR).encode()
    if hashlib.sha256(restored).hexdigest()!=ORIGINAL_AUTHOR_SHA256:
        raise ValueError("complete original Worker author differs")
    return restored
def wrapper(program):
    nodes=ast.parse(program).body;functions={n.name:n for n in nodes}
    required={"worker_path","worker_register","worker_product","uint"};pending=list(required)
    while pending:
        for n in ast.walk(functions[pending.pop()]):
            if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id in functions and n.func.id not in required:
                required.add(n.func.id);pending.append(n.func.id)
    entry="""def worker_domain_control(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 24 or length(o) < 32 or length(w) != 4194304:
        return 4294967293
    operation = uint(s, 0)
    if operation == 1:
        return worker_path(w)
    if operation == 2:
        return worker_register(w, uint(s, 8), uint(s, 16))
    if operation == 3:
        return worker_product(w, uint(s, 8), uint(s, 16))
    return 4294967295
"""
    return entry+"\n"+"\n\n".join(ast.get_source_segment(program,n)for n in nodes if n.name in required)+"\n"
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    root=Path(__file__).resolve().parents[1];out=args.output.resolve()
    if out.is_relative_to(root):raise ValueError("evidence must be outside source")
    out.mkdir(mode=0o700);sys.path.insert(0,str(root))
    from tools import generate_hia_worker_install_owner as owner
    from tools.generate_hia_artifact_publication import document
    from tools.qualify_hia_mcp_request_history_seed import HistorySeeds
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    raw=(root/SOURCE).read_bytes();old_raw=original_author(raw)
    old=types.ModuleType("_complete_original_worker_install_author");old.__file__=str(root/SOURCE);exec(compile(old_raw,old.__file__,"exec"),old.__dict__)
    digest=lambda b:hashlib.sha256(b).hexdigest();pin=lambda b:{"bytes":len(b),"sha256":digest(b)}
    seeds=HistorySeeds(root,args.bootstrap.resolve(),out/"construction")
    programs={"original":old.policy_source(stage=True),"current":owner.policy_source(stage=True)}
    codes={};sources={};rows=[]
    for name,program in programs.items():
        text=wrapper(program);assembly=render_assembly(document(text,"worker_domain_control")).encode()
        flat=seeds.compile(assembly,"div-word");(out/(name+".hepta")).write_bytes(assembly);(out/(name+".flat")).write_bytes(flat)
        codes[name]=NativeHiaJsonImage(flat,digest(flat));sources[name]={"source":pin(assembly),"flat":pin(flat)}
    for name in("worker_install_owner","worker_install_dag"):
        path=root/"examples/hia_bootstrap"/(name+".hepta");before=path.read_bytes();flat=seeds.compile(before,"div-word")
        (out/(name+".flat")).write_bytes(flat);assert path.read_bytes()==before;sources[name]={"source":pin(before),"flat":pin(flat)}
    guard=bytes(range(16));COUNT=1599904;BASE=1800816;TARGET=2100000;TABLE=1600000
    def put(b,at,n):struct.pack_into("<Q",b,at,n)
    def state(store,own,target,boundary=None):
        b=bytearray(4194304);put(b,COUNT,len(store)+len(own));put(b,BASE,len(store)if boundary is None else boundary)
        for i,(name,fd,size)in enumerate(store+own):
            at=TABLE+i*160;n=name.encode();put(b,at,fd);put(b,at+8,size);put(b,at+16,len(n));b[at+32:at+32+len(n)]=n
        n=target.encode();b[TARGET:TARGET+len(n)]=n;put(b,1500072,TARGET);put(b,1500080,len(n));put(b,144,555);put(b,152,4096)
        return b
    def invoke(name,label,op,b,expected_code,expected):
        frame=struct.pack("<3Q",op,TARGET,struct.unpack_from("<Q",b,1500080)[0])
        ib=ctypes.create_string_buffer(guard+frame+guard,len(frame)+32)
        ob=ctypes.create_string_buffer(guard+b"\xa5"*32+guard,64)
        wb=ctypes.create_string_buffer(guard+bytes(b)+guard,len(b)+32);begin=time.monotonic()
        code=int(codes[name]._entry(ctypes.byref(ib,16),len(frame),ctypes.byref(ob,16),32,ctypes.byref(wb,16),len(b)))
        actual=wb.raw
        assert code==expected_code,(label,name,code,expected_code)
        assert ib.raw==guard+frame+guard and ob.raw==guard+b"\xa5"*32+guard,(label,"input or output changed")
        assert actual==guard+bytes(expected)+guard,(label,name,"complete workspace differs",next((i for i,(x,y)in enumerate(zip(actual,guard+bytes(expected)+guard))if x!=y),None))
        rows.append({"case":label,"image":name,"operation":op,"code":code,"input":pin(frame),"initial_workspace":pin(bytes(b)),"final_workspace":pin(actual[16:-16]),"guards_equal":True,"all_input_and_output_bytes_unchanged":True,"all_workspace_bytes_equal":True,"seconds":time.monotonic()-begin})
    def path_success(b):
        e=bytearray(b);n=struct.unpack_from("<Q",b,1500080)[0];e[1820400:1820400+n]=b[TARGET:TARGET+n];e[1820400+n]=0;put(e,1820032,0);put(e,1820040,n);return e
    def product_success(b,fd,size):
        e=bytearray(b);put(e,1800400,fd);put(e,1800408,size);return e
    def register_success(b):
        e=bytearray(b);count=struct.unpack_from("<Q",b,COUNT)[0];n=struct.unpack_from("<Q",b,1500080)[0];at=TABLE+count*160
        put(e,at,555);put(e,at+8,4096);put(e,at+16,n);e[at+32:at+32+n]=b[TARGET:TARGET+n];put(e,COUNT,count+1);return e
    valid=("hia-mcp-service","worker.json","hia-agent-worker","controller/hia-mcp-job-bridge","a","A0_-x.y","helpers/schema.bin")
    for name in valid:
        store=[(name,41,100)];own=[]
        b=state(store,own,name)
        invoke("original","cross-directory-path/"+name,1,b,0,b)
        invoke("current","cross-directory-path/"+name,1,b,1,path_success(b))
        invoke("original","cross-directory-register/"+name,2,b,0,b)
        invoke("current","cross-directory-register/"+name,2,b,1,register_success(b))
        b=state(store,[(name,77,999)],name)
        for image in codes:
            invoke(image,"same-worker-duplicate-path/"+name,1,b,0,b)
            invoke(image,"same-worker-duplicate-register/"+name,2,b,0,b)
        invoke("original","worker-product-priority/"+name,3,b,1,product_success(b,41,100))
        invoke("current","worker-product-priority/"+name,3,b,1,product_success(b,77,999))
        b=state(store,[],name)
        for image in codes:invoke(image,"store-fallback/"+name,3,b,1,product_success(b,41,100))
    invalid=("", "/bad","bad/","a//b",".","..","a/../b","a/./b","store/x","x"*128,"a b","a\nb","a\\b","bad\0name")
    for name in invalid:
        b=state([],[],name)
        for image in codes:invoke(image,"original-path-refusal/"+repr(name),1,b,0,b)
    for count in(0,1,7,368,369,767,768):
        entries=[("entry-"+str(i),100+i,i+1)for i in range(count)]
        b=state([],entries,"new-path",boundary=0)
        for image in codes:
            invoke(image,"original-capacity-path/"+str(count),1,b,0 if count>=768 else 1,b if count>=768 else path_success(b))
            invoke(image,"original-capacity-register/"+str(count),2,b,0 if count>=768 else 1,b if count>=768 else register_success(b))
            invoke(image,"original-missing-product/"+str(count),3,b,0,b)
    for fd in(0,1,2,3,2147483647):
        for size in(0,67108864,67108865):
            b=state([],[],"new");put(b,144,fd);put(b,152,size)
            accepted=fd>=3 and size<=67108864
            e=bytearray(b)
            if accepted:
                e=register_success(b);put(e,TABLE,fd);put(e,TABLE+8,size)
            for image in codes:invoke(image,"original-fd-size/"+str(fd)+"/"+str(size),2,b,int(accepted),e)
    for count in(0,1,369):
        b=state([("stored-"+str(i),100+i,1)for i in range(count)],[],"new",boundary=count+1)
        for op in(1,2,3):invoke("current","invalid-domain-boundary/"+str(count)+"/"+str(op),op,b,0,b)
    seeds.save();assert(root/SOURCE).read_bytes()==raw
    (out/"observations.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n"for r in rows))
    report={"schema":"hepta.hia.worker-install-publication-domain.v1","passed":True,"scope":"native component domains and full owner/DAG native compilation; not installed Worker qualification","original_author":pin(old_raw),"current_author":pin(raw),"images":sources,"native_observations":len(rows),"all_whole_buffers_and_guards_equal":True,"all_source_inputs_unchanged":True,"observations":pin((out/"observations.jsonl").read_bytes()),"installed_worker_qualified":False}
    (out/"qualification.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print("WORKER_DOMAIN_NATIVE_PASS",json.dumps(report),flush=True)
if __name__=="__main__":main()
