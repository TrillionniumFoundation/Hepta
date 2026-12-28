"""Offline schedule, lexical boundary and transcript checks."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import random
import runpy
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"analyze.py"))
L=A["L"]
G=runpy.run_path(str(HERE/"generate.py"))
RESULT=HERE/"result"
MASK=(1<<64)-1


def oracle(s,start,end):
    if start>=end or s[start] not in b"_abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
        return start
    at=start+1
    while at<end and s[at] in b"_abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        at+=1
        if at-start>128:
            return start
    return at


def gates():
    # Run just the emitted AST of the two fast paths, using wrapping
    # arithmetic. An unrestricted classifier supplies the slow fallback.
    tree=ast.parse("""
def compact(s,at,end,typed):
    while at<end:
        stop=name_end(s,at,end)
        last=stop
        if typed and stop<end and s[stop]==58:
            last=name_end(s,stop+1,end)
        return stop,last
""")
    G["specialize"]({"compact":tree.body[0]},"listed")
    class Wrap(ast.NodeTransformer):
        def visit_BinOp(self,node):
            self.generic_visit(node)
            return ast.BinOp(node,ast.BitAnd(),ast.Constant(MASK))

    def load(s,start):
        if not 0<=start<=len(s)-8:
            raise AssertionError("word beyond input")
        return int.from_bytes(s[start:start+8],"little")
    namespace=dict(length=len,load_word=load,name_end=oracle,byte=lambda s,p:s[p])
    code=ast.fix_missing_locations(Wrap().visit(tree))
    exec(compile(code,"<list gates>","exec"),namespace)
    return namespace["compact"]


class Boundaries(unittest.TestCase):
    def test_names(self):
        fast=gates()
        for i in range(10):
            for ch in range(256):
                src=b"v"+b"6"*i+bytes([ch])+b"7_9:v8,v37"
                for end in range(1,len(src)+1):
                    self.assertEqual(fast(src,0,end,False)[0],oracle(src,0,end))
        for i in (125,126,127,128,129):
            src=b"v"+b"9"*i+b",v3"
            self.assertEqual(fast(src,0,len(src),False)[0],oracle(src,0,len(src)))

    def test_types(self):
        fast=gates()
        for name in (b"u64",b"mutbuf",b"readbuf",b"bool",b"u32"):
            for ch in range(256):
                src=b"..v528:"+name+bytes([ch])+b"t,v8:bool"
                for end in range(7,len(src)+1):
                    self.assertEqual(fast(src,2,end,True),(6,oracle(src,7,end)))
        rng=random.Random(939981)
        for _ in range(10000):
            src=b"v"+rng.randbytes(16)
            end=rng.randint(1,len(src))
            self.assertEqual(fast(src,0,end,False)[0],oracle(src,0,end))


class Evidence(unittest.TestCase):
    def test_replay(self):
        A["pin"](RESULT/"pairs.json","2318c5c676e31ab1557be2537784a1d2fd082460f7eea02919bcde4abee3988f")
        A["pin"](RESULT/"isolated/pairs.json","baa944401e316f3d12ff682a1f7157725d1fefeeeeb22005265affe76b7affb4")
        report=A["analyze"](RESULT)
        for label,commands,workspaces in (("workspace",37376,7936),("isolated",14200,0)):
            group=report[label]["pooled"]
            self.assertEqual((group["commands"],group["workspaces"]),(commands,workspaces))
        self.assertEqual(json.dumps(report,indent=2,sort_keys=True)+"\n",(RESULT/"summary.json").read_text())

    def test_followup(self):
        A["pin"](RESULT/"followup/run.json","5b224e2eb9e107273f731201b87c185334d7e7fc6308f5934beda1e1108d6773")
        study=runpy.run_path(str(HERE/"confirm.py"))
        report=study["analyze"](RESULT)
        summary=report["pooled"]
        self.assertEqual((summary["commands"],summary["workspaces"]),(17152,3968))
        self.assertEqual(json.dumps(report,indent=2,sort_keys=True)+"\n",
                         (RESULT/"followup/summary.json").read_text())
        raw=A["S"]["stream"](RESULT/"followup",0)
        inventory,_=L["validate"](json.loads((RESULT/"build.json").read_bytes()))
        head,first,second,*_=raw.split(b"\n",3)
        with self.assertRaises(ValueError):
            study["read"](head+b"\n"+second,0,inventory)
        with self.assertRaises(ValueError):
            study["read"](raw+first+b"\n",0,inventory)

    def test_substitutions(self):
        main=json.loads((RESULT/"pairs.json").read_bytes())
        build=json.loads((RESULT/"build.json").read_bytes())
        inventory,_=L["validate"](build)
        for key in ("syntax","limits","lists","edges","vm"):
            copy=deepcopy(build)
            copy["checks"][key]["transcript"]="0"*64
            with self.assertRaises(ValueError):
                L["validate"](copy)
        for key,other in (("listed","paired"),("paren","regular"),("reader_rust","reader_cpp")):
            copy=deepcopy(build)
            copy["images"][key]=copy["images"][other]
            with self.assertRaises(ValueError):
                L["validate"](copy)
        for key in ("paren_four","listed_four","cpp_four"):
            copy=deepcopy(main)
            copy["routes"][key][3]="writer_opt"
            with self.assertRaises(ValueError):
                L["manifest"](copy,inventory)

    def test_row_order(self):
        inventory,_=L["validate"](json.loads((RESULT/"build.json").read_bytes()))
        for solo in (True,False):
            folder=RESULT/"isolated" if solo else RESULT
            raw=A["S"]["stream"](folder,1)
            head,first,second,_=raw.split(b"\n",3)
            bad=first.split(b",")
            bad[7]=b"0"
            for sample in (head+b"\n"+second,head+b"\n"+b",".join(bad),
                           raw+first+b"\n",raw[:raw.rstrip().rindex(b"\n")]):
                with self.assertRaises(ValueError):
                    A["read"](sample,1,inventory,solo)


if __name__=="__main__":
    unittest.main()
