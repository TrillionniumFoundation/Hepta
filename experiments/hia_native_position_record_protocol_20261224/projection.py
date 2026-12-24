"""Explicit experimental native semantic bridge; host relays immutable words/bytes and materializes strings/dicts."""
if not __debug__:raise RuntimeError("experimental native projection requires active assertions")
from pathlib import Path
from array import array
import struct,json,hashlib
H=Path(__file__).resolve().parent
LABELS_PIN="4843d903425e07d58caa880eb3d26b53944f4c698544a3dd1c7c115047f155b4"
MISSING=(1<<64)-1
ARG_COUNTS={"raw_start":0,"raw_step":3,"raw_query":1,"raw_finish":2,"record_preflight":2,"record_head":7,"record_span":5,"record_line":2,"name_mode":4,"ascii_byte":1,"value_mode":3,"quote_pair":5,"json_step":2,"json_finish":1}
PRE={1:"native assembly position source exceeds 1 MiB",2:"native assembly position records must be multiples of 128 bytes",3:"native assembly position count exceeds its source bound"}
HEAD={1:"unknown or incompatible kind/path code",2:"unknown or incompatible value flags",3:"fn context index disagrees with its path",4:"block context index disagrees with its path",5:"op context index disagrees with its path",6:"missing item index"}
def reject(index,reason):raise ValueError(f"native assembly position record {index}: {reason}")
class Projection:
    def __init__(self,call):
        self.call=call
        data=(H/"materialization.json").read_bytes()
        if hashlib.sha256(data).hexdigest()!=LABELS_PIN:raise ValueError("exact materialization table required")
        self.labels=json.loads(data)
    def coordinates(self,raw):
        # Scalar native raw state owns UTF8 validity and every coordinate;
        # host only stores the observed packed words in a local indexed array.
        call=self.call;state=call("raw_start");pos=array("Q")
        for off,byte in enumerate(raw):
            pos.append(call("raw_query",state))
            state=call("raw_step",state,byte,off)
            if state==0:raise ValueError("native assembly positions require valid UTF-8 source")
        pos.append(call("raw_query",state))
        if call("raw_finish",state,len(raw))!=1:raise ValueError("native assembly positions require valid UTF-8 source")
        return pos
    def decode_positions(self,raw,records):
        if type(raw) is not bytes or type(records) is not bytes:
            raise ValueError("native assembly source and position records must be bytes")
        call=self.call;size=len(raw)
        pre=call("record_preflight",size,len(records))
        if pre:raise ValueError(PRE[pre])
        coords=self.coordinates(raw);ascii_cache={};json_cache={}
        def coord(i):
            # Safe mechanical offset transport; the native span stage owns
            # outside-range versus interior-UTF8 rejection ordering.
            return coords[i] if i<len(coords) else 0
        def byte(i):return raw[i] if 0<=i<size else 256
        def span(index,start,end,label):
            first,last=coord(start),coord(end);r=call("record_span",size,start,end,first,last)
            if r==1:reject(index,label+" is outside the original source")
            if r==2:reject(index,label+" is not on UTF-8 boundaries")
            if r!=0:raise RuntimeError("unknown native span status")
            return first,last
        def ascii_value(index,start,end,label):
            span(index,start,end,label)
            # Native stage decides every ASCII byte; host decode is
            # final materialization after the complete native scan.
            key=(start,end)
            if key not in ascii_cache:
                for b in raw[start:end]:
                    if call("ascii_byte",b)!=1:reject(index,label+" must identify ASCII bytes")
                ascii_cache[key]=raw[start:end].decode("ascii")
            return ascii_cache[key]
        nodes=[]
        for index,row in enumerate(struct.iter_unpack("<16Q",records)):
            kind,path,fn,block,op,item,start,end,vs,ve,declared,flags,fs,fe,bs,be=row
            head=call("record_head",kind,path,fn,block,op,item,flags)
            if head<256:reject(index,HEAD[head])
            mask=head&15
            first,last=span(index,start,end,"span")
            if call("record_line",first,declared)!=0:reject(index,"line disagrees with the original source")
            node={"path":self.labels["paths"][str(path)].format(fn=fn,block=block,op=op,item=item),"kind":self.labels["kinds"][str(kind)],
                  "line":first>>32,"column":first&0xffffffff,"end_line":last>>32,"end_column":last&0xffffffff,"byte_start":start,"byte_end":end}
            for bit,label,s,e in ((1,"function",fs,fe),(2,"block",bs,be)):
                nm=call("name_mode",mask,bit,s,e)
                if nm==1:reject(index,"missing "+label+" name span")
                if nm==2:reject(index,label+" name without its context")
                if nm==257:node[label]=ascii_value(index,s,e,label+" name")
                elif nm!=256:raise RuntimeError("unknown native name state")
            mode=call("value_mode",flags,vs,ve)
            if mode==1:reject(index,"absent value requires two missing offsets")
            if mode==257:node["value"]=ascii_value(index,vs,ve,"value")
            elif mode==258:
                span(index,vs,ve,"JSON string value")
                if call("quote_pair",size,vs,ve,byte(vs-1),byte(ve))!=1:
                    reject(index,"JSON string value must exclude its surrounding quotes")
                key=(vs,ve)
                if key not in json_cache:
                    state=1
                    for b in raw[vs:ve]:
                        state=call("json_step",state,b)
                        if state==0:reject(index,"invalid complete JSON string value")
                    if call("json_finish",state)!=1:reject(index,"invalid complete JSON string value")
                    # Exact complete JSON string grammar was already accepted by
                    # native code. Python only materializes its decoded string,
                    # preserving Python's lone escaped surrogate behavior.
                    json_cache[key]=json.loads(raw[vs-1:ve+1])
                node["value"]=json_cache[key]
            elif mode!=256:raise RuntimeError("unknown native value state")
            if head&16:node["origin_path"]=f"/functions/{fn}/params/{item}"
            nodes.append(node)
        return nodes
