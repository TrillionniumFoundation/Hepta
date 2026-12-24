"""Fresh exact known development helper build; no matching-cold authority."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import hashlib,json,subprocess,sys,shutil
from pathlib import Path
from custody import source_guard,owner_guard
R,D,L,C=map(lambda x:Path(x).resolve(),sys.argv[1:5]);identity=source_guard(R)
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine
sha=lambda b:hashlib.sha256(b).hexdigest()
pins={
 "lowering":("e2f2c8fd7b39d713c23bd83b2a101e0ce925aad0574873c7e9ae38fa5100b1f7","f8d87cc2beb84891b46961e97b8f0c3ff3937baf9219a0255915be9d23ef4cb4","42ffb9f8fb9116cc0a52d9a8453d74ecf2361e713c7fbc815f2c5e288b0642f7","1501567282f420c72e0dbf2b851bc38565658769e87f41518da5b8cd49f4812d"),
 "container":("a1430f25a2f88d686b74da21cf67349413ed551b387d8e86e273713352e61ec7","7bdcf6f5162e6638e3d17717abc44221e3e4834e2a7aade54b20294b9d546992","47129d3bededc3408f7da21244f061e5d490c88e317681872b9448cecc22a1f8","8d3f4248187dbeb3c7be5f5fe201218c2f20cb8bd0d86cb324b39281da82ff31")
}
assert not D.exists();D.mkdir()
out={}
for name,source in (("lowering",L),("container",C)):
 raw=source.read_bytes();pin=pins[name];assert sha(raw)==pin[0]
 core=assemble_program(raw);assert core.sha256==pin[1]
 native=emit_program_machine(core,foreign_buffer_exports=(("f0",1<<20),));assert native.object_bytes==emit_program_machine(core,foreign_buffer_exports=(("f0",1<<20),)).object_bytes and sha(native.object_bytes)==pin[2]
 folder=D/name;folder.mkdir()
 s=folder/"source.hepta";o=folder/"native.x64.o";img=folder/"native.so"
 s.write_bytes(raw);o.write_bytes(native.object_bytes)
 subprocess.run(["cc","-shared","-Wl,-z,noexecstack,-z,relro,-z,now","-o",str(img),str(o)],timeout=20,check=True)
 assert sha(img.read_bytes())==pin[3]
 out[name]={"source_path":s.relative_to(D).as_posix(),"object_path":o.relative_to(D).as_posix(),"image_path":img.relative_to(D).as_posix(),**dict(zip(("source_sha256","core_sha256","object_sha256","image_sha256"),pin))}
assert source_guard(R)==identity;owner_guard()
(D/"BUILD.json").write_text(json.dumps({"baseline":identity,"development_only":True,"matching_cold":False,"helpers":out},sort_keys=True,indent=2)+"\n")
print(json.dumps(out,sort_keys=True))
