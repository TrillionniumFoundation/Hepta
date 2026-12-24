"""Author complete original assembly position record protocol semantic stages."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import argparse,ast,json,sys
from hashlib import sha256
from pathlib import Path
HERE=Path(__file__).resolve().parent
REFERENCE_SHA="2478ec226eab60db26ca5b1d0544b3fa2fa2e06220d3bac3be4c465895339b10"
AUTHOR_BUILDER_SHA="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
EXPORTS=["raw_start","raw_step","raw_query","raw_finish","record_preflight","record_head","record_span","record_line","name_mode","ascii_byte","value_mode","quote_pair","json_step","json_finish"]
# Raw _coordinates semantics are distinct from strict assembly _source:
# every valid Unicode scalar including BOM, C0 and bare CR is counted,
# LF alone resets column; only raw length is bounded by 1 MiB.
# State stores zero-based line and scalar column independently in 21 bits;
# eight nonzero continuation modes fit in the remaining high bits.
SOURCE=r'''
def pack(line:u64,column:u64,mode:u64) -> u64:
    return 1 + line + column * 2097152 + mode * 4398046511104

def valid(state:u64) -> bool:
    if state == 0 or state > 35184372088832:
        return False
    x = state - 1
    line = x & 2097151
    column = (x >> 21) & 2097151
    mode = x >> 42
    return line <= 1048576 and column <= 1048576 and line + column <= 1048576 and mode <= 7

def raw_start() -> u64:
    return 1

def raw_step(state:u64,byte:u64,offset:u64) -> u64:
    if valid(state) == False or byte > 255 or offset >= 1048576:
        return 0
    x = state - 1
    line = x & 2097151
    column = (x >> 21) & 2097151
    mode = x >> 42
    if line + column >= 1048576:
        return 0
    if mode == 0:
        if byte == 10:
            return pack(line + 1,0,0)
        if byte < 128:
            return pack(line,column + 1,0)
        if byte >= 194 and byte <= 223:
            return pack(line,column,1)
        if byte == 224:
            return pack(line,column,4)
        if byte == 237:
            return pack(line,column,5)
        if (byte >= 225 and byte <= 236) or (byte >= 238 and byte <= 239):
            return pack(line,column,2)
        if byte == 240:
            return pack(line,column,6)
        if byte >= 241 and byte <= 243:
            return pack(line,column,3)
        if byte == 244:
            return pack(line,column,7)
        return 0
    if byte < 128 or byte > 191:
        return 0
    if mode == 1:
        return pack(line,column + 1,0)
    if mode == 2 or mode == 3:
        return pack(line,column,mode - 1)
    if mode == 4:
        if byte < 160:
            return 0
        return pack(line,column,1)
    if mode == 5:
        if byte > 159:
            return 0
        return pack(line,column,1)
    if mode == 6:
        if byte < 144:
            return 0
        return pack(line,column,2)
    if mode == 7:
        if byte > 143:
            return 0
        return pack(line,column,2)
    return 0

def raw_query(state:u64) -> u64:
    if valid(state) == False:
        return 0
    x = state - 1
    if (x >> 42) != 0:
        return 0
    return ((x & 2097151) + 1) * 4294967296 + ((x >> 21) & 2097151) + 1

def raw_finish(state:u64,length:u64) -> u64:
    if length > 1048576 or raw_query(state) == 0:
        return 0
    return 1

def span_ok(size:u64,start:u64,end:u64,first:u64,last:u64) -> bool:
    if size > 1048576 or start > end or end > size:
        return False
    fl = first >> 32
    fc = first & 4294967295
    ll = last >> 32
    lc = last & 4294967295
    if fl == 0 or fc == 0 or ll == 0 or lc == 0:
        return False
    if fl > size + 1 or fc > size + 1 or ll > size + 1 or lc > size + 1:
        return False
    if first > last:
        return False
    if start == end:
        return first == last
    return first != last

def span_field(size:u64,start:u64,end:u64,first:u64,last:u64,selector:u64) -> u64:
    if span_ok(size,start,end,first,last) == False:
        return 0
    if selector == 1:
        return first >> 32
    if selector == 2:
        return first & 4294967295
    if selector == 3:
        return last >> 32
    if selector == 4:
        return last & 4294967295
    return 0

def declared_line_matches(size:u64,start:u64,end:u64,first:u64,last:u64,declared:u64) -> u64:
    if span_ok(size,start,end,first,last) and (first >> 32) == declared:
        return 1
    return 0
'''
SOURCE+=r"""
def record_preflight(size:u64,bytes_count:u64) -> u64:
    if size>1048576:
        return 1
    if (bytes_count&127)!=0:
        return 2
    if (bytes_count>>7)>size+1:
        return 3
    return 0

