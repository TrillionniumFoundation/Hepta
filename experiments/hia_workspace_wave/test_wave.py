"""Check grouped transport, capacity, schedule and retained results without subprocesses."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import runpy
from struct import pack
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"analyze.py"))
W=A["M"]["W"]
OBSERVATIONS={
    "ivy-bridge":"22b19588b1cdce2664540c8f7aff310c8c053e9c6a0eef4e84fa3159421ad4c2",
    "haswell":"cdb922abd6a84c45e0b6f80a414238c870919085351c81d4c87d8bd485ea6ec6",
}


class Protocol(unittest.TestCase):
    def test_frame(self):
        segments=[b"\x01foo",b"\x01",b"\x01bar",b"\x01\x00"]
        raw=W["joined"](segments)
        self.assertEqual(W["split"](raw),segments)
        for wrong in (raw[:34],raw+b"x",raw[:-1],pack("<Q",0)+raw[8:],
                      pack("<Q",2**64-1)+raw[8:],raw[:36]+b"\0"+raw[37:],
                      pack("<4Q",1,4,4,2)+raw[32:],b"\x01"*1048577):
            with self.assertRaises(ValueError):
                W["split"](wrong)
        for wrong in (segments[:3],segments+[b"\x01"],[b"\x01",b"",b"x",b"y"],
                      [b"\x01"]*3+[b"\x01"*1048542]):
            with self.assertRaises(ValueError):
                W["joined"](wrong)
        limit=[b"\x01"]*3+[b"\x01"*1048541]
        self.assertEqual(W["split"](W["joined"](limit)),limit)

    def test_two_rank_ranges(self):
        plan=b"the plan"
        logical=[(3,plan+pack("<Q",part)+bytes([rank]),bytes([1,rank,part]))
                 for part in range(4) for rank in range(2)]
        item=("source",b"raw",(b"workspace",plan),[(0,b"source",plan),*logical])
        frames=W["combine"](item)[3]
        self.assertEqual(len(frames),3)
        seen=[]
        def invoke(path,sha,msg):
            seen.append(msg)
            return next(v[2] for v in frames if v[1]==msg)
        send=W["transport"](invoke,"writer",logical)
        self.assertEqual(send("planner","pin",b"source"),plan)
        with self.assertRaises(ValueError):
            send("writer","pin",logical[1][1])
        for _,msg,reply in logical:
            self.assertEqual(send("writer","pin",msg),reply)
        self.assertEqual(seen,[v[1] for v in frames])
        with self.assertRaises(ValueError):
            send("writer","pin",logical[0][1])
        for bad in (logical[:-1],logical[2:]+logical[:2],logical[:3]+logical[4:]+logical[3:4]):
            with self.assertRaises(ValueError):
                W["combine"]((*item[:3],bad))


class Evidence(unittest.TestCase):
    def test_independent_hosts(self):
        left,right=[json.loads(A["pin"](HERE/host/"pairs.json",expected))
                    for host,expected in OBSERVATIONS.items()]
        self.assertNotEqual(left["cpu"],right["cpu"])
        for key in ("groups","routes","code"):
            self.assertEqual(left[key],right[key])
        a,b=[json.loads(A["pin"](HERE/host/"build.json",doc["build"]))
             for host,doc in zip(OBSERVATIONS,(left,right),strict=True)]
        for key in ("checks","code","native","writer","readers"):
            self.assertEqual(a[key],b[key])
        for lang in ("cpp","rust"):
            for key in ("flags","compiler","transcript"):
                self.assertEqual(a["previous"]["cross"][lang][key],b["previous"]["cross"][lang][key])
        same={key for key,value in a["images"].items() if b["images"][key]==value}
        hia={k for k in a["images"] if k not in ("rust","cpp") and not k.endswith(("_rust","_cpp"))}
        self.assertEqual(same,hia)
        self.assertEqual(len(hia),15)

    def test_writer_ablation(self):
        path=HERE/"ivy-bridge"
        verify=runpy.run_path(str(HERE/"ablate.py"))
        raw=A["pin"](path/"ablation.json","68e70a4ed13a2df472d443b4222edbde9ebffd772ec75dabad96c9d827ae721d")
        data=json.loads(raw)
        summary=verify["check"](data,path)
        self.assertEqual(set(summary),set(verify["ROUTES"]))
        slots,pairs=Counter(),Counter()
        for cycle,rank,pos,key in verify["order"]():
            slots[rank,key,pos]+=1
            if pos:
                pairs[rank,prev,key]+=1
            prev=key
        self.assertEqual((len(slots),len(pairs)),(64*25,64*20))
        self.assertEqual(set(slots.values()),{4})
        self.assertEqual(set(pairs.values()),{4})
        rows=data["samples"]
        for bad in (rows[:-1],rows[1:]+rows[:1],rows+rows[:1]):
            with self.assertRaises(ValueError):
                verify["check"]({**data,"samples":bad},path)
        with self.assertRaises(ValueError):
            verify["check"]({**data,"images":{**data["images"],"zeros":data["images"]["copy"]}},path)

    def test_retained(self):
        for host,expected in OBSERVATIONS.items():
            pairs=HERE/host/"pairs.json"
            A["pin"](pairs,expected)
            result=A["analyze"](pairs.parent)
            self.assertEqual(json.dumps(result,sort_keys=True,indent=2)+"\n",
                             (pairs.parent/"summary.json").read_text())
            self.assertEqual((result["pooled"]["commands"],result["pooled"]["workspaces"]),(46592,7936))
            self.assertEqual(result["writer_bytes"]["old_requests"],4*result["writer_bytes"]["new_requests"])

    def test_substitutions(self):
        path=HERE/"ivy-bridge"
        pairs=json.loads((path/"pairs.json").read_bytes())
        build=json.loads((path/"build.json").read_bytes())
        inventory,_=A["M"]["validate"](build)
        for key,value in [("twice",["rust"]),("native",{}),("writer","0"*64),("checks",{})]:
            with self.assertRaises(ValueError):
                A["M"]["validate"]({**build,key:value})
        altered=deepcopy(build)
        altered["images"]["wave_cpp"]=build["images"]["wave_rust"]
        with self.assertRaises(ValueError):
            A["M"]["validate"](altered)
        for field in range(5):
            altered=deepcopy(pairs)
            altered["groups"][0][field]=127 if field<3 else "0"*64
            with self.assertRaises(ValueError):
                A["validate"](altered,inventory)
        for key,value in [("siblings",["0-3","2"]),("groups",pairs["groups"][:-1]),("routes",{})]:
            with self.assertRaises(ValueError):
                A["validate"]({**pairs,key:value},inventory)

    def test_invalid_rows(self):
        raw=A["A"]["stream"](HERE/"ivy-bridge",0)
        header,first,second,_rest=raw.split(b"\n",3)
        counter=first.split(b",")
        counter[7]=b"-1"
        for broken in (b"invalid",header,header+b"\n"+second,header+b"\n"+b",".join(counter),
                       raw[:raw.rstrip().rindex(b"\n")],raw+first+b"\n"):
            with self.assertRaises(ValueError):
                folder=HERE/"ivy-bridge"
                inventory,_=A["M"]["validate"](json.loads((folder/"build.json").read_bytes()))
                A["read"](broken,0,inventory)


if __name__=="__main__":
    unittest.main()
