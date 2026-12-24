"""Detached, finite source-only ISA metadata for two pinned experiment objects.

Never discovers or selects a current device, calls a loader, alters ordinary
build/Agent profiles, accepts a machine plan, or grants execution authority.
The exact reviewed per-word feature table is deliberately not a generic ISA
decoder. It has no catch-all for unknown instructions or target profiles.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf

SCHEMA="hepta.hia.experimental.arm64-source-feature-descriptor.v1"
TARGET="aarch64-unknown-linux-gnu"
NAMESPACE="linux-aarch64-auxv-hwcap"
ABI="raw-u64 X0/X1 packed scalar arguments, raw-u64 X0 result; no vector public ABI"
U32="hepta.hia.experimental.arm64.packed-dot2u32-modulo.v1"
U8="hepta.hia.experimental.arm64.packed-dot8u8-exact-dotprod.v1"
FEATURES=(("FP",1),("ASIMD",2),("ASIMDDP",1<<20))
# The label/feature pairs are exact reviewed words from the independently
# supplied-byte proofs, classified here independently of producer metadata.
WORD_FEATURES={
    0x9e670000:("FP",),0x9e670021:("FP",),
    0x9e670001:("FP",),0x9e670022:("FP",),
    0x2ea1c000:("ASIMD",),0x5ef1b800:("ASIMD",),
    0x4f000400:("ASIMD",),0x6e829420:("ASIMD","ASIMDDP"),
    0x6eb03800:("ASIMD",),0x9e660000:("FP",),0xd65f03c0:(),
}
QEMU="73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
PINS={
 U32:{"name":"dot2u32","packet":"HNDOT201",
      "commit":"5c383c2ad8de21ff7206763fbfd8d9df76a603a0","tree":"a1f689e660a7671e3005ad7ef8ac0faf682ccc04",
      "source":"c015b25e7811d0acc7ccfa8e6a4483f3654a5904a4b6e1d0cf6fc4a660b27015",
      "core":"5fe87e87a37638cd31f4f28d08437010e97bb4cc9db89fdef85c0b43aa6a29e2",
      "object":"989f65fe1b1bf493ef86ed5e52428a09833e048ab5e236e2f625b3c11d8d5bc4",
      "text":"5b8b09ddde351171984a100eb51bf1fcc6eb97a332e1f2c419ed6d310cf989e6",
      "generation":"f34b872a0e0ecd2dda55247ef2df60e532aa47f8ba8ffcd1235fdd9a88327b77",
      "execution":"5b4482f64ce90ff8bb320cc73f64bc05a0a8891772113c4170a862064d003003",
      "negative":"2b97b046bde03f4202e0f4f9d2008fe020dd1b244a4c4ef3931d7a9362abf51b",
      "readback":"3afae52d5c3d40ebaf0845fb868e9a04d24d610384941049d556362a7c847545",
      "execution_source":"d9cbc5d81b4f90dc2102a52eff34cc10717e822266db5a68148917c9d85a15e6",
      "checker_source":"68084344049c7b9b554bf626b192c0bf3bd05f17a14544b7ca8b8653a1e67f5d",
      "linked_elf":"94bc3b6bc2d5e4d261f5df82e75c7d795d3994c9ba2a276d04a6a9cf5312ff50",
      "words":(0x9e670000,0x9e670021,0x2ea1c000,0x5ef1b800,0x9e660000,0xd65f03c0),
      "proved":46,"required_mask":3},
 U8:{"name":"dot8u8","packet":"HNDOT801",
      "commit":"f03ce58987f06efa9fe9ba748253fd5ef1d19ad1","tree":"23ecead984c48a41c90144b5f6e2fbeedc4324bc",
      "source":"dad8b881928e2cdc6912278e08bd9b2861ae87da9fa98242f09ba17af9ccab79",
      "core":"1c915c76595609271645bda381cfd574664307d5b082e751e3f841d6c5ae99b6",
      "object":"9fb8dbe670d2de052d84ff7dad3e830b45fb7e5dcccca53ffa63be000a76c6fa",
      "text":"3322480ff226a2dfdb7facd880bc0c93b04d7c50b4ba13a72d248459180d28c2",
      "generation":"e558435b555ddd1bfff69d6df663343c1271fb9915ef04b9201a352a9d8e6fab",
      "execution":"8b30f88b0888f021e74dd56cbff98ba13832f7df3c71e126f3fa8f0f5a38e743",
      "negative":"4c150bfbfc022584e408ac7d3f843dc4a27404ecb6197594c3c627dfb752dec8",
      "readback":"a09abb1ec73f388e84039b2e1e9365b06373117f870cf8556b8a51c8a88593ef",
      "execution_source":"0fe763f8db645404b4b841acf6b35830d54acea376c5d4826c8358df863df04d",
      "checker_source":"009c7400ac666d00d151b1440abe6dd0f0266fb68d206346019eda602b23ab7e",
      "linked_elf":"60770ccf1c640b17d0d5308b225e2b2c764af61410d1395c79d326d77b080f95",
      "feature_refusal":"c592a21be6117c41dfddc97cc455362c69be434fb01ca3f34957641b1c77f6ce",
      "feature_gate_source":"ce4902f4457b7a75bcd8da9a9db1f7cfe99981f318356048e675377313c8d4ee",
      "official_feature_header":"30bf5e8db4af18d4f8bda6032ff767378423e6fa79cae8ed2dbacb6143c86638",
      "words":(0x9e670001,0x9e670022,0x4f000400,0x6e829420,0x6eb03800,0x9e660000,0xd65f03c0),
      "proved":59,"required_mask":0x100003},
}

class DescriptorRejected(ValueError):
    pass

def need(condition, message):
    if not condition:
        raise DescriptorRejected("E_HIA_EXPERIMENTAL_FEATURE_DESCRIPTOR: "+message)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def digest(raw):
    return sha256(raw).hexdigest()

def _profile(profile,target):
    need(type(target) is str and target==TARGET,"explicit exact Linux AArch64 target required; no aliases or fallback")
    need(type(profile) is str and profile in PINS,"unknown experimental profile")
    return PINS[profile]

def classify_text(profile,target,text):
    """Finite complete instruction sequence classification, not admission."""
    pin=_profile(profile,target)
    need(type(text) is bytes and len(text)==4*len(pin["words"]),"exact complete text geometry")
    words=struct.unpack("<"+"I"*len(pin["words"]),text)
    need(words==pin["words"] and digest(text)==pin["text"],"unknown, changed or cross-profile supplied instruction bytes")
    required=frozenset(f for w in words for f in WORD_FEATURES[w])
    mask=sum(bit for f,bit in FEATURES if f in required)
    need(mask==pin["required_mask"],"independent reviewed feature classification disagrees with pinned requirement")
    return {"namespace":NAMESPACE,"features":[f for f,_ in FEATURES if f in required],
            "required_mask":mask,"classifier":"exact independently reviewed complete instruction sequence",
            "generic_instruction_decoder":False}

def _read(path,expected):
    need(path.is_file() and not path.is_symlink(),"pinned ordinary evidence file required")
    raw=path.read_bytes()
    need(len(raw)<=1<<20 and digest(raw)==expected,"pinned evidence bytes differ: "+path.name)
    return raw

def _json(path,expected):
    return json.loads(_read(path,expected))

def _gate(g):
    wanted={"Max address space":"268435456","Max core file size":"0","Max cpu time":"10",
            "Max file size":"16777216","Max open files":"32","Max stack size":"8388608"}
    need(g["actual_exit"]==0 and g["actual_guest_ready"] is True and g["released"] is True and
         g["stderr_sha256"]==digest(b"") and set(g["actual_host_limits"])==set(wanted) and
         all(g["actual_host_limits"][k]=={"exact":True,"soft":v,"hard":v} for k,v in wanted.items()),
         "historical target numeric gate receipt differs")

def _object(pin,raw):
    need(digest(raw)==pin["object"] and len(raw)==720,"exact pinned actual object required")
    e=Elf(raw,1)
    # Exact ELF64 LE ET_REL header/sections do not themselves encode dotprod.
    h=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    need(h[1:3]==(1,183) and h[7]==0 and h[0][4:8]==b"\x02\x01\x01\x00",
         "exact ELF64 little-endian AArch64 relocatable header")
    name="hia_neon_"+pin["name"]
    need(set(e.defs)=={name} and [x[1] for x in e.sections]==[0,1,4,2,3,3,1]
         and e.by_name[".rela.text"][1][5:10]==(0,3,1,8,24)
         and e.relocs(".rela.text",e.symbols)=={},"complete exact symbol/section/relocation inventory")
    return e.body(name)

def _observed(mask):
    need(type(mask) is int and 0<=mask<1<<64,"bounded actual guest HWCAP word")
    return {"namespace":NAMESPACE,"raw_mask":mask,"recognized_present_features":[f for f,b in FEATURES if mask&b],
            "recognized_absent_features":[f for f,b in FEATURES if not mask&b],
            "uninterpreted_mask_bits":mask&~sum(b for _,b in FEATURES),
            "scope":"historical emulated guest only","physical_hardware_observed":False}

def query(profile,target):
    """Return exact detached diagnostic metadata; never an admission token."""
    pin=_profile(profile,target)
    name="hia_neon_"+pin["name"]
    d=HERE.parent/("hia_arm64_authored_neon_"+pin["name"]+"_20261224")
    ev=d/"evidence"
    source=_read(d/(name+".hepta"),pin["source"])
    obj=_read(ev/"actual-generated"/(name+".o"),pin["object"])
    text=_object(pin,obj)
    required=classify_text(profile,target,text)
    gen=_json(ev/"actual-generation.json",pin["generation"])
    ex=_json(ev/"actual-execution.json",pin["execution"])
    neg=_json(ev/"actual-negative-controls.json",pin["negative"])
    readback=_json(ev/"independent-readback.json",pin["readback"])
    check_source=_read(d/"prove.py",pin["checker_source"])
    exec_source=_read(d/"execute.py",pin["execution_source"])
    # The actual tool identity was a prelaunch pin in the exact historical
    # execution source, not dynamically queried from this computer.
    module=ast.parse(exec_source)
    qemu=[ast.literal_eval(n.value)["qemu-aarch64"] for n in module.body
          if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="PIN" for x in n.targets)]
    need(qemu==[QEMU],"exact historical QEMU pin missing")
    row=gen["actual_row"];proof=row["actual_proof"];obs=ex["actual_observation"]
    need(row["fixture"]==name and row["actual_source_sha256"]==digest(source)==pin["source"] and
         row["core_sha256"]==proof["core_sha256"]==pin["core"] and
         row["actual_object_sha256"]==ex["actual_object_sha256"]==digest(obj) and
         row["actual_text_sha256"]==proof["actual_text_sha256"]==ex["actual_text_sha256"]==digest(text) and
         proof["actual_complete_opcode_words"]==[hex(w) for w in pin["words"]] and
         proof["actual_total_UNSAT"]==readback["actual_direct_UNSAT_readback"]==pin["proved"] and
         proof["actual_full_128bit_widened_vector_model"] is True and
         ex["actual_linked_elf_sha256"]==readback["actual_target_elf_sha256"]==pin["linked_elf"] and
         ex["actual_generation_summary_sha256"]==readback["actual_generation_summary_sha256"]==pin["generation"] and
         ex["actual_negative_summary_sha256"]==pin["negative"] and
         readback["actual_execution_summary_sha256"]==pin["execution"] and
         ex["actual_original_object_link_loaded_equal"] is True and
         obs["actual_total_target_calls"]==readback["actual_target_calls_readback"]==480 and
         obs["actual_FP_mode_calls"]==readback["actual_FP_mode_calls_readback"]==384 and
         gen["actual_helper_calls"]==readback["actual_helpers_readback"]==13 and
         readback["actual_no_write_readback"]==11 and
         neg["all_three_SAT"] is True and neg["executed"] is False and
         gen["physical_arm64"] is ex["physical_arm64"] is readback["physical_arm64"] is False,
         "historical source/object/proof/observation binding differs")
    _gate(ex["actual_gate"])
    observation={"execution_environment":"historical Linux AArch64 QEMU user-mode",
        "qemu_binary_sha256_from_pinned_execution_source":qemu[0],"cpu_model":"max",
        "feature_measurement":None,"successful_actual_calls":480,"FP_mode_observations":384,
        "whole_RX_before_after_records":readback["actual_whole_RX_ranges_readback"],
        "observed_target_is_physical":False,"actual_current_target_probe":False,
        "feature_gate_refusal":None,"historical_receipt_sha256":pin["execution"]}
    if profile==U8:
        need(proof["explicit_required_guest_hwcap_mask"]==gen["requires_explicit_guest_hwcap_mask"]==
             obs["actual_feature_required_mask"]==required["required_mask"] and
             ex["official_feature_header_sha256"]==pin["official_feature_header"] and
             digest(_read(d/"dotprod_gate.c",pin["feature_gate_source"]))==ex["actual_feature_gate_source_sha256"],
             "exact dotprod declared/decoded feature mask and gate source binding differs")
        present=_observed(obs["actual_guest_hwcap"]);ref=ex["actual_feature_refusal"];absent=_observed(ref["actual_guest_hwcap"])
        _gate(ref["actual_gate"])
        transcript=_read(ev/"actual-feature-refusal.stdout",pin["feature_refusal"])
        need(present["raw_mask"]==readback["actual_feature_admitted_hwcap_readback"]==4026531835 and
             present["raw_mask"]&required["required_mask"]==required["required_mask"] and
             absent["raw_mask"]==readback["actual_feature_refusal_hwcap_readback"]==2299 and
             absent["raw_mask"]&required["required_mask"]!=required["required_mask"] and
             ref["cpu"]=="cortex-a53" and ref["actual_target_calls"]==0 and
             ref["actual_gate"]["stdout_sha256"]==digest(transcript)==readback["actual_feature_refusal_stdout_sha256"] and
             transcript==b"ORIGINAL_RESOURCE_GATES_READY\ndotprod_hwcap 00000000000008fb\ndotprod_feature_refused zero_target_calls\n",
             "historical feature-positive/refusal observation binding differs")
        observation["feature_measurement"]=present
        observation["feature_gate_refusal"]={"cpu_model":"cortex-a53","feature_measurement":absent,
            "actual_target_calls":0,"actual_stdout_sha256":digest(transcript),
            "same_historical_elf":pin["linked_elf"]}
    else:
        # A successful run under CPU max is not a measured guest feature mask.
        need("actual_guest_hwcap" not in obs and "actual_feature_refusal" not in ex,
             "unexpected feature claim in exact baseline observation")
    return {"schema":SCHEMA,"profile":profile,"source_packet_profile":pin["packet"],
        "target":TARGET,"isa":"AArch64","os":"Linux","abi":ABI,
        "object_format":"ELF64 little-endian ET_REL, machine183, e_flags0",
        "required_isa_features":required,"historical_observed_target_features":observation,
        "exact_source_evidence":{"commit":pin["commit"],"tree":pin["tree"],"source_sha256":digest(source),
            "core_sha256":pin["core"],"object_sha256":digest(obj),"complete_text_sha256":digest(text),
            "complete_opcode_words":[hex(w) for w in pin["words"]],"generation_sha256":pin["generation"],
            "execution_sha256":pin["execution"],"negative_sha256":pin["negative"],
            "independent_readback_sha256":pin["readback"],"checker_source_sha256":digest(check_source),
            "execution_source_sha256":digest(exec_source),"linked_elf_sha256":pin["linked_elf"],
            "proof_all_input_unsat_obligations":pin["proved"],"proof_scope":"exact complete supplied object and ordinary finite scalar source"},
        "current_execution_authority":False,"ordinary_build_selector_available":False,
        "runtime_dispatch_registered":False,"installed_profile":False,"physical_hardware_observed":False,
        "target_inferred_from_ELF_header":False,"ordinary_registry_projection_changed":False,
        "default_selected":False,"automatic_fallback":False}

def check_descriptor(profile,target,supplied):
    """Check exact detached metadata equality; return no execution token."""
    need(type(supplied) is bytes and 0<len(supplied)<=1<<20,"bounded exact immutable descriptor bytes required")
    expected=canonical(query(profile,target))
    need(supplied==expected,"descriptor is not the exact pinned detached query result")
    return {"metadata_exact":True,"execution_authority_granted":False}

def inventory():
    return {"schema":SCHEMA,"experimental_only":True,"ordinary_registry_projection_changed":False,
            "profiles":[query(p,TARGET) for p in (U32,U8)],"execution_authority_granted":False}
