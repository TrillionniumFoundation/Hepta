"""Prepare verified scalar and program requests. No native payload is transferred to Android."""
from struct import pack,unpack_from
from plan import r,scalar_q,self_q
from cli_seed import need,pin,canonical,ASM,IMAGE,TEXT
import cli
from pins import PINS

CROSS = "b661331ed7a02d0f725d6b2b44f3e08c82cbd86112234a862ca0b6299bc8ceb6"

MIRROR = """
def echo(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) > length(o):
        return NO_SPACE
    i = 0
    while i < length(s):
        store(o,i,byte(s,i))
        i = i+1
    return length(s)
"""


def profile(raw):
    first,rest = raw.split(b"\n",1)
    name = first.rsplit(b" ",1)[0]+b" selfhost_exec"
    return name+b"\n"+rest


class Schedule:
    def __init__(self,root):
        self.rows = []
        self.images = {}
        self.subjects = {}
        self.raw = {}
        self.expected = {}
        self.products = {}
        self.sources = {}
        self.docs = {}
        self.saved = set()
        self.trials = {}
        source = cli.source()
        edited = cli.source(True)
        need(pin(source)==ASM and sum(a!=b for a,b in zip(source.splitlines(),edited.splitlines(),strict=True))==1,
             "one changed HIA line")
        self.images["stage3"] = cli.product(source)
        need(tuple(map(pin,self.images["stage3"]))==(IMAGE,TEXT),"direct ARM64 reference")
        self.build("edit1",edited)
        self.build("edit2",edited,"edit1",True)
        self.build("edit3",edited,"edit2",True)
        self.build("rollback",source,"edit3",True)
        self.build("restored",source,"rollback")
        need(self.images["edit2"]==self.images["edit3"] and self.images["stage3"]==self.images["restored"]
             and len({self.images[k][0] for k in ("stage3","edit1","edit2","rollback")})==4,
             "edited fixed point and return")
        partition = (r.n.cycle.link.prior.PART/"partition.hepta").read_bytes()
        base = root/r.n.cycle.link.prior.SRC
        original = (base/"selfhost.hepta").read_bytes()
        self.build("selfhost",original,"restored")
        self.build("partition",partition,"restored")
        self.build("echo",r.challenges.source(text=MIRROR,module="native64_echo"))
        for role in r.scalar.WORDS:
            self.build(role,(base/(role+".hepta")).read_bytes(),"restored")
        for name,raw,size,known in (("m3",profile(original),628650,PINS["compiler"]),
                                    ("partition",partition,64014,PINS["partition"]),
                                    ("cross",profile(source),285974,CROSS)):
            self.add("x86-"+name,"selfhost",raw,digest=known,size=size,plain=True)
        self.add("flat-m3","selfhost",original,digest=PINS["selfhost"],size=628108)
        self.controls((base/"bytesum.hepta").read_bytes())
        self.scalar()
        programs,self.role_pin = r.resume.roster(root)
        for name,raw in programs.items():
            self.build("role-"+name,raw,"restored")
        for row in r.challenges.planner(root,r.n.cycle.link.prior.PART):
            source = programs[row.name]
            need(row.src==b"\4"+source,"partition source identity")
            self.add("plan-"+row.name,"partition",row.src,size=row.rc,digest=row.digest,plain=True)
        need(len(self.rows)==len(self.raw),"unique requests")

    def build(self,label,src,using="stage3",edited=False):
        model = r.wide.admit(src)
        function = r.n.encoding.reference(model,edited=edited)
        image = cli.standalone(function)
        self.images[label] = image,function
        self.add(label,using,src,image,plain=not label.startswith("role-"))
        self.subjects[label] = src
        self.docs[label] = [len(src),pin(src),model.core,len(function),pin(function),len(image),pin(image)]

    def add(self,name,using,src,result=b"",rc=None,size=None,digest=None,cap=0,plain=False,status=None,flags=None,parts=None):
        need(name not in self.raw and using in self.images,"order and producer "+name)
        if size is None:
            size = len(result)
        if digest is None:
            digest = pin(result)
        if rc is None:
            rc = 0 if cap else size
        if status is None:
            status = 75 if rc>1048576 else 0
        if flags is None:
            flags = ["--cursor="+str(cap)] if cap else []
        if parts:
            data = []
            for k in parts:
                if isinstance(k,bytes):
                    data.append(k)
                else:
                    origin,at,n = k
                    self.saved.add(origin)
                    data.append(self.expected[origin][at:at+n])
            need(b"".join(data)==src,"exact local handoff "+name)
        self.raw[name] = src
        self.expected[name] = result if pin(result)==digest else None
        self.trials[name] = (flags,parts)
        self.rows.append([name,using,len(src),pin(src),cap,status,rc,size,digest,int(plain)])

    def controls(self,sample):
        for case in r.challenges.bad_source(sample)[:-2]:
            self.add(case.name,"restored",case.src,rc=case.rc)
        for i,data in enumerate((b"",b"x",bytes(range(256))*257,bytes(range(256))*4096)):
            self.add("echo-"+str(i),"echo",data,data,plain=True)
        self.add("over","echo",bytes(1048577),status=74)
        for i,options in enumerate((["--cursor=0"],["--cursor=01"],["--cursor=1a"],["--cursor=1048577"],
                                    ["--cursor="],["--other"],["--audit"],["--cursor=8","--audit"])):
            self.add("badarg-"+str(i),"echo",b"q",flags=options,status=69)
        self.add("wrong-buffer","restored",sample,rc=0xfffffffe,cap=40)

    def scalar(self):
        fragments = []
        def batch(tool,rows):
            result = {}
            for item in rows:
                tag = item.name
                name = tool+"-"+tag
                src = item.src
                body = item.expected
                cap = item.cap if item.full else 0
                success = item.rc in (0,None)
                if cap:
                    n = unpack_from("<Q",body,cap)[0] if success else 0
                    need(n<=cap,"valid result cursor")
                    body = body[:n]
                parts = []
                if success and tool=="arm64_scalar_lowering":
                    parts = [("arm64_scalar_packet-"+tag,0,len(src))]
                if success and tool=="arm64_encoding":
                    fragments.append((name,8,len(body)-8))
                if success and tool=="arm64_object_container":
                    at = 64+len(tag)
                    parts = [src[:at]]
                    if tag=="hia_portable_u8_subtracted":
                        need(len(fragments)==31,"all instruction commands")
                        parts.extend(fragments)
                    else:
                        parts.append(("arm64_scalar_lowering-"+tag,16,len(src)-at))
                self.add(name,tool,src,body,rc=item.rc,cap=cap,plain=success,parts=parts)
                result[tag] = item.expected
            return result
        self.objects = r.fixtures.objects(scalar_q,batch,{k:k for k in r.scalar.WORDS})
