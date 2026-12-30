"""Memory-only negative controls for framing and the streamed byte comparator."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup_scaled import PINS,pinned


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('driver','allocator'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    pinned(args.driver/'drive.py',PINS['drive.py'])
    pinned(args.allocator/'limits.py','f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    sys.path[:0]=[str(args.driver),str(args.allocator)]
    import wire_scaled as observer
    from drive import need
    packet=b'known'
    o,w=100,65549
    spans=[(0,0,b'begin'),(1,w-3,b'end'),(2,0,packet)]
    adapter,wire,total=observer.frame(o,w,packet,spans)
    need(wire==bytes(range(1,65))*4+b'beginendknown','seed wire')
    need(int.from_bytes(adapter[3:7],'little')==len(wire),'input size')
    guard=bytes(range(1,65))
    pieces=(guard,b'begin'+bytes(o-5),guard,bytes(w-3)+b'end',guard,packet,guard,b'\5\0\0\0',wire)
    raw=b''.join(pieces)
    need(len(raw)==total,'reply size')

    class Memory:
        # No process exists. Feed the actual comparison routine in-memory streams.
        def __init__(self,data):
            self.stdin=BytesIO()
            self.stdout=BytesIO(data)
            self.stderr=BytesIO()

        def poll(self):
            return 0

        def wait(self):
            return 0

    def read(data):
        stub=SimpleNamespace(PIPE=None,Popen=lambda *a,**kw:Memory(data))
        with patch.object(observer,'subprocess',stub):
            return observer.restricted(Path('absent'),wire,pieces,total)[0]

    refused=0
    def negative(task):
        nonlocal refused
        try:
            task()
        except ValueError:
            refused+=1
        else:
            raise ValueError('incorrect positive result')
    need(read(raw)==sha256(raw).hexdigest(),'stream')
    negative(lambda:read(raw[:-1]))
    negative(lambda:read(raw+b'X'))
    # Include zero padding after returned bytes, both sides of a chunk boundary,
    # the final workspace byte, every canary, source echo, return value and seed echo.
    offsets=[0,64+o-1,64+o,128+o+65535,128+o+65536,128+o+w-1,128+o+w,
             192+o+w,192+o+w+len(packet),256+o+w+len(packet),len(raw)-1]
    for offset in offsets:
        negative(lambda:read(raw[:offset]+bytes([raw[offset]^1])+raw[offset+1:]))
    for extra in ((0,4,b'overlap'),(2,len(packet),b'beyond'),(1,w-1,b'xx'),(0,-1,b'x')):
        negative(lambda:observer.frame(o,w,packet,spans+[extra]))
    negative(lambda:observer.frame(o,225<<20,packet,spans))
    negative(lambda:observer.frame(0,w,packet,spans))
    print(json.dumps(dict(rejected=refused,compared=total,positions=offsets),sort_keys=True))


if __name__=='__main__':
    main()
