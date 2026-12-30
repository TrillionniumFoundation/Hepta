"""Operating on two pinned, historical lower-case hex codecs in memory."""
from hashlib import sha256
from struct import pack
from pathlib import Path

IDS = (780, 782)
OPS = {780: 4, 782: 1}
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
MIB = 1 << 20
STATE = 16*MIB
TAIL = STATE-256
CAPACITY = 2*MIB
OUTPUT = 4*MIB+16
BUDGET = 320_000_000
ASK = 0xffffffe0
BAD = 0xffffffff
WINDOWS = tuple((pos, min(3500000, STATE-pos)) for pos in range(0, STATE, 3500000))
ORIGINALS = {
    780: ('32867b4d219558731c6ef1d013583a16734f01f05eb7cef56e50d26ff5c4c69f',
          'ce6e369b50d6d02cd19ec20dd8b4c6a6dacb674619076f6487e2db3898b61fb3'),
    782: ('2cfbbd5cab05a3e30aff2b2944f037022e52bff219d037765667bae4d44cc1cf',
          '90d06b84206dcadd405ca7a46c1e097a8d0bbe3b1b8f27be44da8128836d7306'),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def start():
    state = bytearray(STATE)
    state[TAIL+120:TAIL+128] = q(1)
    return bytes(state)


def frame(i, data):
    state = bytearray(start())
    pos = (256+len(data)+7) & ~7
    state[:48] = q(1, 1, 0, pos, CAPACITY, pos+CAPACITY)
    state[256:256+len(data)] = data
    state[TAIL:TAIL+72] = b'HIACAL01'+q(1, OPS[i], 2, 256, len(data), 2, pos, CAPACITY)
    return bytes(state)


def supply(state, data):
    """Synthetic echo. The descriptor never reaches an external handler."""
    need(state[256:256+len(data)] == data, 'decoded bytes')
    response = state[256:256+len(data)]
    w = bytearray(state)
    pos = (256+len(data)+7) & ~7
    w[pos:pos+len(response)] = response
    w[TAIL+80:TAIL+112] = q(len(response), 1, 1, 0)
    return bytes(w)


def result(before, data):
    w = bytearray(before)
    w[0:8] = q(0)
    end = ((256+len(data)+7) & ~7)+CAPACITY
    w[256:end] = bytes(end-256)
    return bytes(w)


def fixture(i):
    return bytes.fromhex('0123456789ab') if i == 780 else '青🙂'.encode()+b'\x00\xff'


def exercise(i, check):
    data = fixture(i)
    raw = data.hex().encode()
    handed = check('decode', raw, start(), ASK, b'', frame(i, data), 'handoff')
    before = supply(handed, data)
    reply = f'{len(data):08x}:'.encode()+raw
    check('encode', raw, before, len(reply), reply, result(before, data), 'positive')
    check('odd', b'0', start(), BAD, b'', start(), 'reject')
