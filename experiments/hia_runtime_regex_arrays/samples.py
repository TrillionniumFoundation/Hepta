"""Fixed regex data flow. The only consumers are the listed HIA entries."""
from hashlib import sha256
from struct import pack, unpack_from
import re

IDS = (491, 612)
SUPPORT = (492, 494, 495, 497, 500)
ALL = tuple(sorted(IDS+SUPPORT))
M = 1 << 20
STATE = 256*M
ASK, BAD, SMALL = 0xffffffe0, 0xffffffff, 0xfffffffe
DATA = '2f88dcfcd1f679869d98b1ef9aa6569da5a351505905d3e2cd2d805d36182ff0'
SIZE = 171683
HIGH = 40_000_000

# Emitted data digests, extracted independently from hia_arm64_regex_calls/results.json.
# They cover only the r491 grammar, with the separate r612 grammar checked below.
ARM = {
    "abc": [
        "a3818dbe940d9be37cc14690503fb7a5bbd845fc0a614b80f1a45ea7147f7401",
        "ec009a59e5dd0b151c19f4bc65430754d72eea3d6e2a60e80641c94dc7fb4786",
        "ac22e919a1baa9f99484c9e6a443ef9a07eebe7c33c4db86a8b9aac10fe95046"
    ],
    "a+": [
        "3383e94c5135d3dc49bc00ed9460fabdcbff724645c4158f5ff9d7c3df2abc01",
        "9d1e809c93f29ad0b4d18229dbeda5eb142cc87002c2fe9d3df492154705dac2",
        "2b22f8e1bdfb22853ff72f2275668b1ef0f444b4155c89188a062ae1098faa68"
    ],
    "雪": [
        "ccea550ea2e48344334a249c8b6a21eadfaf7c0205a411c57ec1a98ad7770da2",
        "57fd4842a33c0e2e619c006bb2bac61917b48d8898e8540810a9b5202416f064",
        "17ebba57da1a5dcde8c8b65977b0a71291f38fcb0aa6908c1c379e08ecf2eff6"
    ],
    "(λ|字)+": [
        "4bcfc5c93bcd27ef7196be98f006e617c1985974400dc6db3554b44dd26e6efc",
        "25ae786d71de0755a134250d9faa4422495bc0a32bd806e7d44068eac967e6cb",
        "a6a4f09439f425b48b4d0fd3afb8da873f2ccb7449b55f2e164cdad6ffab28d2"
    ]
}
CASES = [('abc', 'qabcq'), ('abc', 'axc'), ('a+', 'aba'), ('雪', '雪'), ('(λ|字)+', '字λ')]


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*fields):
    return pack('<'+'Q'*len(fields), *fields)


def digest(blob):
    return sha256(blob).hexdigest()


def call_slot(work, seq, op, start, packet, target, capacity):
    desc = b'HIACAL01'+q(seq, op, 2, start, len(packet), 2, target, capacity)
    need(work[-256:-136] == desc+bytes(48), ('descriptor', seq, op, work[-256:-184]))
    need(start+len(packet) <= len(work)-256 and target+capacity <= len(work)-256, 'range')
    data = bytes(work[start:start+len(packet)])
    need(data == packet, ('request', seq, op))
    return data


def resume(work, seq, target, capacity, answer):
    need(0 < len(answer) <= capacity, 'answer size')
    work[target:target+len(answer)] = answer
    work[-184:-144] = q(0, len(answer), seq, 1, 0)


def table(check):
    n, out, _ = check(500, 'table', b'HRGDAT01', bytes(2*M), bytes(2*M), 'dependency', HIGH)
    need(n == SIZE and out[:16] == b'HRGSET01'+q(n) and digest(out[:n]) == DATA, 'Unicode table')
    return bytes(out[:n])


