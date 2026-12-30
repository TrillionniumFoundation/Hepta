# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Use the packaging protocols of hia_continuation_entries with ARM64 object data."""
import json
from struct import pack,unpack_from
import sys
from pathlib import Path

IDS = (165,204,225,229,240,248,260,300,301,324,326,353,354,441,449,463,465,466,469,472,477)

PROFILE={
    'core_pair_bridge':((b'PF','native_filter_packer'),),
    'workspace_bridge':((b'PM','native_filter_packer'),),
    'agent_stdio_build':((b'P','agent_stdio_packer'),),
    'publication_build':((b'P','artifact_publication_packer'),),
    'core_json_build':((b'P','core_json_cli_packer'),),
    'filter_build':((b'PS','native_filter_packer'),(b'PJ','agent_snapshot_json_packer')),
    'controller_tools_build':((b'P','native_observer_packer'),),
    'source_build_bootstrap':((b'P','source_build_packer'),),
}
MANIFEST={
    'backend_build':(65,'core_lowering_pool','core_lowering_pool','core-lowering-unit',1),
    'machine_build':(1,'machine_state','machine-state','machine-state',1),
    'worker_build':(129,'worker_report','worker-report','worker-report',1),
    'runtime_manifest':(69,'machine_encoding','machine-encoding','machine-encoding',2),
    'core_pair_build':(112,'core_patch','core-patch-patch','core-patch',1),
}
SPECIAL=('source_envelope','installed_release_build','candidate_build','continuation_build','composite_build',
         'store_cost_build','leaf_build','source_build_policy')

TINY = b"""hia-asm.v1 hepta.hia.program.v8 fixture
fn size(src:readbuf,out:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,out:mutbuf,tmp:mutbuf)
  n:usize = buffer.len(src)
  r:u32 = int.cast(n) {"mode":"wrap"}
  ret(r)
end
"""


def q(*values):
    return pack("<"+"Q"*len(values),*values)


def bundle(*members):
    data = b"HIAREL01"+q(len(members),0)
    for title,content in members:
        data += q(len(title),256,len(content))+title+content
    return data


def pretty(doc):
    return (json.dumps(doc,sort_keys=True,indent=2)+"\n").encode()


def check(value,details):
    if not value:
        raise ValueError(details)


