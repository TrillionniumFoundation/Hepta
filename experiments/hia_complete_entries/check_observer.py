"""Exercise only observe.hepta on fixed inert bytes. Never execute its output."""
import argparse
from pathlib import Path
import platform
import struct
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay_entries import COMPILER, HERE, OBSERVER, SOURCE, build, digest, pin, private, require

COUNT = bytes.fromhex('b900001000 41b900003000')
CALL = bytes.fromhex('52 e809000000 5a 8902 b804000000 c3')
EXPECTED = {1:CALL,2:COUNT+CALL,3:bytes.fromhex('49c7403000200000 49c7403840000000'),
            4:COUNT,5:bytes.fromhex('b9a0000000 41b900800000')}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('root','allocator','scratch','compiler'):
        p.add_argument('--'+name,required=True,type=lambda s:Path(s).resolve(strict=True))
    a = p.parse_args()
    require(sys.platform=='linux' and platform.machine()=='x86_64','Linux x86-64 required')
    pin(a.allocator/'limits.py','f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    pin(a.root/'hepta/hia_program_runtime.py','db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0')
    pin(a.root/'hepta/hia_agent_assembly.py','2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7')
    sys.path[:0]=[str(a.root),str(a.allocator)]
    from replay_entries import oracle,admit
    from limits import limited
    src = pin(HERE/'observe.hepta',SOURCE)
    ref = admit(src,True)
    accepted = rejected = 0
    with tempfile.TemporaryDirectory(dir=a.scratch) as tmp:
        compiler = private(Path(tmp)/'compiler',pin(a.compiler,COMPILER))
        image = build(compiler,src)
        require(digest(image)==OBSERVER,'different observer')
        observer = private(Path(tmp)/'observer',image)
        packets = [(0,b''),(0,b'short')]
        for mode in (0,1,2,3,4,5,6):
            for count in (77,78,800000,800001):
                packets.append((mode,struct.pack('<Q',mode)+b'x'*count))
        for mode,data in packets:
            ok = mode in EXPECTED and 86 <= len(data) <= 800008
            status,out = (0,EXPECTED[mode]+data[8:]) if ok else (2,b'')
            vm,code,wire = oracle(ref,data,True,0)
            result = limited(observer,data,build=True,mib=128)
            require(result.returncode == status == code and result.stdout == out == wire and
                    not result.stderr and vm['return_u32'] == (len(out) if ok else 0xffffffff),
                    (mode,len(data),'observer contract differed'))
            if ok:
                accepted += 1
            else:
                rejected += 1
    print('observer:',accepted,'accepted,',rejected,'rejected')


if __name__ == '__main__':
    main()
