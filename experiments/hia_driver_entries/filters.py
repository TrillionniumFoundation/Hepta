"""Packaging into byte arrays only, no command dispatch."""
from hashlib import sha256
from pathlib import PurePosixPath
from struct import pack_into
from unittest.mock import patch
from drive import BOOT,MIB,need,word,q,record,digest,component

BASE='experiments/hia_direct_bundle/'
CAPACITY={
    'bridge':(8*MIB,4096),'audit':(16*MIB,4096),'service':(9586525,65536),
    'framer':(64*MIB,4096),'hash':(32,4096),'packer':(MIB,MIB),
    'link':(8*MIB,16*MIB),'adapter':(65608,4096),'store':(64*MIB,MIB),
}


def frame(d):
    d.expect('size',b'Ldata\0',record(b'data\0'))
    for mode,roles,magic in [(b'A',21,b'HIARAU05'),(b'B',18,b'HIAJBP01'),(b'S',24,b'HIAMSP03')]:
        items=[b'role'+bytes([i])*(1+i) for i in range(roles)]
        extra=sha256(items[-1]).digest()+sha256(items[-2]).digest() if mode==b'S' else b''
        wire=mode+extra+b''.join(map(record,items))
        target=magic+q(*map(len,items))+extra+b''.join(items)
        d.expect(mode.decode(),wire,target,out=1024)
        d.expect('short-'+mode.decode(),wire[:-1],b'',out=1024,code=0xffffffff,denied=True)


def transport(d):
    body=component(BASE+'framer.hepta')
    d.expect('envelope',body,b'HIAFLT01'+record(body),out=16384)
    transport.ready=d.prior[0][:16+len(body)]


def wrap(d):
    from tools import generate_hia_native_filter as ref
    name=PurePosixPath(d.path).stem.removesuffix('_filter')
    size,workspace=CAPACITY[name]
    with patch.multiple(ref,WIRE_BYTES=64*MIB,OUTPUT_OFFSET=64*MIB+4096):
        base,slot=ref.template(output_bytes=size,workspace_bytes=workspace)
    payload=transport.ready
    target=bytearray(base)+payload[16:]
    pack_into('<2Q',target,96,len(target),len(target))
    pack_into('<I',target,slot,len(base)-slot-4)
    d.expect('bundle',payload,bytes(target),out=16384)
    d.facts(product=digest(target),size=len(target),hole=slot,template_size=len(base),image_limit=size,scratch_limit=workspace)
    d.expect('truncated',payload[:-1],b'',out=16384,denied=True,code=0xffffffff)


def tests():
    table={BASE+'framer.hepta':frame,BASE+'transport.hepta':transport}
    for key in CAPACITY:
        directory='companions' if key in {'adapter','link','packer'} else 'store' if key=='store' else 'bundle'
        table[f'experiments/hia_direct_{directory}/{key}_filter.hepta']=wrap
    return table
