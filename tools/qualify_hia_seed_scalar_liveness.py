"""Execute the generic scalar-spill pass with independent native seeds.

This component checks actual compiler fixed points, numeric/CFG controls,
unchanged refusal boundaries, borrowed-buffer aliases/traps, and complete SHA
states. It does not qualify the complete traced cold or installed release.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import signal
import struct
import time
import traceback

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_sha256_stream_native import NativeSha256Stream
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_cold_sha_alias import document as sha_document
from tools.generate_hia_seed_cold_endian_shift_backend import word_read_program as parent_program
from tools.hia_seed_scalar_liveness import scalar_liveness_direct_edge_program, PARENT, LAYOUT
from tools.hia_seed_direct_edges import direct_edge_program
from tools.hia_seed_composed_backend import composed_seed_program, private_edge_program
from tools.hia_seed_scalar_liveness_controls import cases
from tools.hia_native_seed_test_support import PINS
from tools.qualify_hia_seed_cold_backend import call
from tools.qualify_hia_seed_constant_access import Recorder, memory_call, expected_probe

ROOT = Path(__file__).resolve().parents[1]
SIZE = 1 << 20


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def qualify(bootstrap, output, corpus_root=None, *, original_component=False):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seeds = Recorder(ROOT, bootstrap, output / "construction")
    report = {
        "schema": "hepta.hia.scalar-liveness.component.v1",
        "scope": __doc__, "passed": False, "whole_cold_qualified": False,
        "profile": "original-liveness-direct" if original_component else "complete-composed-backend",
        "installed_release_qualified": False, "qualification_budgets_changed": False,
        "four_root_pins": PINS, "target_or_successor_compiler_used_for_B1": False,
        "original_limits": {"workspace_bytes": SIZE, "output_bytes": SIZE,
                            "registers": 2048, "functions": 128, "instructions": 16384},
        "source_pins": {}, "products": {}, "cases": 0, "traps": 0, "refusals": 0,
        "alias_controls": 0, "sha_files": 0, "sha_bytes": 0,
        "sha_state_comparisons": 0, "sha_cpu_ns": {"original": 0, "current": 0},
        "started_ns": time.time_ns(), "affinity": sorted(os.sched_getaffinity(0)),
    }
    observations = (output / "observations.jsonl").open("x", buffering=1)
    allocations = (output / "allocations.bin").open("xb")
    captured = {}

    def save():
        seeds.save()
        (output / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")

    def source(name):
        raw = (ROOT / name).read_bytes()
        captured[name] = raw
        report["source_pins"][name] = pin(raw)
        return raw

    def publish(name, raw, executable=False):
        path = output / name
        path.write_bytes(raw)
        path.chmod(0o500 if executable else 0o400)
        report["products"][name] = pin(raw)
        return path

    def image(raw):
        return NativeHiaJsonImage(raw, sha256(raw).hexdigest())

    def project(raw):
        core = seeds.invoke(seeds.output / "hia-seed-assembly", raw, "--agent-compact")
        return seeds.invoke(seeds.output / "hia-seed-projector", b'['+core+b',"f0",1]')

    def compile_wire(native, wire, *, analysis=False, rejection=False):
        returned, unchanged, emitted, workspace = call(
            native, wire, b"\xa5"*SIZE, b"\x6d"*SIZE)
        assert unchanged == wire
        if rejection:
            assert returned in (0xffffffff, 0xfffffffd) and emitted == b"\xa5"*SIZE
            return returned, emitted
        assert 0 < returned <= SIZE
        assert emitted[returned:] == b"\xa5"*(SIZE-returned)
        positions = None
        remaining = None
        bitmap = None
        if analysis:
            start = struct.unpack_from("<Q", wire, 64)[0]
            bitmap = workspace[868192:870240]
            positions = [start+64*i for i in range(16384)
                         if (bitmap[i>>3]>>(i&7))&1]
            remaining = struct.unpack_from("<Q", workspace, 1001312)[0]
        return emitted[:returned], positions, remaining, bitmap

    def record_memory(detail, before, after, status, views):
        offset = allocations.tell()
        record = struct.pack("<8Q", len(before), len(after), *views) + before + after
        allocations.write(record)
        observations.write(json.dumps({
            **detail, "status": status, "views": views, "before": pin(before),
            "after": pin(after), "raw_offset": offset, "raw_bytes": len(record),
            "complete_allocation_equal": True,
        }, separators=(",", ":"))+"\n")

    save()
    try:
        for name in (
            "tools/hia_seed_scalar_liveness.py", "tools/hia_seed_scalar_liveness_controls.py",
            "tools/qualify_hia_seed_scalar_liveness.py", "tools/hia_native_seed_test_support.py",
            "tools/qualify_hia_seed_cold_backend.py", "tools/qualify_hia_seed_constant_access.py",
            "tools/generate_hia_seed_cold_endian_shift_backend.py",
            "tools/hia_seed_composed_backend.py", "tools/hia_seed_private_literals.py",
        ):
            source(name)
        common = parent_program()
        assert sha256(common.encode()).hexdigest() == PARENT
        original = direct_edge_program(common, profile="endian-shift") if original_component else private_edge_program(common)
        current = scalar_liveness_direct_edge_program(common) if original_component else composed_seed_program(common)
        assemblies = {
            name: render_assembly(document(text, "seed_cold_endian_shift_backend")).encode()
            for name, text in (("original", original), ("current", current))
        }
        for name, raw in assemblies.items():
            publish(name+".hepta", raw)
        final_source = source("examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta")
        if not original_component:
            assert assemblies["current"] == final_source
        else:
            assert assemblies["current"] == render_assembly(document(scalar_liveness_direct_edge_program(common), "seed_cold_endian_shift_backend")).encode()
        report["current_component_source"] = pin(assemblies["current"])
        publish("current.py", current.encode())
        parent = seeds.compile(assemblies["original"], "v1")
        wire = project(assemblies["current"])
        publish("backend.wire", wire)
        b1 = seeds.invoke(seeds.output / "hia-seed-backend", wire)
        parent_image, b1_image = image(parent), image(b1)
        b2, _, _, _ = compile_wire(b1_image, wire, analysis=True)
        b2_image = image(b2)
        b3, _, _, _ = compile_wire(b2_image, wire, analysis=True)
        assert b1 != b2 and b2 == b3
        for name, raw in (("parent", parent), ("B1", b1), ("B2", b2), ("B3", b3)):
            publish(name+".flat", raw)
        report["fixedpoint"] = {"B1": pin(b1), "B2": pin(b2), "B3": pin(b3),
                               "B1_from_original_v1": True, "B2_equal_B3": True}
        save()
        print("SCALAR_LIVENESS_NATIVE_FIXEDPOINT_PASS", flush=True)

        first_wire = None
        for index, control in enumerate(cases()):
            label = control["name"]
            wire = control["wire"]
            if first_wire is None:
                first_wire = wire
            prefix = "control-"+str(index).zfill(4)
            publish(prefix+".wire", wire)
            old, _, _, _ = compile_wire(parent_image, wire)
            new, positions, remaining, bitmap = compile_wire(b1_image, wire, analysis=True)
            rebuilt, positions2, remaining2, bitmap2 = compile_wire(b2_image, wire, analysis=True)
            assert new == rebuilt and positions == positions2 and remaining == remaining2 and bitmap == bitmap2, label
            if control["expected_sites"] is not None:
                assert positions == control["expected_sites"], (label, positions, control["expected_sites"])
            if control["byte_identical_fallback"]:
                assert old == new, (label, "original complete emission")
            if control.get("work_cap_reached"):
                assert remaining == 0, label
            publish(prefix+"-original.flat", old)
            publish(prefix+"-current.flat", new)
            publish(prefix+"-bitmap.bin", bitmap)
            images = [image(flat) for flat in (old, new)]
            out, workspace = b"\xa5"*len(control["expected"]), b"\x6d"*64
            if control["trap"]:
                before = bytearray(b"\xa5"*504+bytes(8))
                before[64:64+len(control["source"])] = control["source"]
                before[320:384] = workspace
                views = (64,192,320,len(control["source"]),len(out),len(workspace))
                results = [memory_call(native, bytes(before), views) for native in images]
                assert results[0] == results[1], label
                status, after = results[0]
                assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGILL, label
                assert after == bytes(before), (label, "trap preserves complete allocation")
                record_memory({"group":"scalar-trap","name":label}, bytes(before), after, status, views)
                report["traps"] += 1
            else:
                results = [call(native, control["source"], out, workspace) for native in images]
                expected = (control["return"],control["source"],control["expected"],workspace)
                assert results[0] == results[1] == expected, (label, results, expected)
                observations.write(json.dumps({
                    "group":"numeric-cfg","name":label,"wire":pin(wire),
                    "original":pin(old),"current":pin(new),"eligible_sites":positions,
                    "work_remaining":remaining,"result":control["return"],
                    "expected_output":pin(control["expected"]),
                    "whole_buffers_and_guards_equal":True,
                    "B1_B2_complete_emission_equal":True,
                }, separators=(",", ":"))+"\n")
            for native in images:
                native._mapping.close()
            report["cases"] += 1
            if index % 100 == 0:
                save()
                print("SCALAR_LIVENESS_CONTROLS_PASS", index+1, flush=True)

        start = struct.unpack_from("<Q", first_wire, 64)[0]
        mutations = [
            ("short-header", first_wire[:79]), ("truncated-wire", first_wire[:-1]),
        ]
        for name, at, value in (
            ("bad-magic",0,0), ("register-bound",8,2049), ("empty-bounce",16,0),
            ("function-alignment",64,start+1), ("unknown-opcode",start,39),
            ("destination-bound",start+8,12), ("unused-input-bound",start+3*64+32,12),
            ("signed-type",start+3*64+56,5),
        ):
            raw=bytearray(first_wire);struct.pack_into("<Q",raw,at,value)
            mutations.append((name,bytes(raw)))
        for name, raw in mutations:
            publish("refusal-"+name+".wire",raw)
            before=compile_wire(parent_image,raw,rejection=True)
            after=compile_wire(b1_image,raw,rejection=True)
            assert before==after,name
            report["refusals"]+=1
        save()
        print("SCALAR_LIVENESS_REFUSALS_PASS",report["refusals"],flush=True)

        probe = """def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    a = word_load(s,7)
    word_store(w,5,a)
    b = word_load_be(w,5)
    word_store(o,3,b)
    store(w,2,byte(o,3))
    return byte(w,2)
