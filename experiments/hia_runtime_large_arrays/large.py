"""Streaming caller for explicitly inventoried, offline, buffer-only flat HIA tests."""
from hashlib import sha256
from pathlib import Path
from selectors import DefaultSelector, EVENT_READ, EVENT_WRITE
from struct import pack, unpack_from
from time import monotonic
import os
import resource
import subprocess

HERE = Path(__file__).resolve().parent
M = 1 << 20
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
BASE = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
ASSEMBLY = '8db0101eaa3dc4b8237cce1bdf4659bd6c2bf5c85adea655487ae72eeef089a9'
CALLER = 'd608da42a1cd918468781e1b1cb22e3cf7bc7c197a8c67f6017655fb9c7abf3c'
GUARD = b'HIA-array-guard!'
WALL, CPU, AS = 25, 5, 384*M


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def caller(directory):
    source = HERE/'caller.S'
    need(digest(source.read_bytes()) == ASSEMBLY, 'fixed host assembly')
    obj, flat = directory/'head.o', directory/'head.bin'
    subprocess.run(['/usr/bin/as', '--64', str(source), '-o', str(obj)], cwd=directory,
                   check=True, timeout=10, env={'LC_ALL': 'C', 'PATH': '/usr/bin:/bin'})
    subprocess.run(['/usr/bin/objcopy', '-j', '.text', '-O', 'binary', str(obj), str(flat)],
                   cwd=directory, check=True, timeout=10, env={'LC_ALL': 'C', 'PATH': '/usr/bin:/bin'})
    head = flat.read_bytes()
    need(digest(head) == CALLER and len(head) == 214, 'fixed host bytes')
    return head


def image(head, trial):
    # The test caller contains only the transfer loops and one direct call.
    # HIA flat text is included verbatim after the last caller instruction.
    body = trial.body
    need(digest(body) == trial.image and trial.image == trial.row['output']
         and trial.kind == 'flat' and trial.abi == ABI and 0 < len(body) < 8*M, 'pinned flat')
    need(digest(head) == CALLER, 'caller')
    size = 4096 + len(head) + len(body)
    ident = b'\x7fELF\x02\x01\x01' + bytes(9)
    eh = pack('<16sHHIQQQIHHHHHH', ident, 2, 62, 1, 0x401000, 64, 0, 0, 64, 56, 3, 0, 0, 0)
    rx = pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
    rw = pack('<IIQQQQQQ', 1, 6, 0, 0x4000000, 0x4000000, 0, 272*M, 4096)
    stack = pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    binary = (eh + rx + rw + stack).ljust(4096, b'\0') + head + body
    need(len(binary) == size and binary[4310:] == body, 'mapping')
    return binary


def parts(src, out, work, status=0):
    need(0 < len(src) <= 65536 and 0 < len(out) <= 4*M and 0 < len(work) <= 256*M,
         'frame extents')
    header = pack('<IIQQQ', status, 0x5aa5544a, len(src), len(out), len(work))
    return [memoryview(x) for x in (header, GUARD, src, GUARD, out, GUARD, work, GUARD)]


def exchange(path, stamp, inputs, expected):
    from limits import lib
    size = sum(map(len, inputs))
    need(96 < size == sum(map(len, expected)) < 272*M, 'frame')
    need(digest(path.read_bytes()) == stamp, 'pinned test binary')
    context = lib.seccomp_init(0x80000000)
    need(context, 'filter setup')
    try:
        for name in (b'execve', b'read', b'write', b'exit', b'exit_group'):
            num = lib.seccomp_syscall_resolve_name(name)
            need(num >= 0 and lib.seccomp_rule_add(context, 0x7fff0000, num, 0) == 0, 'filter rule')

        def restrict():
            for key, n in [(resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, CPU),
                           (resource.RLIMIT_AS, AS), (resource.RLIMIT_STACK, 8*M),
                           (resource.RLIMIT_NOFILE, 16), (resource.RLIMIT_FSIZE, 0)]:
                resource.setrlimit(key, (n, n))
            if lib.seccomp_load(context):
                os._exit(126)

        sent, received = sha256(), sha256()
        with DefaultSelector() as sel, subprocess.Popen(
                [path], cwd=path.parent, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, bufsize=0, env={'LC_ALL': 'C', 'PATH': ''},
                preexec_fn=restrict, close_fds=False) as process:
            deadline = monotonic() + WALL
            try:
                for stream, mode, blocks, signature in ((process.stdin, EVENT_WRITE, inputs, sent),
                                                        (process.stdout, EVENT_READ, expected, received)):
                    fd = stream.fileno()
                    os.set_blocking(fd, False)
                    sel.register(fd, mode)
                    for block in blocks:
                        while block:
                            need(sel.select(deadline-monotonic()) and monotonic() < deadline, 'deadline')
                            span = block[:65536]
                            if mode == EVENT_WRITE:
                                n = os.write(fd, span)
                            else:
                                actual = os.read(fd, len(span))
                                n = len(actual)
                                need(actual == span[:n], 'byte comparison')
                            need(n > 0, 'short transfer')
                            signature.update(span[:n])
                            block = block[n:]
                    sel.unregister(fd)
                    if mode == EVENT_WRITE:
                        stream.close()
                need(process.wait(timeout=deadline-monotonic()) == 0 and not process.stdout.read(1)
                     and not process.stderr.read(1), 'exit')
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
        return dict(initial=sent.hexdigest(), readback=received.hexdigest(), bytes_sent=size,
                    bytes_compared=size)
    finally:
        lib.seccomp_release(context)


class Driver:
    def __init__(self, adapter, sources, reviewed):
        self.objects, self.binaries = {}, {}
        directory = adapter.e.entry.SCRATCH
        head = caller(directory)
        for i in reviewed:
            a, b = (adapter.prepare(i, {'abi': ABI}) for _ in range(2))
            need(a.body == b.body and a.image == sources[i]['output']
                 and a.program.canonical_bytes == b.program.canonical_bytes, ('assembly', i))
            original = image(head, a)
            path = adapter.e.entry.private(directory/('large-'+str(i)), original)
            self.objects[i] = a
            self.binaries[i] = path, digest(original)

    def run(self, i, label, raw, output, work, role, budget=3_000_000):
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        need(0 < budget <= 90_000_000, 'step limit')
        t = self.objects[i]
        before = parts(raw, output, work)
        memory = [bytearray(x) for x in (raw, output, work)]
        machine = _Machine(t.program, budget, 4*M-16, None, 128)
        args = [_View(_Owner(-j-1, data), j != 0) for j, data in enumerate(memory)]
        result, = machine.invoke(machine.functions['f0'], args)
        facts = machine.resources()
        need(memory[0] == raw and facts.pop('loans_started') == facts.pop('loans_ended')
             and not any(facts.values()), 'VM memory')
        path, stamp = self.binaries[i]
        out, after = memory[1:]
        receipt = exchange(path, stamp, before, parts(raw, out, after, result))
        receipt.update(case=label, symbol='f0', role=role, denied=role == 'reject', result=result,
                       packet=digest(raw), adapter=stamp, capacity=[len(out), len(after)],
                       output=digest(out), state=digest(after), budget=budget, steps=machine.steps)
        t.checks.append(receipt)
        return result, out, after, receipt
