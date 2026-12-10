"""Retain the complete native generation packer and bind its bridge successor.

The historical 21 functions remain exact. After a successful old pack, the new
entry replaces only the fixed 645-byte bridge admission interval with the same
mechanical call frame used by the declared assembly source. Both original
object and flat output modes, relocation slots, and all size limits survive.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_program import verify_program
from tools.generate_hia_core_register_bindings import wrappers
from tools import generate_hia_prepare_admission as admission

ROOT=Path(__file__).resolve().parents[1]
SOURCE='examples/hia_bootstrap/generation_lease_owner_public_generation_packer.hepta'
BASE_SHA='cccdf6df4a9394f0a578ce1203489c77dfe9d364828c553b6ceacdb8db26b301'

def need(condition,message):
    if not condition:raise ValueError(message)

def policy():
    raw=admission.transport()
    result='''def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    result = f0_before_admission_pack(s, o, w)
    status = prepare_packer_status(result)
    if status == 4294967295 or status == 4294967294:
        return result
    start = 64
    if f19(s, 248, 8) == 1:
        start = 0
    prepare_pack_transport(o, start + 310)
    return result

def prepare_pack_transport(o:mutbuf, at:u64) -> u64:
'''
    for at in range(0,len(raw),8):
        word=raw[at:at+8]
        result+='    f20(o, at + '+str(at)+', '+str(int.from_bytes(word,'little'))+', '+str(len(word))+')\n'
    return result+'    return 0\n\ndef prepare_packer_status(value:u32) -> u64:\n    return value\n'

def transform(base):
    need(type(base) is bytes and sha256(base).hexdigest()==BASE_SHA,
         'complete original generation packer differs')
    text=base.decode('ascii')
    need(text.count('fn f0(')==1 and '"function":"f0"' not in text,
         'original generation packer entry inventory differs')
    header,body=text.split('\n',1)
    body=body.replace('fn f0(','fn f0_before_admission_pack(',1)
    extra=wrappers(header+'\n'+body,policy(),'generation_prepare_admission_packer')
    raw=(header+'\n'+extra+body).encode('ascii')
    d=_parse_assembly_document(raw);verify_program(d);fs=d['functions']
    need(d['schema']=='hepta.hia.program.v8' and len(fs)<=128
         and sum(len(f['blocks']) for f in fs)<=1536
         and sum(len(b['ops']) for f in fs for b in f['blocks'])<=8192
         and max(len(f['blocks']) for f in fs)<=256 and len(raw)<=1<<20,
         'original packer compiler bounds exceeded')
    return raw

def predecessor(raw):
    if sha256(raw).hexdigest()==BASE_SHA:return raw
    text=raw.decode('ascii');at=text.find('\nfn f0_before_admission_pack(')
    need(at>=0,'complete retained generation packer entry missing')
    header=text.split('\n',1)[0]
    before=(header+text[at:].replace('\nfn f0_before_admission_pack(','\nfn f0(',1)).encode('ascii')
    need(sha256(before).hexdigest()==BASE_SHA and transform(before)==raw,
         'complete generation packer inverse or exact successor differs')
    return before

def generated(root=ROOT):
    root=Path(root)
    required=admission.generated(root)
    need(all((root/p).read_bytes()==raw for p,raw in required.items()),
         'declared HIA admission or physical plumbing is stale')
    old=predecessor((root/SOURCE).read_bytes())
    out=transform(old)
    need(predecessor(out)==old,'complete packer roundtrip differs')
    return {SOURCE:out}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for name,raw in generated(args.root).items():
        p=args.root/name
        if args.write and p.read_bytes()!=raw:p.write_bytes(raw)
        need(p.read_bytes()==raw,'complete packer successor is stale')
        print(name,len(raw),sha256(raw).hexdigest(),flush=True)

if __name__=='__main__':main()
