"""Explicit single fused FP instruction under selected private environment."""
import struct
def packets():
 x=bytes.fromhex('4883ec10 0fae1c24 c7442404801f0000 0fae542404 66480f6ec7 66480f6ece 66480f6ed2 c4e2f1a9c2 66480f7ec0 c5f877 0fae1424 4883c410 4889c2 48d1e2 48b9000000000000e0ff 4839ca 48ba000000000000f87f 480f47c2 c3')
 a=struct.pack('<18I',0xd53b4409,0xd53b442a,0xd51b441f,0xd5033fdf,0x9e670000,0x9e670021,0x9e670042,0x1f410800,0x9e660000,0xd51b442a,0xd51b4409,0xd5033fdf,0xd37ff80b,0xd2fffc0c,0xeb0c017f,0xd2efff0c,0x9a808180,0xd65f03c0)
 return [[x],[a]]
