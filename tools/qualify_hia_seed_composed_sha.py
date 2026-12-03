"""Compare rolling SHA emitted by the private/edge and complete HIA backends.

The accepted component supplies independently constructed compiler images.
Both SHA bodies are freshly projected from the same complete rolling source,
then emitted by those images. Every original native input is hashed; after
each streaming call all state, output, and return bytes must agree. This is
a component differential and does not grant whole-cold qualification.
"""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import struct
import time

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_sha256_stream_native import NativeSha256Stream
from tools.qualify_hia_seed_cold_backend import call
from tools.qualify_hia_seed_constant_access import Recorder

ROOT = Path(__file__).resolve().parents[1]


def pin(raw):
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())


def qualify(bootstrap, component, output):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    component_raw = (component / "qualification.json").read_bytes()
    report = json.loads(component_raw)
    assert report["profile"] == "complete-composed-backend"
    assert report["passed"] and report["cases"] == 921
    assert report["alias_controls"] == 439 and report["refusals"] == 10
    assert report["fixedpoint"]["B2_equal_B3"] is True
    source = "examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta"
    assert pin((ROOT/source).read_bytes()) == report["source_pins"][source]
    assert report["current_component_source"] == pin((ROOT/source).read_bytes())
    seeds = Recorder(ROOT, bootstrap, output/"construction")
    products = {}
    def image(name):
        raw = (component/name).read_bytes()
        assert pin(raw) == report["products"][name]
        products[name] = pin(raw)
        return NativeHiaJsonImage(raw, sha256(raw).hexdigest())
    original, current, rebuilt = (image(name) for name in ("parent.flat", "B1.flat", "B2.flat"))
    name = "examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta"
    raw = (ROOT/name).read_bytes()
    core = seeds.invoke(seeds.output/"hia-seed-assembly", raw, "--agent-compact")
    wire = seeds.invoke(seeds.output/"hia-seed-projector", b'['+core+b',"f0",1]')
    (output/"rolling.wire").write_bytes(wire)
    fallback = seeds.compile((ROOT/"examples/hia_bootstrap/cold_sha256_stream.hepta").read_bytes(), "word")
    packer = component/"sha-packer"
    assert pin(packer.read_bytes()) == report["products"]["sha-packer"]
    streams = {}; prefixes = {}; fasts = {}
    for label, backend in (("original", original), ("current", current), ("rebuilt", rebuilt)):
        returned, unchanged, emitted, work = call(backend, wire, b"\xa5"*(1<<20), b"\x6d"*(1<<20))
        assert unchanged == wire and 0 < returned <= (1<<20)
        assert emitted[returned:] == b"\xa5"*((1<<20)-returned)
        fast = emitted[:returned]; fasts[label] = fast
        packed = seeds.invoke(packer, b"HIASHA01"+struct.pack("<2Q",len(fallback),len(fast))+fallback+fast)
        (output/(label+".flat")).write_bytes(packed)
        products[label+".flat"] = pin(packed)
        prefixes[label] = packed[:-len(fast)]
        streams[label] = NativeSha256Stream(packed, sha256(packed).hexdigest())
    assert fasts["current"] == fasts["rebuilt"]
    assert prefixes["original"] == prefixes["current"] == prefixes["rebuilt"]
    assert prefixes["original"].endswith(fallback)
    support = ROOT/"docs/HIA_SELFHOST_CORE_SUPPORT.json"
    support_raw = support.read_bytes()
    corpus = dict(json.loads(support_raw)["source_identity"]["files"])
    assert support.relative_to(ROOT).as_posix() not in corpus
    corpus[support.relative_to(ROOT).as_posix()] = sha256(support_raw).hexdigest()
    rows = []; comparisons = 0; cpu = {key:0 for key in streams}
    for index, (path, expected) in enumerate(sorted(corpus.items())):
        relative = Path(path)
        assert not relative.is_absolute() and ".." not in relative.parts
        data = (ROOT/relative).read_bytes()
        assert sha256(data).hexdigest() == expected
        states = {key:ctypes.create_string_buffer(1184) for key in streams}
        outputs = {key:ctypes.create_string_buffer(32) for key in streams}
        order = ("original","current","rebuilt") if index%2 == 0 else ("rebuilt","current","original")
        packets = [(b"\0",0)] + [(b"\1"+data[at:at+65536],0) for at in range(0,len(data),65536)] + [(b"\2",32)]
        for packet, status in packets:
            source_buffer = ctypes.create_string_buffer(packet,len(packet)); seen=[]
            for key in order:
                began=time.thread_time_ns()
                actual=streams[key]._entry(source_buffer,len(packet),outputs[key],32,states[key],1184)
                cpu[key]+=time.thread_time_ns()-began
                assert actual==status,(path,key,actual,status)
                seen.append((actual,outputs[key].raw,states[key].raw))
            assert seen[0]==seen[1]==seen[2],path
            comparisons += 1
        assert outputs["current"].raw == sha256(data).digest(),path
        rows.append(dict(path=path,**pin(data)))
        if index%200 == 0: print("COMPOSED_ROLLING_SHA",index+1,flush=True)
    assert support.read_bytes()==support_raw and (ROOT/name).read_bytes()==raw
    for row in rows: assert pin((ROOT/row["path"]).read_bytes()) == {k:row[k] for k in ("bytes","sha256")}
    assert (component / "qualification.json").read_bytes() == component_raw
    seeds.save()
    result = dict(schema="hepta.hia.composed-rolling-sha.v1",passed=True,
      native_inputs=rows,files=len(rows),bytes=sum(row["bytes"] for row in rows),
      comparisons=comparisons,cpu_ns=cpu,products=products,
      rolling_source=pin(raw),support=pin(support_raw),
      component_receipt=pin(component_raw), component_profile=report["profile"],
      current_rebuilt_emission_equal=True,whole_cold_qualified=False)
    (output/"qualification.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("native_inputs","products")}),flush=True)
    return result


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap",type=Path,required=True)
    parser.add_argument("--component",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    qualify(args.bootstrap,args.component,args.output)