class Build:
    def __init__(self,t,native):
        self.t = t
        self.c = t.c
        self.target = native.TARGETS[0].encode()+b"\n"
        table = map(json.loads,t.c.pin(t.root/"experiments/hia_arm64_runtime_targets/hepta.jsonl",native.TREE).splitlines())
        self.rows = {Path(r["path"]).stem:r for r in table if r["path"].startswith("examples/hia_bootstrap/")}
        self.compiler = native.DIRECT

    def raw(self,stem):
        row = self.rows[stem]
        return self.c.pin(self.t.root/row["path"],row["source"])

    def image(self,stem):
        return self.rows[stem]["objects"][0]

    def trials(self,name):
        from hepta.hia_agent_assembly import assemble_program
        raw = self.raw
        if name in PROFILE:
            for prefix,module in PROFILE[name]:
                source = raw(module)
                check(source.splitlines()[0] == b"hia-asm.v1 hepta.hia.program.v8 "+module.encode(),"module")
                expected = source.replace(b" "+module.encode()+b"\n",b" selfhost_exec\n",1)
                yield "entry-name-"+module,prefix+source,expected
        elif name in MANIFEST:
            op,module,path,protocol,version = MANIFEST[name]
            image = self.image(module)
            source = self.c.digest(raw(module))
            request = bytes([op])+bytes.fromhex(self.compiler+image+source)
            expected = dict(schema=f"hepta.hia.{protocol}-native.v{version}",image_path=path+".image.bin",
                            compiler_sha256=self.compiler,image_sha256=image,source_sha256=source)
            yield "identity-"+module,request,pretty(expected)
        elif name == "source_envelope":
            src = raw("machine_encoding")
            yield "encoder-source",b"E"+q(len(src))+src,bundle((b"machine_encoding.hepta",src))
        elif name in ("installed_release_build","candidate_build","leaf_build"):
            op,module = {"installed_release_build":(b"W","installed_release_ledger"),
                         "candidate_build":(b"W\x01","agent_journal"),
                         "leaf_build":(b"P\x01","scalar_leaf_native")}[name]
            src = TINY.replace(b" fixture\n",b" "+module.encode()+b"\n",1)
            assemble_program(src)
            expected = (TINY.replace(b" fixture\n",b" selfhost_exec\n",1) if name == "leaf_build"
                        else bundle(((module+".hepta").encode(),src)))
            yield "short-"+module,op+src,expected
        elif name == "continuation_build":
            mod = self.t.root/"experiments/hia_meaningful_entries"
            self.c.pin(mod/"units.py","7ee4c1084cac853e164d613bbd66ed80b494150f0535c8ac649e2fbdcecb0b59")
            sys.path.insert(0,str(mod))
            from units import ABI
            families = ("execution_observation","core_lowering","core_emitter","byte_wrapper","machine_object")
            for opcode,family in enumerate(families,1):
                path = self.t.root/("docs/HIA_"+family.upper()+"_ABI.json")
                abi = json.loads(self.c.pin(path,ABI[family]))
                modes = sorted(abi["modes"].values(),key=lambda m:m["number"])
                table = b"".join(q(m["number"],m["arity"]) for m in modes)
                names = ("continuation_policy",family+"_pool",*abi["units"])
                sizes = [self.rows[n]["sizes"][0] for n in names]
                header = q(sizes[0],len(abi["units"]),abi["workspace_bytes"],abi["output_bytes"],
                           abi["pool_bytes"],abi["literal_count"],len(modes),*sizes[1:])
                yield family,bytes([opcode])+q(*sizes),b"HIACTPK1"+header+table
        elif name == "composite_build":
            families = ("admit","advanced","records","render","terms")
            keys = {n:self.c.digest(raw("composite_function_"+n)) for n in families}
            types = self.c.digest(raw("composite_types"))
            helpers = self.c.digest(raw("task_helpers"))
            for letter,group in (("F","functions"),("C","constructor"),("O","outer")):
                parts = []
                sub = families if letter == "F" else ("owner","render")
                record = dict(kernels={n:n+"/manifest.json" for n in sub},types_source_sha256=types,
                              schema="hepta.hia.composite-"+group+"-native.v1")
                if letter == "O":
                    parts.extend(keys.values())
                    record["function_sources_sha256"] = keys
                if letter != "C":
                    parts.append(helpers)
                    record["helpers_source_sha256"] = helpers
                yield group,letter.encode()+bytes.fromhex("".join(parts)+types),pretty(record)
        elif name == "store_cost_build":
            for role in range(2):
                yield "role-"+str(role),b"A"+bytes([role]),q(role)

    def policy(self,envelope):
        src = self.raw("machine_encoding")
        label = b"machine_encoding.hepta"
        check(envelope == bundle((label,src)),"real source envelope")
        t = self.t
        o,state = bytes(131072),bytearray(1114112)
        binary = t.tmp/"sample"
        program,code = t.load(465)
        t.program = program
        t.package(465,code)
        record = t.records[465]
        for phase,status,action in ((0,0,1),(1,0,2),(2,1,3),(3,0,2),(2,3,7)):
            state[:8] = q(phase)
            packet = q(1,5)+b"build" if not phase else envelope
            if phase == 3:
                off,length = unpack_from("<QQ",state,56)
                chosen = packet[off:off+length]
                check(chosen == src,"selected source")
                obj = self.c.guest(t.cli,self.target+chosen)
                check(self.c.digest(obj) == self.image("machine_encoding"),"verified component")
                expected = bundle((label,src),(label+b".bin",obj))
                state[72:80] = q(len(obj))
                state[65536:65536+len(obj)] = obj
            given = [packet,o,bytes(state)]
            n,out,work,_,steps,peak = t.exec.reference(program,"h465",given)
            check((n,work[16:24]) == (status,q(action)),"state transition")
            req = t.a.packet(*given)
            self.c.pin(binary,record["linked"])
            got = self.c.guest(binary,req)
            check(got == t.a.packet(packet,out,work,n),"policy memory")
            start = 64+len(packet)
            o = got[start:start+len(out)]
            state = bytearray(got[start+len(out)+16:-16])
            record["runs"].append(dict(phase=phase,status=n,action=action,before=self.c.digest(req),
                                       after=self.c.digest(got),frame_bytes=len(req),input_bytes=len(packet),steps=steps,peak=peak))
        check(state[88:96] == q(len(expected)) and o[:len(expected)] == expected,"component and source pair")
        return dict(size=len(expected),pair=self.c.digest(expected),object=self.c.digest(obj),bytes=len(obj))

    def run(self):
        t = self.t
        for i in IDS:
            if i == 465:
                continue
            name = Path(t.approved[i]["path"]).stem
            check(name in (*PROFILE,*MANIFEST,*SPECIAL),"build scope")
            for label,packet,expected in self.trials(name):
                n,out,_ = t.call(i,label,packet,max(1024,len(expected)),4096)
                check(n == len(expected) and out[:n] == expected,(i,label,n,len(expected)))
                t.records[i]["runs"][-1]["product"] = self.c.digest(expected)
                if i == 466:
                    envelope = out[:n]
            check(t.records[i]["runs"],"entry missing")
        return self.policy(envelope)
