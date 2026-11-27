"""QA-only direct native root calls, exact frame/Global/sidecar bodies from frozen interface."""
# Origin SHA256 e3199937f7128e8ed1fc164e4b646c19761f7c787730b9523cb2a2e9f2c2d4cf
import ctypes as C,struct
from tools import qualify_hia_generation_lease_owner as q
from tools import qualify_hia_native_runtime_resources as resources
Q=int.from_bytes(b'HIAGGIQ1','little');R=int.from_bytes(b'HIAGGIR1','little');OUT=147456
def frame(op, cap=(0, 0, 0)):
    return struct.pack('<16Q', Q, op, 0, *cap, *[0] * 10)

class Global:

    def __init__(self, owner):
        self.owner = owner
        self.context = owner.context
        self.entry = owner.lib.hia_generation_runtime_global
        self.entry.argtypes = [C.c_void_p, C.c_uint64] * 3
        self.entry.restype = C.c_uint32
        self.address = C.cast(self.entry, C.c_void_p).value

    def raw(self, wire, context=None):
        src = C.create_string_buffer(wire)
        out = C.create_string_buffer(b'\xa5' * OUT, OUT)
        rc = int(self.entry(src, len(wire), out, OUT, self.context if context is None else context, 2048))
        assert src.raw == wire + b'\x00'
        return (rc, out.raw)

    def call(self, op, cap=(0, 0, 0)):
        rc, raw = self.raw(frame(op, cap))
        assert rc == 0 and q.get(raw, 0) == R, (rc, raw[:168].hex())
        return resources.decoded(raw)

def sidecar(owner, op):
    fn = owner.lib.hia_generation_lease_owner_sidecar
    fn.argtypes = [C.c_void_p, C.c_uint64] * 3
    fn.restype = C.c_uint32
    wire = struct.pack('<16Q', int.from_bytes(b'HIAGSCQ1', 'little'), op, *[0] * 14)
    src = C.create_string_buffer(wire)
    out = C.create_string_buffer(128)
    rc = fn(src, 128, out, 128, owner.context, 2048)
    assert rc == 0 and out.raw[:8] == b'HIAGSCR1', (rc, out.raw.hex())
    return {k: q.get(out.raw, v) for k, v in dict(status=8, error=16, pending=24, retired=32, known=40, state=48).items()}
