"""Author finite variable-name canonical call DFA and exact HCFG6401 projection."""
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

def block_desc(tag:u64,block:u64,callee:u64,a:u64,b:u64,op:u64,c:u64,d:u64,ret:u64) -> u64:
    if tag!=42 or block>1 or op<2 or op>4:
        return 18446744073709551615
    if block==0 and callee==2 and a>=1 and a<=2 and b>=1 and b<=2 and c>=1 and c<=3 and d>=1 and d<=3 and ret>=1 and ret<=4:
        return 1 | ((a-1)*2) | ((b-1)*4) | (op*8) | ((c-1)*64) | ((d-1)*256) | ((ret-1)*1024)
    if block==1 and callee==0 and a==0 and b==0 and c>=1 and c<=2 and d>=1 and d<=2 and ret>=1 and ret<=3:
        return 1 | (op*8) | ((c-1)*64) | ((d-1)*256) | ((ret-1)*1024)
    return 18446744073709551615

def header_word(tag:u64,index:u64) -> u64:
    if tag!=42 or index>11:
        return 18446744073709551615
    if index==0:
        return 3616447908507173704
    if index==1 or index==2 or index==6 or index==10:
        return 2
    if index==5 or index==7 or index==8 or index==9:
        return 1
    return 0

def packet_word(tag:u64,block:u64,desc:u64,index:u64) -> u64:
    if tag!=42 or block>1 or index>47 or desc>=4096 or (desc&1)!=1 or ((desc>>3)&7)<2 or ((desc>>3)&7)>4:
        return 18446744073709551615
    a=(desc>>1)&1
    b=(desc>>2)&1
    op=(desc>>3)&7
    c=(desc>>6)&3
    d=(desc>>8)&3
    ret=(desc>>10)&3
    if block==0:
        if c>2 or d>2 or block_desc(42,0,2,a+1,b+1,op,c+1,d+1,ret+1)!=desc:
            return 18446744073709551615
        if index==0 or index==1 or index==21:
            return 2
        if index==2 or index==20:
            return 1
        if index==3:
            return ret
        if index==16:
            return 8
        if index==17:
            return a
        if index==18:
            return b
        if index==24:
            return op
        if index==25:
            return c
        if index==26:
            return d
        return 0
    if block_desc(42,1,0,0,0,op,c+1,d+1,ret+1)!=desc:
        return 18446744073709551615
    if index==0:
        return 2
    if index==1 or index==2:
        return 1
    if index==3:
        return ret
    if index==16:
        return op
    if index==17:
        return c
    if index==18:
        return d
    return 0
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
    fixed("hia-asm.v");version();fixed(" hepta.hia.program.v8 ");name("module","\n","/module");fixed("exports(");name("export",")");fixed("\n")
    for i in range(2):
        fp=f"/functions/{i}";bp=fp+"/blocks/0"
        fixed("fn ");name(f"f{i}_name","(")
        for j in range(2):name(f"f{i}_formal{j}",":",fp+f"/params/{j}");fixed("u64," if j==0 else "u64) -> (u64) effects() entry(")
        name(f"f{i}_entry",")");fixed("\nblock ");name(f"f{i}_label","(")
        for j in range(2):name(f"f{i}_p{j}",":",bp+f"/params/{j}");fixed("u64," if j==0 else "u64)\n  ")
        if i==0:
            name("f0_call",":",bp+"/ops/0/out/0");fixed("u64 = call(")
            name("f0_a",",",bp+"/ops/0/args/0");name("f0_b",")",bp+"/ops/0/args/1")
            fixed(' {"function":"');name("callee",'"',bp+"/ops/0/attrs/function");fixed("}\n  ")
        op=1 if i==0 else 0
        name(f"f{i}_out",":",bp+f"/ops/{op}/out/0");fixed("u64 = ")
        opcode(i,[(2,"int.add.wrap"),(3,"int.sub.wrap"),(4,"int.mul.wrap")])
        name(f"f{i}_lhs",",",bp+f"/ops/{op}/args/0");name(f"f{i}_rhs",")",bp+f"/ops/{op}/args/1")
        fixed("\n  ret(");name(f"f{i}_ret",")",bp+"/term/values/0");fixed("\nend\n")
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
    doc=compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"canonical_raw_call_cfg","exports":EXPORTS,"functions":inherited+[lookup]+fs})
    grammar=json.dumps({"schema":"hepta.experimental.canonical-raw-call.v1","raw_cap":8192,"name_cap":128,"roles":roles,"rows":rows},sort_keys=True,indent=2)+"\n"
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
