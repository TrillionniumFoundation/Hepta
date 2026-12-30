"""Extract workspace constants and check branch targets in the fixed HIA entry."""
from pathlib import Path
import argparse
import hashlib
import struct
import sys

# Entries name an instruction start, opcode plus addressing bytes, and immediate size.
VALUES = {
    'arena':(0x4b,'be',4), 'readRequest':(0x86,'ba',4), 'inputLimit':(0xac,'4981fd',4),
    'first':(0x5d6,'498d5c24',1), 'linkAt':(0x5df,'498dbc24',4),
    'objectCount':(0x5f3,'b8',4), 'nameLen':(0x5fa,'b8',4),
    'stateAt':(0x614,'498d8c24',4),'initialBytes':(0x61c,'b8',4),
    'packHeader':(0x62a,'41bd',4), 'fieldBytes':(0x63b,'4883f8',1),
    'sourceMax':(0x659,'4981fd',4), 'normalizedAt':(0x67b,'498d9424',4),
    'normalSize':(0x683,'b9',4), 'normalTemp':(0x688,'4d8d8424',4),
    'normalWork':(0x690,'41b9',4), 'normalMax':(0x6a4,'3d',4),
    'machineAt':(0x6c8,'498d9424',4), 'machineSkip':(0x6d0,'4883c2',1),
    'machineSize':(0x6d4,'b9',4), 'emitTemp':(0x6d9,'4d8d8424',4),
    'emitWork':(0x6e1,'41b9',4), 'machineMax':(0x6f5,'3d',4),
    'packSkip':(0x708,'448d68',1), 'objectAt':(0x737,'498d9424',4),
    'objectSize':(0x73f,'b9',4), 'packTemp':(0x744,'4d8d8424',4),
    'packWork':(0x74c,'41b9',4), 'objectMax':(0x760,'3d',4),
    'objectHeader':(0x780,'488d7c01',1), 'capacity':(0x785,'4881ff',4),
    'stopCount':(0x7b4,'48837a08',1), 'imageAt':(0x7d9,'498d9424',4),
    'imageSize':(0x7e1,'b9',4),'linkTemp':(0x7e6,'4d8d8424',4),
    'linkWork':(0x7ee,'41b9',4),'imageMax':(0x802,'3d',4),'imageMin':(0x80d,'3d',4)
}
BAD, SPACE = 0x87e, 0x888
BRANCHES = {
    0xb3:('87', SPACE), 0xcc:('84', 0x5d6), 0xd9:('87',SPACE),
    0x63f:('82',BAD), 0x653:('82',BAD), 0x660:('87',SPACE), 0x669:('84',BAD),
    0x69e:('84',SPACE), 0x6a9:('87',BAD), 0x6b1:('84',BAD),
    0x6ef:('84',SPACE), 0x6fa:('87',BAD), 0x702:('84',BAD),
    0x75a:('84',SPACE), 0x765:('87',BAD), 0x76d:('84',BAD),
    0x78c:('87',SPACE), 0x7b9:('82',0x635), 0x7c2:('85',BAD),
    0x7fc:('84',SPACE), 0x807:('87',BAD), 0x812:('82',BAD),
    0x827:('85',BAD), 0x835:('85',BAD)
}

def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(code):
    constants = {}
    def exact(off, prefix):
        opcode = bytes.fromhex(prefix)
        require(code[off:off+len(opcode)] == opcode, hex(off))
        return off+len(opcode)
    for name, (off, prefix, width) in VALUES.items():
        i = exact(off,prefix)
        constants[name] = int.from_bytes(code[i:i+width],'little')
    for off,(cond,target) in BRANCHES.items():
        i = exact(off,'0f'+cond)
        require(i+4+struct.unpack_from('<i',code,i)[0] == target, hex(off))
    for off,instruction in [
        (0x635,'4c89f0 4829d8'), (0x645,'4c8b2b 4883c308 4883e808 4c39e8'),
        (0x66f,'4989df 4c01eb'), (0x773,'89c0'), (0x77d,'488b0a'),
        (0x792,'48893a'), (0x79d,'4801cf 48ab 4889c1'), (0x7ad,'fc f3a4 48ff4208'),
        (0x7bf,'4c39f3'), (BAD,'b802000000'), (SPACE,'b803000000')]:
        exact(off, instruction)
    return constants


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build',type=Path)
    parser.add_argument('allocator',type=Path)
    args=parser.parse_args()
    def pin(path, expected):
        data=path.read_bytes()
        require(hashlib.sha256(data).hexdigest()==expected, path)
        return data
    pin(args.allocator/'check_link.py','c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    sys.path.insert(0,str(args.allocator))
    from check_link import parts, verify
    names = 'start prefix normalize shared frontend gate admit version render render-flat records tasks pack link'.split()
    obj = [(args.build/'objects'/(key+'.o')).read_bytes() for key in names]
    img = pin(args.build/'hia-self','5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe')
    require(verify(obj,img)==18,'unexpected call count')
    code,_,calls=parts(obj[0])
    require(calls[-4:]==[(0x697,'hia_normalize'),(0x6e8,'hia_emit'),
                         (0x753,'hia_pack'),(0x7f5,'hia_link')], 'unexpected build calls')
    entry=img[256:256+len(code)]
    constants=read(entry)
    for off in BRANCHES:
        other=bytearray(entry)
        other[off+1] ^= 1
        try:
            read(other)
        except ValueError:
            continue
        raise ValueError('incorrect branch classification')
    print('namespace HiaBoot')
    for key, value in constants.items():
        print(f'abbrev {key} : Nat := {value}')
    print('end HiaBoot')
    print(f'{len(constants)} operands, {len(BRANCHES)} branches, {len(calls)} relocations',file=sys.stderr)


if __name__ == '__main__':
    main()
