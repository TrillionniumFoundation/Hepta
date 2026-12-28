"""Device-only ELF/object handoffs and independent semantic controls."""
from hashlib import sha256
from struct import pack,unpack_from
from cli_cases import Schedule as Base
from cli_seed import need,pin,canonical,IMAGE,TEXT
from hepta.hia_program_runtime import execute_program
from hepta.hia_program import verify_program
import cli
from plan import r,scalar_q
import exec_link as linker
import service_cases

LINK = "fd7ab8eee5489adb7004b56f3456f255ebd71fa6754265566fddc8cbeace2f79"


def vectors(item):
    checked = verify_program(scalar_q.canonical(item["document"]))
    name = item["name"]
    rows = item["cases"].copy()
    widths = [int(f["type"][1:]) for f in item["document"]["functions"][0]["params"]]
    if widths and widths[0]>=32:
        for i in range(1024):
            prefix = name.encode()+pack("<I",i)
            args = [int.from_bytes(sha256(prefix+bytes([j])).digest()[:8],"little")%(1<<k)
                    for j,k in enumerate(widths)]
            rows.append(dict(arguments=args))
    inputs = []
    outputs = []
    for row in rows:
        args = row["arguments"]
        result = execute_program(checked,name,args,max_steps=128)
        need(result["status"]=="returned" and len(result["values"])==1,"scalar reference")
        value, = result["values"]
        need(value==row.get("expected",value),"original scalar cases")
        inputs.append(pack("<6Q",*args,*([0]*(6-len(args)))))
        outputs.append(pack("<Q",value))
    return b"".join(inputs),b"".join(outputs)


class Schedule(Base):
    def __init__(self,root):
        self.rows = []
        self.images = {}
        self.subjects = {}
        self.raw = {}
        self.expected = {}
        self.saved = set()
        self.docs = {}
        self.trials = {}
        self.steps = {}
        self.deploy = {}
        self.images["stage3"] = cli.product(cli.source())
        need(tuple(map(pin,self.images["stage3"]))==(IMAGE,TEXT),"same bare compiler")
        unit = linker.source()
        need(pin(unit)==LINK,"admitted HIA linker")
        self.build("link",unit)
        base = root/r.n.cycle.link.prior.SRC
        for key in r.scalar.WORDS:
            self.build(key,(base/(key+".hepta")).read_bytes())
        programs,self.role_pin = r.resume.roster(root)
        for key in service_cases.ROLES:
            self.build(key,programs[key])
        self.scalar()
        self.link()
        self.controls()
        self.cutoff = len(self.rows)
        for fixture in scalar_q.fixtures():
            name = fixture["name"]
            src,result = vectors(fixture)
            self.add("check-"+name,"run-"+name,src,result,plain=True)
        name = "hia_portable_six_u64"
        example = self.raw["check-"+name]
        for n in (0,47,49,len(example)-1):
            self.add("truncated-"+str(n),"run-"+name,example[:n],rc=0xffffffff)
        for label,role,src,result,rc,parts,ops in service_cases.evaluate(root,programs):
            self.add(label,"run-"+role,src,result,rc=rc,parts=parts,plain=bool(result))
            self.steps[label] = ops
        need(len(self.raw)==len(self.rows) and len(self.deploy)==15,"all installed entries")

    def publish(self,label,key,profile,text):
        raw = bytes([profile])+self.expected[key]
        image = linker.expected(profile,text)
        parts = [raw[:1],(key,0,len(raw)-1)]
        target = "run-"+label
        self.images[target] = image,text
        self.add(target,"link",raw,image,parts=parts)
        self.deploy[target] = [key,profile,len(text),pin(text),len(image),pin(image)]

    def link(self):
        for name,raw in self.objects.items():
            key = "arm64_object_container-"+name
            need(self.expected[key]==pack("<Q",len(raw))+raw,"original ELF")
            table = unpack_from("<Q",raw,40)[0]
            size = unpack_from("<Q",raw,table+96)[0]
            text = scalar_q.elf_function(raw,name,size)
            self.publish(name,key,0,text)
        for i,label in enumerate(service_cases.ROLES,1):
            self.publish(label,label,i,self.images[label][1])

    def controls(self):
        # The host sends one changed byte, never a pre-linked image.
        name = "hia_portable_u8_subtracted"
        target = "arm64_object_container-"+name
        raw = self.expected[target]
        table = unpack_from("<Q",raw,48)[0]+8
        symbols = unpack_from("<Q",raw,table+3*64+24)[0]+8
        for label,key,fields in (("run-"+name,target,[0,8,24,48,table+96,table+2*64+32,
                                     table+4*64+32,symbols+72,symbols+88,symbols+100]),
                                 ("run-mcp_canonical","mcp_canonical",[0,16,64,96,104,160,-1])):
            wire = self.raw[label]
            profile = wire[:1]
            for i,j in enumerate(fields):
                at = j%(len(wire)-1)
                v = bytes([wire[at+1]^1])
                seq = [profile]
                if at:
                    seq.append((key,0,at))
                seq.append(v)
                if at+2<len(wire):
                    seq.append((key,at+1,len(wire)-at-2))
                changed = wire[:at+1]+v+wire[at+2:]
                self.add("reject-"+key+"-"+str(i),"link",changed,rc=0xffffffff,parts=seq)
        self.add("reject-profile","link",b"\xff"+raw,rc=0xffffffff,parts=[b"\xff",(target,0,len(raw))])
        self.add("reject-truncated","link",b"\0"+raw[:-1],rc=0xffffffff,parts=[b"\0",(target,0,len(raw)-1)])
