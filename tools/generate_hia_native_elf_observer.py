"""Author the complete HIA-emitted native shared-ELF byte-ABI observer.

The development assembly is an audited Linux/SysV adapter reference; runtime
builds execute the HIA packer to emit this exact image. The fresh child uses
its normal glibc dlopen/dlsym loader on a sealed memfd, preserving real ELF
relocations and the original fixed ABI. Host oracles remain Python.
"""
from __future__ import annotations
import ast
from pathlib import Path
import struct

ADAPTER = bytes.fromhex(
    '48833c24010f857d0400004881ec00010000bf0400000031f6b89d0000000f05'
    '4885c00f8558040000bf03000000b89d0000000f054885c00f8543040000bf04'
    '00000031f6e8b3030000bf00000000be0a000000e8a4030000bf09000000be00'
    '000010e895030000bf03000000be00008000e886030000bf01000000be000000'
    '01e877030000bf07000000be20000000e868030000be00006000e88103000049'
    '89c431db31c031ff498d341cba390050004829da0f054883f8fc74e84885c00f'
    '88bc03000074124801c34881fb380050000f87a3030000ebcb4883fb380f8290'
    '03000048b84849414f42533032493904240f857c030000498b4424084885c00f'
    '846e030000483d000040000f87620300004889442410498b4c24104881f90000'
    '10000f874b03000048894c24184801c84883c0384839d80f8536030000498b44'
    '2418483d000010000f87250300004889442420498b442420483d000010000f87'
    '0f030000488944242849817c2428ff0000000f87fb020000498b4424304883f8'
    'ff74164883f8030f82e6020000483dffffff7f0f87da02000041817c24387f45'
    '4c460f85c4020000488d3de7020000be03000000b83f0100000f054885c00f88'
    'bd0200004989c548898424a0000000498d742438488b5424104c89efb8010000'
    '000f054883f8fc74f04885c00f8e8f0200004801c64829c275df4c89efbe0904'
    '0000ba0f000000b8480000000f054885c00f856a0200004c89efbe0a04000031'
    'd2b8480000000f0583f80f0f85500200004983fd200f8346020000488d356202'
    '0000488dbc2480000000b90e000000fcf3a44489e831d2b90a000000f7f185c0'
    '74030430aa88d00430aa31c0aa488dbc2480000000be02000000ff1425c03740'
    '004885c00f84e20100004889c7488d351f020000ff1425c83740004885c00f84'
    'c80100004989c5488bbc24a0000000b8030000000f054885c00f85c2010000be'
    '00001000e8570100004989c7488b7424204885f6750348ffc64d8b4424304983'
    'f8ff7516e8370100004989c64c89f7488b4c2420b0a5f3aaeb2631ffba030000'
    '0041ba010000004531c9b8090000000f05483d01f0ffff0f83640100004989c6'
    '4c89ff488b4c2428418a442428f3aabf01000000488d742440b8e40000000f05'
    '4885c00f8538010000488b7c2410498d7c3c38488b7424184c89f2488b4c2420'
    '4d89f84c8b4c242841ffd54889442468bf01000000488d742450b8e40000000f'
    '054885c00f85f7000000488b442450482b4424404869c000ca9a3b4803442458'
    '482b442448488944247048b84849414f425230324889442460488d742460ba18'
    '000000e87f000000488b742410498d743438488b542418e86b0000004c89f648'
    '8b542420e85e0000004c89fe488b542428e85100000031ffe990000000488974'
    '24f048897424f889fe31ff488d5424f04531d2b82e0100000f054885c07562c3'
    '31ffba0300000041ba2200000049c7c0ffffffff4531c9b8090000000f05483d'
    '01f0ffff733bc34885d2741fb801000000bf010000000f054883f8fc74e94885'
    'c07e1e4801c64829c2ebdcc3bf01000000eb1abf02000000eb13bf03000000eb'
    '0cbf04000000eb05bf40000000b83c0000000f050f0b6869612d656c662d696d'
    '616765002f70726f632f73656c662f66642f00663000'
)

BASE=0x400000
CODE=0x300
RW_OFFSET=0x7c0
RW_ADDRESS=0x4037c0
INTERPRETER=b'/lib64/ld-linux-x86-64.so.2\0'
STRINGS=b'\0libc.so.6\0dlopen\0dlsym\0'

