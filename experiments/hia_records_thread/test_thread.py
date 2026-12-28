"""Offline route checks and control-flow tests for the optimized reader."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import tempfile
import unittest


HERE=Path(__file__).resolve().parent
FLOW=HERE.parent/"hia_records_flow"
A=runpy.run_path(str(HERE/"analyze.py"))
T=runpy.run_path(str(HERE/"thread.py"))
BIND={
    "controls.json":"2a8789e30d607ee5c87aa66e3a6880e8be41c91da7b6d15088a80d335d225420",
    "ablation.json":"4cc077d08cc2824534a97ef60c4e54c2a65995cbc2cba8dad49d0470c6d7aedb",
    "edges.json":"9762cafa67a56d759c1683bdb7459417d54bbba63f9038d09abf32b23cc0b538",
    "fast.json":"0df0b2ee5baafabcd54630c514bbc05b5c77efc28767ace5b69a611e1b91dec1",
}


def example():
    def params(*names):
        return [dict(name=name,type="bool") for name in names]

    def edge(target,*args):
        return dict(target=target,args=list(args))

    def branch(cond,t,f):
        return {"op":"branch","cond":cond,"then":t,"else":f}

    def block(key,ps,term):
        return dict(id=key,params=ps,ops=[],term=term)

    blocks=[
        block("start",params("x","y"),branch("x",edge("test","y","x"),edge("next","y","x"))),
        block("next",params("u","v"),dict(op="jump",**edge("test","v","u"))),
        block("test",params("a","b"),branch("b",edge("success","b","a"),edge("failure","a"))),
        block("success",params("p","q"),dict(op="ret",values=["q"])),
        block("failure",params("r"),dict(op="ret",values=["r"])),
    ]
    return dict(functions=[dict(entry="start",blocks=blocks)])


class Threading(unittest.TestCase):
    def test_simultaneous_substitution(self):
        source=example()
        result=T["optimize"](source)
        self.assertEqual(source,example())
        blocks={b["id"]:b["term"] for b in result["functions"][0]["blocks"]}
        self.assertNotIn("test",blocks)
        self.assertEqual(blocks["start"]["then"],dict(target="success",args=["x","y"]))
        self.assertEqual(blocks["next"]["cond"],"u")
        self.assertEqual(blocks["next"]["then"],dict(target="success",args=["u","v"]))
        self.assertEqual(blocks["next"]["else"],dict(target="failure",args=["v"]))
        self.assertEqual(result,T["optimize"](result))

    def test_keep_effects(self):
        source=example()
        source["functions"][0]["blocks"][2]["ops"]=[{"op":"buffer.store","args":["a","b"]}]
        self.assertEqual(source,T["optimize"](source))

    def test_skip_unknown_condition(self):
        source=example()
        source["functions"][0]["blocks"][0]["term"]["then"]["args"]=["x","y"]
        rewritten=T["optimize"](source)
        self.assertEqual(rewritten["functions"][0]["blocks"][0],source["functions"][0]["blocks"][0])

    def test_trials(self):
        for name,pin in BIND.items():
            A["pin"](HERE/name,pin)
        s=A["analyze"](HERE,FLOW)
        self.assertEqual(s,json.loads((HERE/"summary.json").read_bytes()))
        self.assertEqual(s["pooled"]["commands"],66240)
        self.assertEqual(s["pooled"]["workspaces"],8928)
        self.assertEqual(s["isolated"]["pooled"]["commands"],10224)

    def test_bad_evidence(self):
        meta=json.loads((HERE/"fast.json").read_bytes())
        for key in ("source","frame","route","image","configuration"):
            d=deepcopy(meta)
            if key=="source":
                d["code"]["regular.py"]="f"*64
            elif key=="frame":
                d["inventory"][9]["requests"][3][-1]="0"*64
            elif key=="route":
                d["routes"]["cpp"][1]="regular"
            elif key=="image":
                d["images"]["regular"]=d["images"]["thread"]
            elif key=="configuration":
                d["blocks"][1]["cpus"]=d["blocks"][0]["cpus"]
            with self.subTest(key=key),self.assertRaises(ValueError):
                A["validate"](d,FLOW)

    def test_skip_early_invocation(self):
        d=json.loads((HERE/"fast.json").read_bytes())
        m=json.loads((HERE/"ablation.json").read_bytes())
        f=A["N"]["instance"](FLOW)
        with tempfile.TemporaryDirectory() as temp:
            name="reader-0.csv"
            data=b"".join((HERE/name).read_bytes().splitlines(keepends=True)[i] for i in (0,2))
            (Path(temp)/name).write_bytes(data)
            m["blocks"][0]["sha256"]=A["digest"](data)
            with self.assertRaises(ValueError):
                A["isolated"](Path(temp),m,d,0,f)


if __name__=="__main__":
    unittest.main()