def record_head(kind:u64,path:u64,fn:u64,block:u64,op:u64,item:u64,flags:u64) -> u64:
    spec=path_spec(path)
    if spec==0 or (spec&255)!=kind:
        return 1
    allowed=flag_spec(kind)
    if flags==0:
        if (allowed&1)==0:
            return 2
    elif flags==1:
        if (allowed&2)==0:
            return 2
    elif flags==2:
        if (allowed&4)==0:
            return 2
    elif flags==3:
        if (allowed&8)==0:
            return 2
    else:
        return 2
    m=spec>>8
    if (fn!=18446744073709551615)!=((m&1)!=0):
        return 3
    if (block!=18446744073709551615)!=((m&2)!=0):
        return 4
    if (op!=18446744073709551615)!=((m&4)!=0):
        return 5
    if (m&8)!=0 and item==18446744073709551615:
        return 6
    if path==26:
        return 272|m
    return 256|m

def record_span(size:u64,start:u64,end:u64,first:u64,last:u64) -> u64:
    if start>end or end>size or size>1048576:
        return 1
    if first==0 or last==0:
        return 2
    return 0

def record_line(first:u64,declared:u64) -> u64:
    if (first>>32)!=declared:
        return 1
    return 0

def name_mode(mask:u64,which:u64,start:u64,end:u64) -> u64:
    if mask>15 or (which!=1 and which!=2):
        return 4
    if (mask&which)!=0:
        if start==18446744073709551615 or end==18446744073709551615:
            return 1
        return 257
    if start!=18446744073709551615 or end!=18446744073709551615:
        return 2
    return 256

def ascii_byte(byte:u64) -> u64:
    if byte>127:
        return 0
    return 1

def value_mode(flags:u64,start:u64,end:u64) -> u64:
    if flags==1 or flags==3:
        if start!=18446744073709551615 or end!=18446744073709551615:
            return 1
        return 256
    if flags==0:
        return 257
    if flags==2:
        return 258
    return 2

def quote_pair(size:u64,start:u64,end:u64,before:u64,after:u64) -> u64:
    if start==0 or end>=size or before!=34 or after!=34:
        return 0
    return 1

def json_step(state:u64,byte:u64) -> u64:
    if state==0 or state>6 or byte>255:
        return 0
    if state==1:
        if byte<32 or byte==34:
            return 0
        if byte==92:
            return 2
        return 1
    if state==2:
        if byte==117:
            return 6
        if byte==34 or byte==92 or byte==47 or byte==98 or byte==102 or byte==110 or byte==114 or byte==116:
            return 1
        return 0
    if (byte>=48 and byte<=57) or (byte>=65 and byte<=70) or (byte>=97 and byte<=102):
        if state==3:
            return 1
        return state-1
    return 0

def json_finish(state:u64) -> u64:
    if state==1:
        return 1
    return 0
"""

def sha(b):return sha256(b).hexdigest()
def generate(root):
    for name,expected in (("hepta/hia_assembly_source_positions.py",REFERENCE_SHA),("tools/generate_hia_selfhost.py",AUTHOR_BUILDER_SHA)):
        if sha((root/name).read_bytes())!=expected:raise ValueError("pinned source differs: "+name)
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
    from hepta.hia_assembly_source_positions import _PATHS,_FLAGS
    # Source-bound numeric tables, independent original reference remains unchanged.
    table="\ndef path_spec(path:u64) -> u64:\n"
    masks={"fn":1,"block":2,"op":4,"item":8}
    for code,(kind,template,required) in sorted(_PATHS.items()):
        table+=f"    if path=={code}:\n        return {kind+256*sum(masks[k] for k in required)}\n"
    table+="    return 0\n\ndef flag_spec(kind:u64) -> u64:\n"
    for kind,flags in sorted(_FLAGS.items()):
        table+=f"    if kind=={kind}:\n        return {sum(1<<x for x in flags)}\n"
    table+="    return 0\n"
    nodes=ast.parse(SOURCE+table).body
    signatures={node.name:([arg.annotation.id for arg in node.args.args],node.returns.id) for node in nodes}
    names={node.name:node.name for node in nodes};total=total_scalar_functions(nodes)
    functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({"name":node.name,"params":[b.param(x) for x in b.params],"returns":[b.returns],
                          "effects":["trap"] if node.name not in ("pack","raw_start") else [],"entry":"b0","blocks":b.blocks})
    doc=compact_authoring_cfg({"schema":"hepta.hia.program.v8","module":"assembly_position_record_v2","exports":EXPORTS,"functions":functions})
    labels={"paths":{str(c):t for c,(_,t,_) in _PATHS.items()},"kinds":{}}
    from hepta.hia_assembly_source_positions import _KINDS
    labels["kinds"]={str(k):v for k,v in _KINDS.items()}
    return render_assembly(doc).encode("utf8"),(json.dumps(labels,sort_keys=True,indent=2)+"\n").encode()
def main():
    a=argparse.ArgumentParser();a.add_argument("--source-root",type=Path,required=True);a.add_argument("--check",action="store_true");n=a.parse_args()
    data,labels=generate(n.source_root.resolve(strict=True))
    for p,content in ((HERE/"position_record.hepta",data),(HERE/"materialization.json",labels)):
        if n.check:
            if p.read_bytes()!=content:raise ValueError("generated source differs")
        else:
            with p.open("xb") as f:f.write(content)
    print(json.dumps({"source_sha256":sha(data),"source_bytes":len(data)},sort_keys=True))
if __name__=="__main__":main()
