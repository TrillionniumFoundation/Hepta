"""Independent, opt-in differential tests of the sealed HIA controller."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BOOTSTRAP = '5074b9f9b603b37375673f0f305d22577a6dc52862dae29124e01864d4cabf8a'
GUARDIAN = 'e7a8bd6a56d17fe95219f7466385d0345b7b74a2a98dc2e6920301dcec0ef49b'
MANIFEST = 'fbe518bd3d96636ce4a3eba744778c8d13c3d8475cc2dc2d8e0e037e9397a123'
CATALOG = '75a5253346a3a685bd96cdb8ece2977f37b34c0496d75b6d94258bf48b2a8f1c'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def checked(path, pin):
    data = path.read_bytes()
    require(digest(data) == pin, 'unapproved ' + path.name)
    return data


def header(*words):
    return struct.pack('<8Q', *words, *([0]*(8-len(words))))


def alter(doc, at):
    data = bytearray(doc)
    data[at] ^= 1
    return bytes(data)


def manifest(raw):
    role = {'DATA': 0, 'SOURCE': 1, 'SEED': 2, 'EXE': 3}
    items, binary = {}, bytearray()
    for line in raw.decode('ascii').splitlines():
        pattern = r'    \{"(\w+)", "([^"]*)", "([0-9a-f]*)", ([A-Z]+), ([0-9]+)\},'
        name, path, hexhash, kind, size = re.fullmatch(pattern, line).groups()
        require(len(name) < 32 and len(path) < 96 and name not in items, 'table field')
        items[name] = (len(items), hexhash, kind)
        binary.extend(struct.pack('<QQ32s32s96s', int(size), role[kind], bytes.fromhex(hexhash),
                                  name.encode(), path.encode()))
    require(len(items) == 255 and digest(binary) == CATALOG, 'catalog reference')
    return items, bytes(binary)


def commands(jobs, items):
    names = {k: v[0] for k, v in items.items()}
    names.update(plain=0, flip=1, trim=2)
    rows = []
    for row, prev, fields in re.findall(r'  row(\d+):usize = call\(dst,row(\d+),([\w,]+)\)', jobs.decode()):
        require(int(row) == len(rows)+1 and int(prev) == len(rows), 'plan position')
        values = bytes(names[key] for key in fields.split(','))
        require(len(values) == 7, 'command width')
        rows.append(values)
    require(len(rows) == 319, 'instruction count')
    return [bytes((1, 3, 2, 0, 0, 0, 0)), bytes((3, 4, 2, 0, 0, 0, 0)), *rows]


def test(work, root, seed_path):
    base = root / 'experiments/hia_worker_public_f0'
    checked(base / 'native_source/native.py', '76dd0b2db6cff81837522578535e312039747eb08e76650f5d82e80fff1a98d0')
    checked(base / 'byte_functions/qualify.py', '814fed93b3c6b68cac73467ac890dab075ef70527b2a5e579b8849b667cf8572')
    sys.path[:0] = [str(base/'native_source'), str(base/'byte_functions'), str(root)]
    import native
    import qualify
    from hepta.hia_agent_assembly import assemble_program
    from tools.generate_hia_core_admission_cli import MAGIC
    old, _, _ = native.setup(root)
    seed = seed_path.read_bytes()
    old.validate_seed(seed, root)
    boot = checked(HERE/'bootstrap.hepta', 'e593e7e373217df25f8e1fbd9ab5f8cf75dd6e93bb5fc1873bcca0247bfb375d')
    text = checked(HERE/'guardian.hepta', '3185a5e8a8e93295a4a0561635ef4ed9628300ae075c420982fa547079859883')
    core = [assemble_program(doc).sha256 for doc in (boot, text)]
    raw = checked(base/'byte_policy/evolve.inc', MANIFEST)
    items, table = manifest(raw)
    counts = {'startup_rejections': 0, 'guardian_rejections': 0}

    def build(unit):
        return native.call(work, seed, old.SEED, unit)

    first = build(boot)

    def admit(request, reject=False):
        result = native.call(work, first, BOOTSTRAP, request, refusal=reject)
        counts['startup_rejections'] += int(reject)
        return result

    adapter_file = root/'examples/hia_bootstrap/core_admission_cli_packer.hepta'
    adapter_raw = checked(adapter_file, items['adapter_raw'][1])
    adapter_text = admit(adapter_raw)
    require(adapter_text == adapter_raw.replace(b' core_admission_cli_packer\n', b' selfhost_exec\n', 1),
            'adapter profile')
    adapter = build(adapter_text)
    require(admit(adapter) == b'A' and admit(text) == b'S', 'adapter identity')
    flat = build(text)
    frame = admit(flat)
    require(frame == struct.pack('<QQ', MAGIC, len(flat)) + flat, 'wrapper request')
    agent = native.call(work, adapter, old.PRODUCTS['core_admission_cli_packer'], frame)
    qualify.check_filter(flat, agent)
    require(admit(agent) == b'G' and admit(raw) == b'R' and admit(table) == b'C', 'bootstrap role')
    for original in (adapter_raw, adapter, text, flat, agent, raw, table):
        # A refused byte string is data only. No altered image is executed.
        admit(alter(original, len(original)//2), True)
        admit(original[:-1], True)

    def call(request, reject=False):
        answer = native.call(work, agent, GUARDIAN, request, refusal=reject)
        counts['guardian_rejections'] += int(reject)
        return answer

    require(call(header(0) + raw) == table, 'manifest decoding')
    call(header(0) + raw[:-1], True)
    call(header(5), True)
    sizes = (0, 1, 3, 55, 56, 57, 63, 64, 65, 127, 128, 129, 4097, 1048576, 1741123)
    for length in sizes:
        doc = (bytes(range(256)) * (1 + length//256))[:length]
        reference = sha256(doc)
        verifying = header(3, length)[:32] + reference.digest() + doc
        require(call(verifying) == reference.hexdigest().encode(), 'asset identity')
        require(call(header(4, length) + doc) == reference.hexdigest().encode(), 'trace identity')
        call(alter(verifying, 32), True)
    call(header(3, 1), True)

    jobs = checked(base/'byte_policy/jobs.hepta', items['jobs_src'][1])
    rows = commands(jobs, items)
    planner = build(jobs)
    plan = native.call(work, planner, items['planner'][1], jobs)
    require(plan == b''.join(rows[2:]) and digest(plan) == items['program'][1], 'scheduler input')
    ready = bytearray(256)
    for slot, pin, kind in items.values():
        ready[slot] = int(kind in ('SOURCE', 'SEED'))
    denied = 0
    for i, record in enumerate(rows):
        snapshot = header(1, i, denied) + table + ready + (plan if i >= 2 else bytes(len(plan)))
        require(call(snapshot) == record + b'\x00', 'wrong scheduling decision')
        if i == 2:
            # Each malformed row goes only to the controller, never to a process launcher.
            damaged = [
                bytes((2, 3, 2, 0, 0, 0, 0)),     # non-executable tool
                bytes((1, 1, 2, 0, 0, 0, 0)),     # seed cannot be overwritten
                bytes((1, 3, 255, 0, 0, 0, 0)),   # outside the catalog
                bytes((1, 3, 2, 0, 2, 0, 0)),     # missing attachment
                bytes((1, 3, 2, 0, 0, 0, 1)),     # mutation for a positive call
                bytes((1, 0, 2, 0, 0, 0, 3)),     # unknown negative control
                bytes((1, 3, 0, 0, 0, 0, 0)),     # no input
            ]
            for bad in damaged:
                call(snapshot[:45200] + bad + plan[7:], True)
            call(alter(snapshot, 44948), True)
            call(alter(snapshot, 44945), True)
        if record[1]:
            ready[record[1]] = 1
        else:
            denied += 1
    done = header(1, len(rows), denied) + table + ready + plan
    require(call(done) == bytes(7) + b'\x01', 'finish')
    call(alter(done, 16), True)
    call(alter(done, 44945), True)
    call(header(1, 322, denied) + done[64:], True)

    def packet(parts, mode, reverse):
        entries = b''.join(struct.pack('<Q32s', len(a), sha256(a).digest()) for a in parts)
        return header(2, mode, reverse) + entries.ljust(160, b'\x00') + b''.join(parts)

    samples = 0
    for count in range(1, 5):
        parts = [bytes([idx+1])*(8192+2048*idx) for idx in range(count)]
        for reverse in [False, True]:
            ordered = sorted(parts, key=digest, reverse=reverse)
            reference = parts[0] if count == 1 else b''.join(bytes(16)+v for v in ordered)
            expected = [reference, alter(reference, len(reference)//2), reference[:-1]]
            for mode in range(3):
                require(call(packet(parts, mode, reverse)) == expected[mode], 'wrong request')
                samples += 1
    call(packet(parts, 3, 1), True)
    call(packet(parts, 0, 2), True)
    call(packet(parts, 0, 0)[:-1], True)
    call(packet([parts[0], parts[0]], 0, 0), True)
    return {'catalog': digest(table), 'core': core, 'hash_sizes': sizes,
            'commands': len(rows), 'finish': True, 'packet_tests': samples, **counts}


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != '--approve-compiler-selftest':
        raise SystemExit(2)
    with tempfile.TemporaryDirectory(prefix='hia-guardian-audit-') as scratch:
        print(json.dumps(test(Path(scratch), Path(sys.argv[2]), Path(sys.argv[3])), sort_keys=True))