"""
        probe_hia=render_assembly(sha_document(probe,"scalar_liveness_alias_probe")).encode()
        publish("alias-probe.hepta",probe_hia)
        wire=project(probe_hia)
        probe_flats=[compile_wire(native,wire)[0]for native in (parent_image,b1_image)]
        probe_images=[image(flat)for flat in probe_flats]
        for name,flat in zip(("original","current"),probe_flats):
            publish("alias-probe-"+name+".flat",flat)
        rng=random.Random(0xC0A57A17)
        controls=[]
        for layout in ((64,192,320),(64,64,64),(64,68,67),(64,320,64),(320,64,68)):
            for view in range(3):
                for extent in range(25):
                    sizes=[24,24,24];sizes[view]=extent
                    controls.append((*layout,*sizes))
        for _ in range(64):
            controls.append((*[rng.randrange(32,400)for _ in range(3)],*[rng.randrange(25)for _ in range(3)]))
        assert len(controls)==439
        for index,views in enumerate(controls):
            before=rng.randbytes(504)+bytes(8)
            expected,trap=expected_probe(before,views,True)
            results=[memory_call(native,before,views)for native in probe_images]
            assert results[0]==results[1],("alias",index)
            status,after=results[0]
            if trap:
                assert os.WIFSIGNALED(status)and os.WTERMSIG(status)==signal.SIGILL
            else:
                assert status==0
            assert after==expected,("alias",index,"independent complete allocation")
            record_memory({"group":"alias","index":index,"expected_trap":trap},before,after,status,views)
            report["alias_controls"]+=1
        for native in probe_images:native._mapping.close()
        save()
        print("SCALAR_LIVENESS_ALIAS_PASS",report["alias_controls"],flush=True)

        fallback=seeds.compile(source("examples/hia_bootstrap/cold_sha256_stream.hepta"),"word")
        packer=seeds.compile(source("examples/hia_bootstrap/cold_sha256_alias_packer.hepta"),"word")
        packer=seeds.invoke(seeds.profiles["seed-packer"],b"HIAFLT01"+struct.pack("<Q",len(packer))+packer)
        packer_path=publish("sha-packer",packer,True)
        wire=project(source("examples/hia_bootstrap/cold_sha256_nonalias.hepta"))
        sha_images={};prefixes={}
        for name,native in (("original",parent_image),("current",b1_image)):
            fast=compile_wire(native,wire)[0]
            packed=seeds.invoke(packer_path,b"HIASHA01"+struct.pack("<2Q",len(fallback),len(fast))+fallback+fast)
            publish("sha-"+name+"-fast.flat",fast);publish("sha-"+name+".flat",packed)
            prefixes[name]=packed[:-len(fast)]
            sha_images[name]=NativeSha256Stream(packed,sha256(packed).hexdigest())
        assert prefixes["original"]==prefixes["current"] and prefixes["original"].endswith(fallback)
        report["alias_dispatch_and_complete_fallback_byte_identical"]=True
        if corpus_root is None:
            corpus_root=ROOT
            corpus={"examples/hia_bootstrap/cold_sha256_nonalias.hepta":sha256(source("examples/hia_bootstrap/cold_sha256_nonalias.hepta")).hexdigest()}
        else:
            corpus_root=Path(corpus_root).resolve()
            authority=(corpus_root/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
            report["corpus_support"]=pin(authority)
            corpus=json.loads(authority)["source_identity"]["files"]
            assert isinstance(corpus,dict)and corpus
        for index,(name,expected_digest)in enumerate(sorted(corpus.items())):
            relative=Path(name)
            assert not relative.is_absolute()and".."not in relative.parts
            raw=(corpus_root/relative).read_bytes()
            assert sha256(raw).hexdigest()==expected_digest,name
            states={key:ctypes.create_string_buffer(1184)for key in sha_images}
            outputs={key:ctypes.create_string_buffer(32)for key in sha_images}
            timing={key:0 for key in sha_images}
            order=("original","current")if index%2==0 else("current","original")
            def invoke(packet,expected):
                packet_buffer=ctypes.create_string_buffer(packet,len(packet));seen=[]
                for key in order:
                    began=time.thread_time_ns()
                    returned=sha_images[key]._entry(packet_buffer,len(packet),outputs[key],32,states[key],1184)
                    timing[key]+=time.thread_time_ns()-began
                    assert returned==expected,(name,key,returned,expected)
                    seen.append((returned,outputs[key].raw,states[key].raw))
                assert seen[0]==seen[1],(name,"all 148 state words and output")
                report["sha_state_comparisons"]+=1
            invoke(b"\0",0)
            for offset in range(0,len(raw),65536):
                invoke(b"\1"+raw[offset:offset+65536],0)
            invoke(b"\2",32)
            assert outputs["current"].raw==sha256(raw).digest(),name
            for key in timing:report["sha_cpu_ns"][key]+=timing[key]
            report["sha_files"]+=1;report["sha_bytes"]+=len(raw)
            observations.write(json.dumps({"group":"sha","path":name,"source":pin(raw),
                "cpu_ns":timing,"full_state_output_return_equal":True},separators=(",",":"))+"\n")
            if index%100==0:
                save();print("SCALAR_LIVENESS_SHA_PASS",index+1,flush=True)
        for name,raw in captured.items():assert(ROOT/name).read_bytes()==raw,name
        report["passed"]=True
    except BaseException:
        report["error"]=traceback.format_exc()
        raise
    finally:
        observations.close();allocations.close()
        report["observations"]=pin((output/"observations.jsonl").read_bytes())
        report["allocations"]=pin((output/"allocations.bin").read_bytes())
        report["finished_ns"]=time.time_ns()
        save()
    print("SCALAR_LIVENESS_COMPONENT_PASS",report["cases"],report["alias_controls"],
          report["sha_files"],report["sha_cpu_ns"],flush=True)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--corpus-root",type=Path)
    parser.add_argument("--original-component",action="store_true")
    args=parser.parse_args()
    qualify(args.bootstrap,args.output,args.corpus_root,original_component=args.original_component)
