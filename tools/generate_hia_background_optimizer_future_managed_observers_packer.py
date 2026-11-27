from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_ndu_evaluator import document
from tools import generate_hia_background_optimizer_future_public_observers_packer as old
ROOT=Path(__file__).resolve().parents[1]
PREFIX=bytes.fromhex('535541544155415641574883ec584989fc4989f74989d54889cd4d89c64c89cb4881fd000002000f820d0100004881fb000100000f82000100004d85ed0f84f70000004d85f60f84ee0000004c89e84801e80f82e20000004d89f24901da0f82d60000004939c673094d39ea0f87c80000004d89e34d01fb0f82bc0000004d85ff74254d85e40f84ae0000004939c473094d39eb0f87a00000004d39d473094d39f30f879200000049c785800000000000000049c785c00100000000000048c70424000000004c897424084c896424104c896c24184c89e74c89fe4c89ea4889e94d89f04989d9e80000000085c00f84c301000083f80a74dc83f8010f849700000083f8020f84fd00000083f8030f841401000083f8050f842201000083f8080f842b01000083f806744783f807745083f809745983f80b740ab8fdffffffe973010000498dbd00230100498b7500498d9500250100b9800000004d8d850026010041b900020000e800000000e939010000498b7d00e84b010000e92b010000498b7d00e89a010000e91d01000048c744245001000000eb0948c7442450000000004d8b550831c9498b44cd104d89d34183e3034a0304dc488944cc2049c1ea02ffc183f90672e0488b7c2420488b742428488b5424304c8b5424384c8b4424404c8b4c244848837c245000750b498b45000f05e9b20000004c89d14d8b5d0041ffd3e9a300000049837d00200f8527ffffff498d5620418b4508418b4d10f00fb10ae98300000049837d00200f8507ffffff498d5620418b45088702eb6c498b45004839d80f83eefeffff4c01f0eb5a498b45004883f8030f87dbfeffff498b7508480334c4498b45104883f8030f87c5feffff498b7d1848033cc4498b4d204839f776204889f84829f04839c873154885c97413488d740eff488d7c0ffffdf3a4fceb03fcf3a431c0498985c0010000e91efeffff4883c458415f415e415d415c5d5bc3534889fb4889fe4883c620724c31ffba0300000041ba2200000049c7c0ffffffff4531c9b8090000000f05483d01f0ffff732649ba4849414e4b414c314c8910488d4b20488948084889581048f7d3488958184883c0205bc331c05bc34885ff744640f6c70f75434883ff20723d4883ef2048b84849414e4b414c31483907752a488b7708488b57104889d148f7d148394f1875164883c22072104839f2750bb80b0000000f05c331c0c348c7c0eaffffffc3')
MAIN_HOLE=232
MATH_HOLE=361
MAGIC=int.from_bytes(b'HIABFOMK','little')
def program():
 writes=[]
 for i in range(0,len(PREFIX),8):
  part=PREFIX[i:i+8]
  if len(part)==8:writes.append('word_store(o,'+str(i)+','+str(int.from_bytes(part,'little'))+')')
  else:
   for j,value in enumerate(part):writes.append('store(o,'+str(i+j)+','+str(value)+')')
 text=old.SOURCE.replace('PREFIX_WRITES','\n    '.join(writes)).replace('PREFIX_BYTES',str(len(PREFIX))).replace('MAIN_HOLE',str(MAIN_HOLE)).replace('MATH_HOLE',str(MATH_HOLE)).replace('MAGIC',str(MAGIC))
 return document(text,'background_optimizer_future_managed_observers_packer')
def reference(parts):
 assert len(parts)==2 and all(0<len(x)<=4194304 for x in parts)
 raw=bytearray(PREFIX+b''.join(parts))
 import struct
 struct.pack_into('<i',raw,MAIN_HOLE,len(PREFIX)-MAIN_HOLE-4)
 struct.pack_into('<i',raw,MATH_HOLE,len(PREFIX)+len(parts[0])-MATH_HOLE-4)
 return bytes(raw)
def main():
 tree=program();p=ROOT/'examples/hia_bootstrap/background_optimizer_future_managed_observers_packer.hepta'
 p.write_text(render_assembly(tree));print(p.name,p.stat().st_size,len(tree['functions']),sum(len(f['blocks'])for f in tree['functions']),sum(len(b['ops'])for f in tree['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
