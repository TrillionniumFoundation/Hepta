"""Exercise the dedicated sealed writer with fresh private Store descriptors."""
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def execute_private_writer(store, program, request):
    """Assign only our private fixture's documented seven descriptors in a fresh process."""
    flags = os.O_NOFOLLOW | os.O_NONBLOCK
    descriptors = {}

    def reserve(role, fd):
        descriptors[role] = fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 24)
        os.close(fd)

    reserve(3, os.open(store / 'wal.data', os.O_RDWR | flags))
    reserve(4, os.open(store / 'anchor.0000000000000001', os.O_RDONLY | flags))
    reserve(5, os.open(store, os.O_DIRECTORY | flags))
    reserve(6, os.open(store / 'wal.lock', os.O_RDWR | flags))
    reserve(7, os.open(store / 'namespace.bin', os.O_RDONLY | flags))
    fcntl.flock(descriptors[6], fcntl.LOCK_EX | fcntl.LOCK_NB)
    transaction = os.memfd_create('hia-writer-replay', os.MFD_ALLOW_SEALING)
    raw = request.read_bytes()
    need(os.write(transaction, raw) == len(raw), 'short transaction')
    os.fchmod(transaction, 0o400)
    fcntl.fcntl(transaction, fcntl.F_ADD_SEALS, 15)
    reserve(9, transaction)
    reserve(10, os.open(store, os.O_TMPFILE | os.O_RDWR, 0o600))
    for role, descriptor in descriptors.items():
        os.dup2(descriptor, role, inheritable=True)
        os.close(descriptor)
    os.execve(program, [str(program)], {'PATH': ''})


def run(argv, data=b'', expected=(0,)):
    p = subprocess.run(argv, input=data, capture_output=True, env={'PATH': ''}, timeout=4)
    need(p.returncode in expected and not p.stderr and (not p.returncode or not p.stdout),
         (str(argv[0]), p.returncode, len(p.stdout), p.stderr[-280:]))
    return p.returncode, p.stdout


def state(store):
    return {p.name: p.read_bytes() for p in store.iterdir()}


def main(work):
    captures = work / 'gate-selected/runtime/original-calls'
    packets = {}
    for path in captures.glob('test_direct_migration_batch-*.json'):
        info = json.loads(path.read_bytes())
        raw = path.with_suffix('.input.bin').read_bytes()
        if (info['expected_returncode'] == 0 and info['original_runner_completed']
                and info['original_returncode_and_empty_stderr_checked'] and raw[8:16] in (b'HIATXB01', b'HIAWAL01')):
            need(int.from_bytes(raw[:8], 'little') == len(raw)-8 and sha256(raw).hexdigest() == info['input_sha256'],
                 'wrong captured transaction length or identity')
            packets[raw[8:16]] = raw
    first, second = packets[b'HIATXB01'], packets[b'HIAWAL01']
    result = {}
    for route in ('ordinary', 'selected'):
        init = work / (route + '-initialize/hia-agent-store-init')
        batch = work / (route + '-batch/hia-agent-batch-commit')
        writer = work / (route + '-sealed/hia-agent-sealed-commit')
        with tempfile.TemporaryDirectory(dir=work) as temp:
            folder = Path(temp)
            store = folder / 'store'
            need(run([init, folder, 'store'])[1][:8] == b'HIAWNA01', 'initializer')
            request = folder / 'sealed.bin'
            request.write_bytes(second[8:])
            need(run([batch, store], first)[1][:8] == b'HIAWTA01', 'proposal')
            before = state(store)
            anchor = before['anchor.0000000000000001']
            private = [sys.executable, '-I', '-S', '-B', Path(__file__).resolve(),
                       '--writer', store, writer, request]
            for bad in (b'', anchor[:-1], anchor+b'x'):
                run(private, bad, (64,))
                need(state(store) == before, 'invalid anchor modified Store')
            receipt = run(private, anchor)[1]
            after = state(store)
            need(receipt[:8] == b'HIAWTA01' and len(receipt) == 256 and
                 receipt[-128:] == after['anchor.0000000000000002'] and
                 after['wal.data'] == before['wal.data'] + second[8:], 'WAL or anchor mismatch')
            need(set(after) == set(before) | {'anchor.0000000000000002'} and all(
                 before[k] == after[k] for k in before if k != 'wal.data'), 'unrelated Store state changed')
            refusal = run(private, anchor, (73, 74))[0]
            need(state(store) == after, 'repeat changed committed Store')
            result[route] = {'writer_sha256': sha256(writer.read_bytes()).hexdigest(), 'receipt_bytes': len(receipt),
                             'wal_delta_bytes': len(second)-8, 'isolated_store_calls': 7, 'stale_result': refusal,
                             'stale_state_unchanged': True, 'malformed_anchor_refusals': 3, 'original_body_used': True}
    need(result['ordinary'] == result['selected'], 'writer discrepancy')
    print(json.dumps({'schema': 'hepta.hia.agent-sealed-writer-replay.v1', 'status': 'PASS', 'results': result,
                      'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    if sys.argv[1] == '--writer':
        execute_private_writer(*(Path(arg) for arg in sys.argv[2:]))
    main(Path(sys.argv[1]).resolve(strict=True))
