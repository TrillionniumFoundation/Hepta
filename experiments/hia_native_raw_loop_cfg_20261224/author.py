"""Author finite variable-name canonical loop DFA and exact HCFG6401 projection."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import argparse,ast,json,sys
from pathlib import Path
from hashlib import sha256
H=Path(__file__).resolve().parent
PRIOR="f11af98afc5b7e49773c5e24e51c828ace2285305965da40d36cc733bd56a7a4"
BUILDER="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
EXPORTS=["lex_start","lex_step","lex_finish","pair_start","pair_step","pair_finish","lookup_start","lookup_request","lookup_step","lookup_finish","raw_start","raw_step","raw_event","raw_finish","block_desc","header_word","packet_word"]
SOURCE=r'''
def raw_start(tag:u64) -> u64:
    if tag == 40:
        return 1
    return 0

def advance(pos:u64,length:u64,count:u64) -> u64:
    return pos | (length * 65536) | (count * 16777216)

def raw_step(tag:u64,state:u64,byte:u64) -> u64:
    if tag != 40 or state == 0 or state >= 274877906944 or byte > 127:
        return 0
    pos=state&65535
    length=(state>>16)&255
    offset=(state>>24)&16383
    if offset>=8192 or length>128:
        return 0
    rule=raw_lookup(pos,byte)
    nxt=rule&65535
    expected=(rule>>16)&255
    mode=(rule>>24)&255
    if mode==2:
        if ascii_name(byte,length==0):
            if length==128:
                return 0
            return advance(pos,length+1,offset+1)
        if length==0 or byte!=expected:
            return 0
        return advance(nxt,0,offset+1)
    if length!=0:
        return 0
    if mode==3:
        if byte==49 or byte==50:
            return advance(nxt,0,offset+1)
        return 0
    if mode==1 or mode==5 or mode==6:
        if byte==expected:
            return advance(nxt,0,offset+1)
    return 0

def raw_event(tag:u64,state:u64,byte:u64) -> u64:
    if tag!=41 or raw_step(40,state,byte)==0:
        return 18446744073709551615
    pos=state&65535
    length=(state>>16)&255
    offset=(state>>24)&16383
    rule=raw_lookup(pos,byte)
    mode=(rule>>24)&255
    role=(rule>>32)&255
    opcode=(rule>>40)&255
    if mode==2 and ascii_name(byte,length==0)==False:
        return role | 256 | ((offset-length)*65536) | (offset*4294967296)
    if mode==6:
        oplen=(rule>>48)&255
        return role | 512 | ((offset-oplen)*65536) | (offset*4294967296) | (opcode*281474976710656)
    return 0

def raw_finish(tag:u64,state:u64) -> u64:
    if tag!=40 or state>=274877906944:
        return 0
    if (state&65535)==61000 and ((state>>16)&255)==0 and ((state>>24)&16383)<=8192:
        return 1
    return 0

def block_desc(tag:u64,block:u64,a:u64,b:u64,c:u64,d:u64,e:u64,f:u64,g:u64,h:u64,i:u64,j:u64,k:u64,l:u64) -> u64:
    if tag!=42:
        return 18446744073709551615
    if block==0 and a==2 and b==1 and c==2 and d==3 and e==0 and f==0 and g==0 and h==0 and i==0 and j==0 and k==0 and l==0:
        return 17
    if block==1 and a==3 and b==4 and c==5 and d==3 and e==1 and f==2 and g==3 and h==4 and i==1 and j==2 and k==0 and l==0:
        return 18
    if block==2 and a==3 and b==4 and c==2 and d==2 and e==1 and f==5 and g==0 and h==0 and i==0 and j==0 and k==0 and l==0:
        return 19
    if block==3 and a==1 and b==3 and c>=1 and c<=4 and d>=1 and d<=4 and e>=1 and e<=5 and f>=2 and f<=4 and g==0 and h==0 and i==0 and j==0 and k==0 and l==0:
        return 20 | ((c-1)*256) | ((d-1)*1024) | ((e-1)*4096) | (f*65536)
    return 18446744073709551615

def header_word(tag:u64,index:u64) -> u64:
    if tag!=42:
        return 18446744073709551615
    if index==0:
        return 3544390314469245768
    if index==1:
        return 4
    if index==2:
        return 3
    if index==3:
        return 0
    return 18446744073709551615

def packet_word(tag:u64,block:u64,desc:u64,index:u64) -> u64:
    if tag!=42 or index>31:
        return 18446744073709551615
    if block==0 and desc==17:
        if index==0 or index==5:
            return 3
        if index==2 or index==10:
            return 2
        if index==4 or index==9:
            return 1
        return 0
    if block==1 and desc==18:
        if index==0 or index==2 or index==5 or index==6 or index==22:
            return 3
        if index==1 or index==4 or index==7 or index==10 or index==21:
            return 2
        if index==3:
            return 4
        if index==9 or index==13 or index==16:
            return 1
        if index==20:
            return 6
        return 0
    if block==2 and desc==19:
        if index==0 or index==5 or index==20:
            return 3
        if index==1 or index==2 or index==21:
            return 2
        if index==4 or index==8 or index==16 or index==19:
            return 1
        if index==10:
            return 4
        if index==22:
            return 3
        return 0
    if block==3 and (desc&255)==20 and desc<327680 and ((desc>>12)&15)<=4 and ((desc>>16)&7)>=2 and ((desc>>16)&7)<=4:
        if index==0:
            return 2
        if index==1:
            return 3
        if index==2 or index==16:
            return 1
        if index==3:
            return (desc>>12)&15
        if index==19:
            return 1000
        if index==20:
            return 4
        if index==22:
            return 2
        if index==24:
            return (desc>>16)&7
        if index==25:
            return (desc>>8)&3
        if index==26:
            return (desc>>10)&3
        return 0
    return 18446744073709551615
'''
def generate(root,prior):
    from hashlib import sha256
    def sha(b):return sha256(b).hexdigest()
    if sha(prior.read_bytes())!=PRIOR or sha((root/"tools/generate_hia_selfhost.py").read_bytes())!=BUILDER:raise ValueError("exact prior source")
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools.generate_hia_selfhost import Builder,total_scalar_functions,compact_authoring_cfg
    # Reuse exact original lexical/pair/lookup Core function bodies.
    p=assemble_program(prior.read_bytes()).as_dict()
    keep={"ascii_name","lex_start","lex_step","lex_finish","pair_start","pair_step","pair_finish","lookup_count","lookup_progress","lookup_match","lookup_ok","lookup_start","lookup_request","lookup_step","lookup_finish"}
    allfn={x["name"]:x for x in p["functions"]}
    while True:
        found={o["attrs"]["function"] for name in keep for b in allfn[name]["blocks"] for o in b["ops"] if o["op"]=="call"}
        if found<=keep:break
        keep|=found
    inherited=[x for x in p["functions"] if x["name"] in keep]
    assert {x["name"] for x in inherited}==keep
    rows=[];roles={};pos=1;auto=2
    def new():
        nonlocal auto
        v=auto;auto+=1;return v
    def edge(start,next,mode,byte,role=0,op=0,length=0):
        rows.append(dict(pos=start,nxt=next,mode=mode,byte=byte,role=role,op=op,length=length))
    def fixed(text):
        nonlocal pos
        for b in text.encode("ascii"):
            nxt=new();edge(pos,nxt,1,b);pos=nxt
    def version():
        nonlocal pos
        nxt=new();edge(pos,nxt,3,0);pos=nxt
    def name(label,delim,path=None):
        nonlocal pos
        role=len(roles)+1;roles[label]={"role":role,"path":path};nxt=new();edge(pos,nxt,2,ord(delim),role);pos=nxt
    def opcode(block,codes):
        nonlocal pos
        prefixes={b"":pos};end=new();seen=set()
        for code,text in codes:
            raw=text.encode()
            for i,b in enumerate(raw):
                a=raw[:i];c=raw[:i+1]
                if c not in prefixes:prefixes[c]=new()
                key=(prefixes[a],b)
                if key not in seen:edge(prefixes[a],prefixes[c],5,b);seen.add(key)
            edge(prefixes[raw],end,6,40,block+1,code,len(raw))
        pos=end
    fixed("hia-asm.v");version();fixed(" hepta.hia.program.v8 ");name("module","\n","/module");fixed("exports(");name("export",")");fixed("\nfn ");name("function","(")
    for j in range(3):name(f"formal{j}",":",f"/functions/0/params/{j}");fixed("u64," if j<2 else "u64) -> (u64) effects() entry(")
    name("entry",")");fixed("\n")
    def params(i,n):
        bp=f"/functions/0/blocks/{i}"
        fixed("block ");name(f"b{i}_label","(")
        for j in range(n):name(f"b{i}_p{j}",":",bp+f"/params/{j}");fixed("u64," if j<n-1 else "u64)\n  ")
    def const(i,j,v):
        bp=f"/functions/0/blocks/{i}/ops/{j}"
        name(f"b{i}_o{j}",":",bp+"/out/0");fixed('u64 = const() {"value":'+str(v)+'}\n  ')
    def binary(i,j,op,typ):
        bp=f"/functions/0/blocks/{i}/ops/{j}"
        name(f"b{i}_o{j}",":",bp+"/out/0");fixed(typ+" = ")
        if op is None:opcode(0,[(2,"int.add.wrap"),(3,"int.sub.wrap"),(4,"int.mul.wrap")])
        else:fixed(op+"(")
        name(f"b{i}_o{j}a",",",bp+"/args/0");name(f"b{i}_o{j}b",")",bp+"/args/1");fixed("\n  ")
    def edge_args(label,bp,n):
        name(label+"_target","(",bp+"/target")
        for k in range(n):name(label+f"_a{k}","," if k<n-1 else ")",bp+f"/args/{k}")
    params(0,3);fixed("jump ");edge_args("jump0","/functions/0/blocks/0/term",3);fixed("\n")
    params(1,3);const(1,0,0);binary(1,1,"compare.ne","bool")
    fixed("branch ");name("cond"," ","/functions/0/blocks/1/term/cond")
    edge_args("then","/functions/0/blocks/1/term/then",3);fixed(" ");edge_args("else","/functions/0/blocks/1/term/else",2);fixed("\n")
    params(2,3);const(2,0,1);binary(2,1,"int.sub.wrap","u64")
    fixed("jump ");edge_args("jump2","/functions/0/blocks/2/term",3);fixed("\n")
    params(3,2);const(3,0,1000);binary(3,1,"int.mul.wrap","u64");binary(3,2,None,"u64")
    fixed("ret(");name("ret",")","/functions/0/blocks/3/term/values/0");fixed("\nend\n")
    assert max(r["nxt"] for r in rows)==pos
    rows[-1]["nxt"]=61000
    # One flat pure lookup based on each fixed-position rule/trie edge.
    text='hia-asm.v1 hepta.hia.program.v8 lookup_only\nexports(raw_lookup)\nfn raw_lookup(pos:u64,byte:u64) -> (u64) effects() entry(entry)\nblock entry(pos:u64,byte:u64)\n  z:u64 = const() {"value":0}\n'
    prev="z"
    for i,r in enumerate(rows):
        val=r["nxt"]+(r["byte"]<<16)+(r["mode"]<<24)+(r["role"]<<32)+(r["op"]<<40)+(r["length"]<<48)
        text+=f'  p{i}:u64 = const() {{"value":{r["pos"]}}}\n  v{i}:u64 = const() {{"value":{val}}}\n  hitp{i}:bool = compare.eq(pos,p{i})\n'
        h=f"hitp{i}"
        if r["mode"] in (5,6):
            text+=f'  b{i}:u64 = const() {{"value":{r["byte"]}}}\n  hb{i}:bool = compare.eq(byte,b{i})\n  hit{i}:bool = bool.and(hitp{i},hb{i})\n';h=f"hit{i}"
        text+=f'  out{i}:u64 = select({h},v{i},{prev})\n';prev=f"out{i}"
    text+=f"  ret({prev})\nend\n"
    lookup=assemble_program(text).as_dict()["functions"][0]
    nodes=ast.parse(SOURCE).body;signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    signatures.update({"raw_lookup":(["u64","u64"],"u64"),"ascii_name":(["u64","bool"],"bool")})
    names={n:n for n in signatures};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body)
        fs.append({"name":n.name,"params":[b.param(x) for x in b.params],"returns":[b.returns],"effects":["trap"] if n.name not in ("advance","raw_start","header_word") else [],"entry":"b0","blocks":b.blocks})
    doc=compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"canonical_raw_loop_cfg","exports":EXPORTS,"functions":inherited+[lookup]+fs})
    grammar=json.dumps({"schema":"hepta.experimental.canonical-raw-loop.v1","raw_cap":8192,"name_cap":128,"roles":roles,"rows":rows},sort_keys=True,indent=2)+"\n"
    return render_assembly(doc),grammar
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-root",type=Path,required=True);p.add_argument("--prior",type=Path,required=True);p.add_argument("--check",action="store_true");a=p.parse_args()
    data,grammar=generate(a.source_root.resolve(),a.prior.resolve())
    for n,s in (("front.hepta",data),("grammar.json",grammar)):
        f=H/n
        if a.check:
            if f.read_text()!=s:raise ValueError("source differs "+n)
        else:f.write_text(s)
    print(json.dumps({"source_sha256":sha256(data.encode()).hexdigest(),"bytes":len(data.encode())}))
if __name__=="__main__":main()