class Modules:
    def __init__(self, check):
        self.check = check
        self.data = table(check)
        self.state = {}

    def process(self, label, op, packet, capacity):
        if op == 13:
            wanted = min(capacity, 2*M)
            n, out, _ = self.check(495, label, packet, bytes(wanted), bytes(22*M), 'dependency')
            need(out[:8] == b'HRGNFA01' and 64 <= n <= min(wanted, 2048), ('NFA', label))
        else:
            i = {10: 497, 12: 492, 14: 494}[op]
            if i not in self.state:
                n, prior, work = self.check(i, label+'-load', packet, bytes(2*M), bytes(2*M), 'table-request')
                need(n == ASK and work[:16] == b'HRGOWN01'+q(1), 'data request')
                call_slot(work, 1, 11, 256, b'HRGDAT01', 8192, SIZE)
                resume(work, 1, 8192, SIZE, self.data)
                n, out, work = self.check(i, label, packet, prior, work, 'dependency', HIGH)
            else:
                n, out, work = self.check(i, label, packet, bytes(2*M), self.state[i], 'dependency')
            need(work[:16] == b'HRGOWN01'+q(2) and 0 < n <= 4096, ('module', i, label, n))
            self.state[i] = work
        return bytes(out[:n])


def packet(i, pattern, text):
    p, h = pattern.encode(), text.encode()
    return (b'HRGEX001' if i == 491 else b'HVRGX001')+q(2, len(p), len(h))+p+h


def reference(i, pattern, text):
    regex = re.compile(pattern)
    matched = regex.fullmatch(text) if i == 491 else regex.search(text)
    return regex.groups+1, int(matched is not None)


def drive(check, modules, i, k, pattern, text, previous):
    label = f'{i}-{k}'
    data = packet(i, pattern, text)
    group_count, match = reference(i, pattern, text)
    view = i == 612
    work, output = previous if previous is not None else (bytes(STATE), bytes(32))

    def invoke(seq, op, src, request, dst, limit):
        nonlocal work, output
        stage = f'{label}-{seq}'
        n, output, work = check(i, stage, data, output, work, 'handoff')
        need(n == ASK and output == bytes(32), ('handoff', stage))
        actual = call_slot(work, seq, op, src, request, dst, limit)
        received = modules.process(stage, op, actual, limit)
        resume(work, seq, dst, limit, received)
        return received

    if previous is None:
        p = pattern.encode()
        req = (b'HRGAST02'+q(2, len(p)) if view else b'HRGAST01'+q(1, len(p)))+p
        tree = invoke(1, 10, 128*M, req, 65536, 128*M-65536)
        need(tree[:8] == (b'HRGTRE02' if view else b'HRGTRE01'), 'syntax')
        hir = invoke(2, 12, 65536, tree, 128*M+32, 128*M-288)
        need(hir[:8] == b'HRGHIR01' and hir[16:24] == q(group_count-1), 'groups')
        graph = invoke(3, 13, 128*M, b'HRGNFI01'+q(0, 10*M, 1)+hir, 65560, 128*M-65560)
        plan = invoke(4, 13, 128*M, b'HRGNFI01'+q(1, 10*M, 0)+hir, 2048, 64)
        need(len(graph) >= 128 and len(plan) == 64 and plan[-8:] == q(1), 'graph')
        if not view:
            need(list(map(digest, (tree, hir, graph))) == ARM[pattern], 'AArch64 products')
        if not (view and pattern in ('abc', '雪')):
            h = text.encode()
            request = b'HRGMAT01'+q(len(graph), len(h))+graph+h
            got = invoke(5, 14, 65536, request, 2048, 8)
            need(got == q(match), 'independent regex result')
    else:
        need(view and pattern == 'abc' and text == 'axc', 'warm literal')
        need(work[80:96] == q(1, 3) and work[128*M:128*M+3] == b'abc', 'preserved literal')

    n, output, work = check(i, label+'-end', data, output, work, 'positive')
    expected = (b'HVRGR001' if view else b'HRGREX01')+q(0, group_count, match)
    need(n == 32 and output == expected, ('regex model', i, pattern, text, output))
    return work, output


def exercise(check):
    modules = Modules(check)
    for i in IDS:
        cached = None
        for k, (pattern, text) in enumerate(CASES):
            value = drive(check, modules, i, k, pattern, text, cached)
            cached = value if i == 612 and k == 0 else None
            del value
        raw = packet(i, 'abc', 'abc')
        for label, value, width, expected in [('short', raw[:15], STATE, BAD),
                                              ('capacity', raw, STATE-1, SMALL)]:
            n, out, work = check(i, label, value, bytes(32), bytes(width), 'reject')
            need(n == expected and out == bytes(32) and work == bytes(width), 'early return')
            del work