def _layout(adapter):
    assert 0<len(adapter)<=RW_OFFSET-CODE
    ro=bytearray(CODE);ro.extend(adapter)
    dynamic=[(1,1),(4,BASE+648),(5,BASE+544),(10,len(STRINGS)),
             (6,BASE+576),(11,24),(7,BASE+672),(8,48),(9,24),(24,0),(0,0)]
    rw=bytes(16)+b''.join(struct.pack('<qQ',tag,value) for tag,value in dynamic)
    ph=[(6,4,64,BASE+64,BASE+64,7*56,7*56,8),
        (3,4,512,BASE+512,BASE+512,len(INTERPRETER),len(INTERPRETER),1),
        (1,5,0,BASE,BASE,len(ro),len(ro),4096),
        (1,6,RW_OFFSET,RW_ADDRESS,RW_ADDRESS,len(rw),4096-(RW_ADDRESS & 4095),4096),
        (2,6,RW_OFFSET+16,RW_ADDRESS+16,RW_ADDRESS+16,len(rw)-16,len(rw)-16,8),
        (0x6474e551,6,0,0,0,0,0,16),
        (0x6474e552,4,RW_OFFSET,RW_ADDRESS,RW_ADDRESS,len(rw),4096-(RW_ADDRESS & 4095),1)]
    header=b'\x7fELF\x02\x01\x01'+bytes(9)+struct.pack('<HHIQQQIHHHHHH',2,62,1,BASE+CODE,64,0,0,64,56,len(ph),0,0,0)
    ro[:64]=header
    for i,row in enumerate(ph):ro[64+i*56:120+i*56]=struct.pack('<IIQQQQQQ',*row)
    ro[512:512+len(INTERPRETER)]=INTERPRETER
    ro[544:544+len(STRINGS)]=STRINGS
    symbols=bytes(24)+struct.pack('<IBBHQQ',STRINGS.index(b'dlopen'),0x12,0,0,0,0)+struct.pack('<IBBHQQ',STRINGS.index(b'dlsym'),0x12,0,0,0,0)
    ro[576:648]=symbols
    ro[648:672]=struct.pack('<6I',1,3,1,0,2,0)
    ro[672:720]=struct.pack('<QQq',RW_ADDRESS,(1<<32)|6,0)+struct.pack('<QQq',RW_ADDRESS+8,(2<<32)|6,0)
    return bytes(ro)+bytes(RW_OFFSET-len(ro))+rw


def reference_image():
    return _layout(ADAPTER)

def source_program():
    image = reference_image()
    lines = ['def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u32:',
             '    if length(s) != 0:', '        return 4294967295',
             '    if length(o) < '+str(len(image))+':', '        return 4294967294']
    lines += ['    i = 0', '    while i < '+str(len(image))+':',
              '        store(o, i, 0)', '        i = i + 1']
    for offset in range(0, len(image), 8):
        word = image[offset:offset+8]
        if not any(word): continue
        lines.append('    word(o, '+str(offset)+', '+str(int.from_bytes(word, 'little'))+', '+str(len(word))+')')
    lines += ['    return '+str(len(image)), '',
        'def word(o:mutbuf, at:u64, value:u64, count:u64) -> u64:',
        '    i = 0', '    while i < count:',
        '        store(o, at + i, value & 255)', '        value = value >> 8',
        '        i = i + 1', '    return 0']
    return '\n'.join(lines)+'\n'


def document():
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
    nodes = ast.parse(source_program()).body
    names = {node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures = {node.name:([a.annotation.id for a in node.args.args],node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node,names,signatures,total)
        builder.statements(node.body)
        functions.append({'name':names[node.name],'params':[builder.param(v) for v in builder.params],
            'returns':[builder.returns],'effects':['read','write','trap'],'entry':'b0','blocks':builder.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'native_elf_observer_packer','functions':functions})


def main():
    from hepta.hia_agent_assembly import render_assembly
    path = Path(__file__).resolve().parents[1]/'examples/hia_bootstrap/native_elf_observer_packer.hepta'
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)


if __name__ == '__main__':
    main()
