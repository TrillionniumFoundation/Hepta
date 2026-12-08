"""Preserve the original 2048-call ABI body while binding Darwin OS setup."""
from pathlib import Path
import ast,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
pin=lambda raw:{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def derive():
 original=(ROOT/"tests/hia_aarch64_codegen_abi_caller.S").read_text()
 assert pin(original.encode())=={"bytes":4130,"sha256":"f721fff5c83f71e2f425165c94e1f96e023da036ffcc85eab217505b0e3cad41"}
 current=original;changes=[]
 def replace(before,after):
  nonlocal current
  assert current.count(before)==1,(before,current.count(before))
  current=current.replace(before,after,1);changes.append({"before":before,"after":after,"count":1})
 # Keep all checks, iteration counts, deliberate corruption controls, and full
 # target-emitted images unchanged; Darwin owns OS calls and symbol spelling.
 for line in [".type _start,%function\n",".size _start, .-_start\n",".type actual_original,%function\n",".size actual_original, .-actual_original\n",".type actual_changed,%function\n",".size actual_changed, .-actual_changed\n"]:
  replace(line,"")
 replace(".global _start\n",".global _main\n")
 replace("\n_start:\n","\n_main:\n")
 begin=current.index(".macro limit resource, value\n");end=current.index(".endm\n",begin)+len(".endm\n")
 before=current[begin:end]
 after=r""".macro limit resource, value
    sub sp, sp, #16
    constant x9, \value
    stp x9, x9, [sp]
    mov x0, #\resource
    mov x1, sp
    mov x16, #195
    svc #0x80
    b.cs .Lbounds
    cbnz x0, .Lbounds
    mov x0, #\resource
    mov x1, sp
    mov x16, #194
    svc #0x80
    b.cs .Lbounds
    cbnz x0, .Lbounds
    constant x9, \value
    ldp x10, x11, [sp]
    cmp x9, x10
    b.ne .Lbounds
    cmp x9, x11
    b.ne .Lbounds
    add sp, sp, #16
.endm
"""
 replace(before,after)
 replace(".macro state\n    movz x16, #0x60, lsl #16\n.endm\n",".macro state\n    adrp x16, _hia_abi_state@PAGE\n    add x16, x16, _hia_abi_state@PAGEOFF\n.endm\n")
 begin=current.index("    limit 0, 10\n");end=current.index("    state\n",begin)
 before=current[begin:end]
 after="""    limit 0, 10
    limit 1, 16777216
    limit 3, 8388608
    limit 4, 0
    limit 8, 32
"""
 replace(before,after)
 replace("    mov x8, #64\n    svc #0\n","    mov x16, #4\n    svc #0x80\n    b.cs .Lio\n")
 replace("    mov x8, #93\n    svc #0\n","    mov x16, #1\n    svc #0x80\n")
 replace('.section .note.GNU-stack,"",%progbits\n','.zerofill __DATA,__bss,_hia_abi_state,131072,4\n')
 # Empty text removals need explicit positional restoration, not a global
 # replacement of empty strings. Rebuild the complete relation from its forward
 # segments to verify exact original/candidate coverage independently.
 replay=original
 for change in changes:
  assert replay.count(change["before"])==1
  replay=replay.replace(change["before"],change["after"],1)
 assert replay==current
 # Non-platform test body from Lnext through the final report preparation is
 # unchanged byte-for-byte; includes all 2048 calls and both corruption modes.
 start=original.index(".Lnext:\n");end=original.index("    mov x8, #64\n",start)
 original_body=original[start:end];cstart=current.index(".Lnext:\n");cend=current.index("    mov x16, #4\n",cstart)
 assert current[cstart:cend]==original_body
 from tools.build_hia_aarch64_compact_selfbootstrap import fixture_source
 transform=fixture_source()
 builder=(ROOT/"tools/build_hia_aarch64_compact_selfbootstrap.py").read_bytes()
 tree=ast.parse(builder);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="fixture_source")
 function=ast.get_source_segment(builder.decode(),fn)
 relation={"schema":"hepta.hia.darwin-original-abi-caller-relation.v1","original":pin(original.encode()),"derived":pin(current.encode()),"complete_original_source":original,"complete_derived_source":current,"changes":changes,"complete_forward_reconstruction_exact":True,"unchanged_complete_test_body":original_body,"unchanged_test_body":pin(original_body.encode()),"calls":2048,"calls_per_image":1024,"corruption_modes":{"1":10,"2":12},"checked_state":["exact SP","16-byte SP alignment","x18 unchanged","x19-x29","d8-d15","return value","actual output bytes","output trailing canary"],"darwin_limits":{"cpu_seconds":10,"file_bytes":16777216,"stack_bytes":8388608,"core_bytes":0,"descriptor_count":32},"linux_prctl_not_a_darwin_api":True,"darwin_address_limit_claimed":False,"darwin_platform_setup_not_linux_resource_equivalence":True,"fixture_builder":pin(builder),"complete_original_fixture_function":function,"fixture_hia":pin(transform),"native_qualified":False,"general_public_export_abi_qualified":False,"whole_delivery_qualified":False}
 return current.encode(),transform,relation
def main():
 out=Path(__file__).resolve().parent
 caller,transform,relation=derive()
 for name,raw in [("caller.S",caller),("transform.hepta",transform),("relation.json",(json.dumps(relation,sort_keys=True,indent=2)+"\n").encode())]:
  with (out/name).open("xb") as f:f.write(raw)
 print(json.dumps({"caller":pin(caller),"transform":pin(transform),"relation":pin((out/"relation.json").read_bytes()),"calls":2048}),flush=True)
if __name__=="__main__":main()
