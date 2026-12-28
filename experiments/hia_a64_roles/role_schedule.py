"""Compile each unmodified source, link an application on the phone and run its checks."""
from struct import pack
from cli_cases import Schedule as Base
from cli_seed import IMAGE,TEXT,canonical,pin,need
import cli
import verify_cli
from plan import r
import role_cases as cases
import role_link as link

ASM = "f08a87e7adf875ebdbdc6f31a67dfcc495e90bb000045070f8883a82bcf73969"
M = 1<<20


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
        self.checks = {}
        self.images["stage3"] = cli.product(cli.source())
        need(tuple(map(pin,self.images["stage3"]))==(IMAGE,TEXT),"same verified compiler")
        src = link.source()
        need(pin(src)==ASM,"linker authoring")
        self.build("link",src)
        corpus,self.role_pin = r.resume.roster(root)
        old = verify_cli.load("subjects.json",verify_cli.SUBJECTS)
        self.roles = sorted(set(corpus)-set(cases.ROLES))
        need(len(self.roles)==58,"complementary roles")
        for name in self.roles:
            self.build(name,corpus[name])
            need(old["role-"+name]==self.docs[name],"exact previous body "+name)
            self.package(name)
            self.checks[name] = {}
            for row in cases.series(name,corpus):
                self.add(row.label,"run-"+name,row.payload,row.result,parts=row.parts,plain=True)
                self.checks[name][row.label] = row.observation
        self.controls()
        need(len(self.rows)==len(self.raw),"unique schedule")

    def package(self,name):
        source,text = self.images[name]
        image = link.expected(text)
        profile = bytes([link.ELF_TAG])
        self.images["run-"+name] = image,text
        self.add("run-"+name,"link",profile+source,image,parts=[profile,(name,0,len(source))])

    def controls(self):
        def raw(*nums):
            return pack("<"+str(len(nums))+"Q",*nums)
        # Select a returning arithmetic owner whose output fits the first
        # small projection, even when a subsequent range is invalid.
        key = "run-sha256_stream"
        head = raw(1,32,1184,0,1)+b"\0"
        patch = raw(1,32,1184,1,0)+b"\0"
        for label,payload in (
            ("short",b"x"*39),("large",raw(-1%(1<<64),32,1184,0,0)),
            ("output",raw(0,32*M+1,0,0,0)),("work",raw(0,0,384*M+1,0,0)),
            ("patch-count",raw(0,0,0,4097,0)),("query-count",raw(0,0,0,0,4097)),
            ("first",patch+raw(2,0,1)+b"x"),("offset",patch+raw(1,1185,0)),
            ("range",patch+raw(1,1183,2)+b"xx"),("truncated",patch+raw(0,1,2)+b"x"),
            ("wire-tail",head+raw(1,0,1)+b"x"),("last",head+raw(2,0,1)),
            ("read-long",head+raw(1,0,(1<<64)-1)),("read-short",head+raw(0,8,7)[:-1]),
            ("published",raw(1,32,2*M,0,1)+b"\0"+raw(1,0,M-7)),
            ("range-late",raw(1,32,1184,0,2)+b"\0"+raw(0,0,32,1,1184,1)),
        ):
            self.add("guard-"+label,key,payload,rc=0xffffffff)
        # Previous CLI image is built on the phone and reused for both failures.
        origin = "sha256_stream"
        prior = self.expected[origin]
        for i,tag,raw in ((0,b"\x01",prior),(1,b"R",prior[:-1])):
            self.add("refuse-link-"+str(i),"link",tag+raw,rc=0xffffffff,parts=[tag,(origin,0,len(raw))])
