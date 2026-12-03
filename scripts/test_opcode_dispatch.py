"""Finite source semantics for the exact opcode-dispatch profile; not native qualification."""
from __future__ import annotations
import ast,copy,hashlib,random,unittest
from collections import Counter
import opcode_dispatch_profile as candidate
MASK=(1<<64)-1
class Fault(Exception):pass
def original_instruction():
    from tools.generate_hia_core_admission import source_program
    return next(n for n in ast.parse(source_program()).body if n.name=="instruction")
def literals(fn):
    result=[]
    for node in fn.body[1:]:
        if not isinstance(node,ast.If):break
        n,a,b,c=[x.value for x in node.test.left.args[2:]]
        raw=b"".join(x.to_bytes(8,"little") for x in (a,b,c))[:n]
        result.append((raw,node.body[0].value))
    return result
def outcome(fn,raw,node=1,kind=4,start=256,count=None,extent=None,alias=False):
    count=len(raw) if count is None else count
    size=max(512,start+len(raw)+24) if start<1<<20 else 512
    if extent is not None:size=extent
    w=bytearray(size);o=w if alias else bytearray(b"\xa5"*256)
    record=(64+node*56)&MASK
    for at,value in ((record,kind),(record+24,start),(record+32,count)):
        at &= MASK
        if at+8<=len(w):w[at:at+8]=(value&MASK).to_bytes(8,"little")
    if start<=len(w) and len(raw)<=len(w)-start:w[start:start+len(raw)]=raw
    reads=[];effects=[]
    def load(at):
        at &= MASK
        for i in range(8):
            if ((at+i)&MASK)>=len(w):raise Fault("read",str((at+i)&MASK))
        reads.append(("word",at));return int.from_bytes(w[at:at+8],"little")
    def readbyte(at):
        at &= MASK
        if at>=len(w):raise Fault("read",str(at))
        reads.append(("byte",at));return w[at]
    def get(buf,at):
        assert buf is w
        return load(at)
    def k(buf,n):return MASK if n==MASK else get(buf,(64+n*56)&MASK)
    def c(buf,n):return 0 if n==MASK else get(buf,(64+n*56+32)&MASK)
    def same(buf,at,size,n,a,b,cc):
        if size!=n:return 0
        for i in range(n):
            word=a if i<8 else b if i<16 else cc
            shift=i*8 if i<8 else (i-8)*8 if i<16 else (i-16)*8
            if readbyte((at+i)&MASK)!=((word>>shift)&255):return 0
        return 1
    def text_is(buf,n,width,a,b,cc):
        if k(buf,n)!=4:return 0
        return same(buf,get(buf,(64+n*56+24)&MASK),c(buf,n),width,a,b,cc)
    def field(buf,ins,flag):
        assert buf is w
        effects.append(("field",ins,flag));return node
    def local_types(s,buf,out,ins,a,r,policy,info):
        assert buf is w and out is o
        effects.append(("admission",ins,a,r,policy,info))
        if len(out)>0:out[0]=173
        return 7
    def diagnostic(*args):
        norm=[]
        for x in args:
            norm.append("w" if x is w else "o" if x is o else x)
        effects.append(("diagnostic",tuple(norm)))
        if len(o)>0:o[0]=99
        return 0
    tail=fn.body[-2].value.func.id
    env={"readbuf":object,"mutbuf":object,"u64":int,"u32":int,"field":field,"get":get,"kind":k,"count":c,"same":same,"text_is":text_is,"local_types":local_types,tail:diagnostic}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(fn)],type_ignores=[])),"<exact-dispatch>","exec"),env)
    try:result=("return",env["instruction"](b"",w,o,9))
    except Fault as error:result=("trap",error.args)
    return {"result":result,"w":bytes(w),"o":bytes(o),"effects":effects,"reads":reads}
class DispatchControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=original_instruction();cls.new,cls.witness=candidate.dispatch_function(cls.old);cls.words=literals(cls.old)
    def equal(self,raw,**kw):
        a=outcome(self.old,raw,**kw);b=outcome(self.new,raw,**kw)
        self.assertEqual({k:v for k,v in a.items() if k!="reads"},{k:v for k,v in b.items() if k!="reads"})
        # Eliminated pure repeated reads may disappear, but no new read or
        # reversed byte access is permitted by this scalar dispatch rewrite.
        remaining=iter(a["reads"])
        for wanted in b["reads"]:
            self.assertTrue(any(x==wanted for x in remaining),(wanted,a["reads"],b["reads"]))
        return a,b
    def test_every_original_opcode_exact_admission(self):
        from hepta.hia_opcodes import OPCODES
        self.assertEqual([x[0].decode() for x in self.words],list(OPCODES))
        for raw,call in self.words:
            with self.subTest(opcode=raw):
                a,b=self.equal(raw)
                self.assertEqual(a["result"],("return",7))
                self.assertEqual(a["effects"][-1],("admission",9,*[n.value for n in call.args[4:]]))
                self.assertLessEqual(len(b["reads"]),len(a["reads"]))
    def test_same_length_collision_and_unknown_names(self):
        rows={b"",b"callx",b"CONST",b"x"*128}
        for raw,_ in self.words:
            for at in {0,len(raw)//2,len(raw)-1}:
                value=bytearray(raw);value[at]^=1;rows.add(bytes(value))
            rows.add(raw+b"\0");rows.add(raw[:-1])
        known={x[0] for x in self.words}
        for raw in sorted(rows):
            with self.subTest(raw=raw):
                a,b=self.equal(raw);self.assertEqual(a["result"],("return",7 if raw in known else 0))
    def test_complete_refusal_kind_domain(self):
        for kind in (0,1,2,3,5,6,7,128,MASK):
            for raw in (b"const",b"int.add.wrap",b"not-an-opcode"):
                with self.subTest(kind=kind,raw=raw):
                    a,b=self.equal(raw,kind=kind);self.assertEqual(a["result"],("return",0))
                    self.assertFalse(any(x[0]=="byte" for x in b["reads"]))
    def test_zero_short_and_wrapped_record_reads(self):
        for extent in range(0,185):
            self.equal(b"const",extent=extent)
        for node in (MASK,0,1,2,(1<<63),MASK-1,((1<<64)-64)//56):
            for extent in (0,8,64,128,256,512):
                self.equal(b"const",node=node,extent=extent)
    def test_full_u64_count_and_text_pointer(self):
        for count in (0,1,4,5,6,24,25,128,1<<32,1<<63,MASK):
            for start in (0,255,256,508,511,512,MASK-2,MASK):
                self.equal(b"const",count=count,start=start,extent=512)
    def test_output_workspace_alias_preserves_writes(self):
        for raw,_ in self.words:
            self.equal(raw,alias=True)
        for raw in (b"",b"bad.op",b"const\0"):
            self.equal(raw,alias=True)
    def test_deterministic_arbitrary_text(self):
        rng=random.Random(0x0F1533C9)
        for i in range(512):
            raw=bytes(rng.randrange(256) for _ in range(rng.randrange(41)))
            self.equal(raw)
    def test_complete_original_tail_and_order(self):
        self.assertEqual(candidate.text(self.old.body[0]),candidate.text(self.new.body[0]))
        self.assertEqual([candidate.text(x) for x in self.old.body[-2:]],[candidate.text(x) for x in self.new.body[-2:]])
        self.assertEqual(len(self.words),self.witness["clauses"])
        self.assertEqual(sorted({len(x[0]) for x in self.words}),self.witness["widths"])
    def test_unreviewed_dispatch_shapes_are_rejected(self):
        bad=copy.deepcopy(self.old);bad.body[1].orelse=[ast.Return(value=ast.Constant(1))]
        with self.assertRaises(ValueError):candidate.dispatch_function(bad)
        bad=copy.deepcopy(self.old);bad.body.insert(2,copy.deepcopy(bad.body[1]))
        with self.assertRaises(ValueError):candidate.dispatch_function(bad)
        bad=copy.deepcopy(self.old);bad.body[1].test.left.args[2]=ast.Constant(25)
        with self.assertRaises(ValueError):candidate.dispatch_function(bad)
        bad=copy.deepcopy(self.old);bad.body[0].targets[0].id="opcode_start"
        with self.assertRaises(ValueError):candidate.dispatch_function(bad)
        bad=copy.deepcopy(self.old);bad.body[-1]=ast.Return(value=ast.Constant(1))
        with self.assertRaises(ValueError):candidate.dispatch_function(bad)
