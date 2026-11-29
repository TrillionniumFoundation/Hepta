"""Build the new native command-wheel tool with one explicitly pinned compiler.

Python runs the authoring and qualification harness. The three policy/ELF
components are compiled by the supplied native B3 and the final ELF is emitted
by the native HIA packer. The Python ELF constructor is an independent oracle.
This component gate does not qualify the existing public Python import API.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import struct
import subprocess
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_system_jobctl_request import document
from tools.qualify_hia_selfhost import compile_stage
from tools import generate_hia_native_wheel_archive as archive_author
from tools import generate_hia_native_wheel_request as request_author
from tools import generate_hia_native_wheel_packer as packer_author


def pin(path):
    body=Path(path).read_bytes()
    return {'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}


def build(root,compiler,compiler_sha256,output):
    if pin(compiler)['sha256']!=compiler_sha256:
        raise AssertionError('compiler identity differs')
    output.mkdir(mode=0o700,exist_ok=False)
    inputs={}
    generated={}
    for name,author in [('native_wheel_archive',archive_author),('native_wheel_request',request_author),('native_wheel_packer',packer_author)]:
        source=root/'examples/hia_bootstrap'/f'{name}.hepta'
        body=render_assembly(document(author.source_program(),name)).encode()
        source.write_bytes(body)
        inputs[str(Path(author.__file__).resolve())]=pin(author.__file__)
        generated[name]=source
    assembly=root/'tools/hia_native_wheel_syscalls.S'
    inputs[str(assembly)]=pin(assembly)
    inputs[str(compiler)]=pin(compiler)
    inputs.update({str(p):pin(p) for p in generated.values()})
    subprocess.run(['as','--64','-o',str(output/'carrier.o'),str(assembly)],check=True)
    subprocess.run(['objcopy','-O','binary','--only-section=.text',str(output/'carrier.o'),str(output/'carrier.bin')],check=True)
    carrier=(output/'carrier.bin').read_bytes()
    if carrier!=packer_author.BRIDGE:
        raise AssertionError('fixed carrier bytes differ from HIA author')
    symbols=subprocess.check_output(['nm','-P',str(output/'carrier.o')],text=True)
    expected={'request_hole':packer_author.REQUEST_HOLE,'archive_hole':packer_author.ARCHIVE_HOLE}
    actual={row[0]:int(row[2],16) for row in map(str.split,symbols.splitlines()) if row[0] in expected}
    if actual!=expected:
        raise AssertionError(('fixed call relocations differ',actual,expected))
    images={}
    receipts={}
    for name,source in generated.items():
        image,receipt=compile_stage(output,name,compiler,source.read_bytes())
        images[name]=image.read_bytes()
        receipts[name]=receipt
    archive=images['native_wheel_archive'];request=images['native_wheel_request'];packer=images['native_wheel_packer']
    wire=struct.pack('<8sQQQ',b'HIANWP01',len(archive),len(request),0)+archive+request
    expected=packer_author.reference(archive,request)
    native=NativeHiaJsonImage(packer,hashlib.sha256(packer).hexdigest())
    source=ctypes.create_string_buffer(b'S'*16+wire+b'S'*16,len(wire)+32)
    target=ctypes.create_string_buffer(b'O'*16+b'\xa7'*(len(expected)+32)+b'O'*16,len(expected)+64)
    work=ctypes.create_string_buffer(8)
    result=native._entry(ctypes.addressof(source)+16,len(wire),ctypes.addressof(target)+16,len(expected)+32,ctypes.addressof(work),8)
    if result!=len(expected) or target.raw[16:16+result]!=expected:
        raise AssertionError('native ELF differs from independent reference')
    if source.raw!=b'S'*16+wire+b'S'*16 or target.raw[:16]!=b'O'*16 or target.raw[-16:]!=b'O'*16 or target.raw[16+result:-16]!=b'\xa7'*32:
        raise AssertionError('native ELF buffer custody changed')
    binary=output/'hia-wheel-pack';binary.write_bytes(expected);binary.chmod(0o500)
    if any(pin(p)!=before for p,before in inputs.items()):
        raise AssertionError('source or compiler changed during build')
    report={'schema':'hepta.native-command-wheel-build.v1','passed':True,
            'scope':'new native command-wheel component; no Python public API retirement',
            'compiler':{'path':str(compiler),**pin(compiler)},'inputs':inputs,
            'images':{n:pin(output/f'{n}.image.bin') for n in images},
            'elf':pin(binary),'carrier':pin(output/'carrier.bin'),
            'native_packer_matches_independent_reference':True,
            'source_unchanged':True,'whole_native_delivery_qualified':False}
    (output/'build.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'passed':True,'elf':report['elf'],'images':report['images']}),flush=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--compiler',type=Path,required=True)
    p.add_argument('--compiler-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();build(a.root,a.compiler,a.compiler_sha256,a.output)
