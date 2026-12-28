"""Extend the CLI schedule with role calls, device-side static linking and all scalar cases."""
from pathlib import Path
from struct import pack,unpack_from
import json
import sys

HERE=Path(__file__).resolve().parent
CLI=HERE.parent/"hia_a64_cli"
sys.path[:0]=[str(HERE),str(CLI)]
import support
import cli_seed as cold
from cli_seed import canonical,need,pin
import cli_flow as flow

# Pure HIA calls on synthetic bytes only. The native process has no
# transport, audit storage, credentials, scheduler or operating authority.
MESSAGES=(b"",b"{}",b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n',bytes(range(32)),
          b'{"jsonrpc":"2.0","id":5,"method":"initialize","params":{"protocolVersion":"2025-06-18",'
          b'"capabilities":{},"clientInfo":{"name":"offline","version":"1"}}}\n',
          b'{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"host_list","arguments":{}}}\n',
          b'{"jsonrpc":"2.0","id":"req","method":"ping"}\n',
          b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')


def static_image(start,observer,obj,name):
    import reference
    wire=reference.request(start,observer,obj,name)
    elf,text,record=reference.expected(start,observer,obj,name)
    need(wire[32:]==start+observer+obj and elf[record["text_offset"]:record["rx_bytes"]]==text,"static link")
    return wire,elf,text,record


def vectors(sample):
    for at in range(0,len(sample["cases"]),128):
        block=sample["cases"][at:at+128]
        payload=bytearray(pack("<I",len(block)))
        results=bytearray()
        for item in block:
            a=item["arguments"]
            payload.extend(pack("<5I6Q",48,8,8,0,0,*a,*([0]*(6-len(a)))))
            results.extend(pack("<Q",item["expected"]))
        yield bytes(payload),bytes(results)


def image(key):
    return "m"+str(key)


class Work:
    def __init__(self,root,objects):
        sys.path.insert(0,str(root))
        from plan import r,scalar_q
        from cli_cases import Schedule
        s=self.s=Schedule(root)
        need(canonical(s.rows)==(CLI/"tasks.json").read_bytes() and
             canonical(s.docs)==(CLI/"subjects.json").read_bytes(),"original CLI workload")
        self.start,self.observer=support.read(objects)
        self.inputs=inputs={}
        self.calls=calls=[]
        self.links=links={}
        self.responses={}
        s.saved.update("arm64_object_container-"+key for key in s.objects)
        s.build("linker",(support.STATIC/"linker.hepta").read_bytes(),"restored")
        keys={row[0]:image(i) for i,row in enumerate(s.rows)}
        self.keys=keys
        for i,payload in enumerate(MESSAGES):
            inputs["input"+str(i)]=payload
        ev=r.resume.evaluate
        need(tuple(MESSAGES[:4])==ev.INPUTS,"same original probes")
        for key,src in s.subjects.items():
            if not key.startswith("role-"):
                continue
            unit=r.wide.admit(src)
            need(unit.core==s.docs[key][2],"service Core")
            for i,payload in enumerate(MESSAGES):
                rc,output,steps=ev.evaluate(unit,payload)
                status=86 if rc is None else 75 if rc>1048576 else 0
                need(output==b"" if status else len(output)==rc,"valid service result")
                label="input"+str(i)
                self.responses[key,label]=output
                calls.append([key,label,len(payload),pin(payload),status,rc,len(output),pin(output),steps])
        need(len(calls)==62*len(MESSAGES),"all roles")
        self.vector_rows=[]
        self.vector_outputs={}
        for i,sample in enumerate(scalar_q.fixtures()):
            key=sample["name"]
            obj=s.objects[key]
            label="arm64_object_container-"+key
            need(s.expected[label]==pack("<Q",len(obj))+obj,"whole original object")
            wire,elf,text,record=static_image(self.start,self.observer,obj,key)
            need(scalar_q.elf_function(obj,key,len(text))==text,"unmodified object text")
            inputs["prefix"+str(i)]=wire[:32]
            links[key]=dict(obj=pin(obj),wire=pin(wire),image=record,cases=len(sample["cases"]),
                            fixture=pin(canonical(sample["cases"])),slot=i)
            self.responses["link",key]=elf
            self.responses["text",key]=text
            for j,(raw,expected) in enumerate(vectors(sample)):
                name=f"test{i}_{j}"
                inputs[name]=raw
                self.vector_rows.append([key,name,pin(raw),len(expected)//8,pin(expected)])
                self.vector_outputs[name]=expected
        need(len(links)==11 and sum(row[3] for row in self.vector_rows)==868,"all scalar cases")
        self.inventory=dict(roles=calls,links=links,vectors=self.vector_rows,linker=s.docs["linker"],
                            cli=pin((CLI/"tasks.json").read_bytes()),subjects=pin((CLI/"subjects.json").read_bytes()),
                            support={k:pin(v) for k,v in zip(("start.o","scalar.o"),(self.start,self.observer))})

    def recipe(self):
        s=self.s
        files,outputs=flow.recipe(s)
        need(not set(files)&set(self.inputs) and not any(b"\x7fELF" in b for b in self.inputs.values()),"input types")
        files.update(self.inputs)
        files.update({"start.o":self.start,"scalar.o":self.observer})
        lines=[files["driver"].decode()]
        for i,row in enumerate(self.calls):
            key,name,n,digest,status,rc,size,expected,ticks=row
            exe="./"+self.keys[key]
            guard="check "+exe+" "+s.docs[key][-1]+" 94"
            lines.extend([guard,"status=0",f"{exe} --audit < {name} > response 2> side || status=$?",
                          f'[ "$status" = {status} ] || exit 95',
                          f'printf "%04d%03d" {i} "$status"',guard,"cat side response"])
        linker="./"+self.keys["linker"]
        guard="check "+linker+" "+s.docs["linker"][-1]+" 96"
        outputs.add("run")
        for key,meta in self.links.items():
            loc=self.keys["arm64_object_container-"+key]
            lines.extend([guard,"cat prefix"+str(meta["slot"])+" start.o scalar.o > assembled",
                          "tail -c +9 "+loc+" >> assembled","check assembled "+meta["wire"]+" 97",
                          linker+" --audit < assembled > run 2> side",
                          "check run "+meta["image"]["executable_sha256"]+" 98",guard,
                          "cat side run","chmod 500 run"])
            for subject,name,_,_,_ in self.vector_rows:
                if subject==key:
                    lines.extend(["./run < "+name+" > response 2> diagnostic",
                                  '[ ! -s diagnostic ] || exit 99',"cat response"])
            lines.extend(["check run "+meta["image"]["executable_sha256"]+" 98","rm run"])
        files["driver"]=("\n".join(lines)+"\n").encode()
        need({k for k,v in files.items() if b"\x7fELF" in v}=={"start.o","scalar.o"},"only static support")
        return files,outputs

    def verify(self,raw):
        end=0
        for name,key,_,_,_,status,_,size,_,_ in self.s.rows:
            n=len(self.s.images[key][1])
            end+=7+size+(0 if status==69 else n if status==74 else 2*n+24)
        clocks,products=flow.verify(self.s,raw[:end])
        events=dict(cli=clocks,roles=[],links=[],vectors=[])
        pos=end

        def take(n):
            nonlocal pos
            x=raw[pos:pos+n]
            need(len(x)==n,"short observation")
            pos+=n
            return x

        def audit(key,rc):
            text=self.s.images[key][1]
            need(take(len(text))==text,"loaded before "+key)
            if rc is None:
                return [0,0]
            result,ns,flag=unpack_from("<3Q",take(24))
            need(result==rc and 0<ns<20000000000 and flag in (0,1),"HIA return "+key)
            need(take(len(text))==text,"loaded after "+key)
            return [ns,flag]

        for i,(key,name,n,digest,status,rc,size,expected,ticks) in enumerate(self.calls):
            need(take(7)==f"{i:04d}{status:03d}".encode(),"role process status "+key)
            events["roles"].append(audit(key,rc))
            need(take(size)==self.responses[key,name],"role output "+key)
        for key in self.links:
            elf=self.responses["link",key]
            events["links"].append(audit("linker",len(elf)))
            need(take(len(elf))==elf,"linked from full object "+key)
            text=self.responses["text",key]
            for owner,name,_,count,_ in self.vector_rows:
                if owner!=key:
                    continue
                need(take(len(text))==text,"scalar loaded before")
                expected=self.vector_outputs[name]
                times=[]
                for i in range(count):
                    length,ns,same=unpack_from("<3Q",take(24))
                    value=take(8)
                    need(length==8 and 0<ns<20000000000 and same==int(value==b"\xa5"*8)
                         and value==expected[8*i:8*i+8],"scalar "+name+" "+str(i))
                    times.append(ns)
                need(take(len(text))==text,"scalar loaded after")
                events["vectors"].append(times)
        need(pos==len(raw),"no surplus observations")
        return events,products

    def report(self,files,events,products):
        meta=flow.report(self.s,files,events["cli"],products)
        meta["measurements"]={k:v for k,v in events.items() if k!="cli"}
        meta["inventory"]=pin(canonical(self.inventory))
        return meta

    def rebuild(self,doc,external):
        stream=flow.rebuild(self.s,doc["samples"],external)
        extra=doc["measurements"]
        def audit(key,rc,event):
            text=self.s.images[key][1]
            stream.extend(text)
            if rc is None:
                need(event==[0,0],"no ABI record on trap")
                return
            stream.extend(pack("<3Q",rc,*event))
            stream.extend(text)
        for i,(row,event) in enumerate(zip(self.calls,extra["roles"],strict=True)):
            key,name,_,_,status,rc,_,_,_=row
            stream.extend(f"{i:04d}{status:03d}".encode())
            audit(key,rc,event)
            stream.extend(self.responses[key,name])
        runs=iter(extra["vectors"])
        for key,event in zip(self.links,extra["links"],strict=True):
            elf=self.responses["link",key]
            text=self.responses["text",key]
            audit("linker",len(elf),event)
            stream.extend(elf)
            for owner,name,_,count,_ in self.vector_rows:
                if owner!=key:
                    continue
                stream.extend(text)
                expected=self.vector_outputs[name]
                for i,ns in zip(range(count),next(runs),strict=True):
                    val=expected[8*i:8*i+8]
                    stream.extend(pack("<3Q",8,ns,int(val==b"\xa5"*8))+val)
                stream.extend(text)
        need(next(runs,None) is None,"all cases")
        return stream

