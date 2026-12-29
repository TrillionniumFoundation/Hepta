"""Source-authored DAGs for the existing ordinary release stage interpreter."""
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import tempfile

from tools.hia_native_worker_recipe import (
    NativeWorkerRecipe, _capture_paths, program, relative_name,
    MAX_RECIPE_BYTES, MAX_NODES, MAX_HANDLES, MAX_ARGUMENTS,
)

MAX_PUBLICATIONS = 512
OPERATIONS = frozenset((1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 15, 16, 17))

def product_name(value):
    value = relative_name(value, maximum=127)
    if '/' in value or value.startswith('@'):
        raise ValueError('ordinary release product must have a plain name')
    return value

def template(root, adapter, calls):
    """Assemble a declared mechanical capsule and return its exact call holes."""
    from tools.hia_release_source_plan import read_regular
    root = Path(root)
    path = root / relative_name(str(adapter))
    before = read_regular(path, 64 << 20)
    calls = tuple(calls)
    if not calls or len(set(calls)) != len(calls) or any(type(v) is not str for v in calls):
        raise ValueError('explicit unique capsule call symbols required')
    with tempfile.TemporaryDirectory(prefix='hia-prelude-template-') as directory:
        obj, binary = Path(directory) / 'capsule.o', Path(directory) / 'capsule.bin'
        subprocess.run(['as', '--64', str(path), '-o', str(obj)], check=True, capture_output=True)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', str(obj), str(binary)], check=True, capture_output=True)
        symbols = {name: int(address, 16) for address, _, name in
                   (row.split() for row in subprocess.check_output(['nm', '-n', str(obj)], text=True).splitlines())}
        relocations = subprocess.check_output(['objdump', '-r', str(obj)], text=True)
        if symbols.get('_start') != 0 or 'R_X86_64' in relocations or any(name not in symbols for name in calls):
            raise ValueError('mechanical capsule symbols or relocations differ')
        code = binary.read_bytes()
    if read_regular(path, 64 << 20) != before:
        raise ValueError('complete capsule source changed during authoring')
    prefix = (b'\x7fELF\x02\x01\x01' + bytes(9)
              + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
              + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
              + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16) + code)
    holes = {name: 176 + symbols[name] for name in calls}
    if any(not 176 < pos <= len(prefix) - 4 or prefix[pos - 1] != 0xe8 for pos in holes.values()):
        raise ValueError('capsule call displacement is not an exact call hole')
    return prefix, holes, sha256(before[0]).hexdigest()

class PreludeRecipe(NativeWorkerRecipe):
    def node(self, operation, args=(), payload=b''):
        if type(operation) is not int or operation not in OPERATIONS:
            raise ValueError('operation is outside the ordinary release prelude')
        if (type(args) not in (tuple, list) or len(args) > MAX_ARGUMENTS
                or any(type(value) is not int or not 0 <= value < 1 << 64 for value in args)
                or type(payload) is not bytes or len(payload) > MAX_RECIPE_BYTES
                or len(self.nodes) >= MAX_NODES):
            raise ValueError('release prelude node extent differs')
        identity = 0
        if operation not in (7, 8, 9):
            identity = self.next_handle
            if identity > MAX_HANDLES:
                raise ValueError('release prelude handle budget exceeded')
            self.next_handle += 1
        self.nodes.append((operation, identity, tuple(args), payload))
        return identity

    def import_product(self, name):
        return super().import_product(product_name(name))

    def publish(self, name, value, expected=None):
        name = product_name(name)
        if name in self.published or len(self.published) >= MAX_PUBLICATIONS:
            raise ValueError('duplicate release product or publication budget exceeded')
        pin = 0
        if expected is not None:
            if (type(expected) is not str or len(expected) != 64
                    or any(c not in '0123456789abcdef' for c in expected)):
                raise ValueError('complete lowercase publication SHA256 required')
            pin = self.literal(bytes.fromhex(expected))
        self.node(7, (value, pin), name.encode('ascii'))
        self.published.append(name)

    def slice(self, value, offset, size):
        return self.node(15, (value, offset, size))

    def recapture_paths(self, paths):
        paths = tuple(relative_name(str(path)) for path in paths)
        if len(paths) != len(set(paths)) or any(path not in self.source_views for path in paths):
            raise ValueError('recapture requires unique previously captured sources')
        for at in range(0, len(paths), 12):
            chunk = paths[at:at + 12]
            observed = self.capture({f'unit-{i}': path for i, path in enumerate(chunk)}, b'HIARAW01')
            for i, path in enumerate(chunk):
                self.node(8, (self.source_views[path], self.pick(observed, i)))

    def compile_exact(self, paths):
        paths = tuple(sorted({program(path) for path in paths}))
        verified = getattr(self, '_verified_compilations', set())
        pending = tuple(path for path in paths if path not in verified)
        self.compile_paths(pending)
        for at in range(0, len(pending), 12):
            chunk = pending[at:at + 12]
            named = {f'unit-{i}.hepta': path for i, path in enumerate(chunk)}
            sources, images = self.compile(named)
            for alias, path in named.items():
                self.node(8, (self.source_views[path], sources[alias]))
                self.node(8, (self.compiled[path], images[alias]))
                verified.add(path)
        self._verified_compilations = verified
        return {path: self.compiled[path] for path in paths}

    def checked_kit(self, policy, application='source_build_packer.hepta'):
        checked = getattr(self, '_checked_kits', {})
        key = policy, application
        if key not in checked:
            executable, sources, images = self.kit(policy, application)
            paths = {'source_build_policy.hepta': program(policy), 'selfhost.hepta': program('selfhost.hepta'),
                     'source_build_packer.hepta': program(application)}
            self.compile_exact(paths.values())
            for alias, path in paths.items():
                self.node(8, (sources[alias], self.source_views[path]))
                self.node(8, (images[alias], self.compiled[path]))
            checked[key] = executable
            self._checked_kits = checked
        return checked[key]

    def leaf(self, policy):
        return self.checked_kit(policy)

    def expected_elf(self, prefix, offsets, calls, parts):
        calls = tuple(calls)
        if type(parts) is dict:
            if set(parts) != set(calls):
                raise ValueError('complete capsule image domain differs')
            parts = tuple(parts[name] for name in calls)
        else:
            parts = tuple(parts)
        if (type(prefix) is not bytes or not prefix.startswith(b'\x7fELF') or len(prefix) < 176
                or len(calls) != len(parts) or len(set(calls)) != len(calls)
                or set(offsets) != set(calls)):
            raise ValueError('complete expected ELF layout differs')
        total = self.length(self.concat(self.literal(prefix), *parts))
        replacements = [(96, 8, total), (104, 8, total)]
        for i, name in enumerate(calls):
            at = offsets[name]
            if type(at) is not int or not 176 < at <= len(prefix) - 4 or prefix[at - 1] != 0xe8:
                raise ValueError('exact forward call displacement required')
            relative = self.length(self.concat(self.literal(bytes(len(prefix) - at - 4)), *parts[:i]))
            replacements.append((at, 4, self.slice(relative, 0, 4)))
        pieces, cursor = [], 0
        for at, width, view in sorted(replacements):
            if at < cursor:
                raise ValueError('overlapping ELF replacement fields')
            pieces.extend((self.literal(prefix[cursor:at]), view))
            cursor = at + width
        return self.concat(*pieces, self.literal(prefix[cursor:]), *parts)

    def native_filter(self, image, wide=False):
        from tools import generate_hia_native_filter as author
        if type(wide) is not bool:
            raise ValueError('native filter width must be explicit')
        packer = 'native_filter_wide_packer.hepta' if wide else 'native_filter_packer.hepta'
        wire = self.concat(self.literal(b'HIAFLT01'), self.length(image), image)
        result = self.run(self.checked_kit(packer), wire)
        prefix, hole = author.template(wire_bytes=(64 << 20) if wide else (8 << 20))
        expected = self.expected_elf(prefix, {'application': hole}, ('application',), (image,))
        self.node(8, (result, expected))
        return result

    def binary(self):
        raw = super().binary()
        decode_prelude(raw)
        return raw


def decode_prelude(raw):
    """Decode the supported native DAG with live-handle and path checks.

    Structural admission is distinct from checking a particular generated
    capsule plan. admit_recipe below requires both exact current generation
    and complete selected source/product bindings.
    """
    if type(raw) is not bytes or not 24 <= len(raw) <= MAX_RECIPE_BYTES:
        raise ValueError("native recipe byte extent differs")
    magic, count, publications = struct.unpack_from("<8s2Q", raw)
    if (magic != b"HIASTD01" or not 1 <= count <= MAX_NODES
            or not 1 <= publications <= MAX_PUBLICATIONS):
        raise ValueError("native recipe header differs")
    cursor, next_handle = 24, 1
    live, nodes, captures, imports, outputs = set(), [], [], [], []
    allowed = OPERATIONS
    for _ in range(count):
        if cursor > len(raw) - 32:
            raise ValueError("truncated native DAG node")
        operation, identity, argc, size = struct.unpack_from("<4Q", raw, cursor)
        cursor += 32
        if (operation not in allowed or argc > MAX_ARGUMENTS
                or argc * 8 + size > len(raw) - cursor):
            raise ValueError("native DAG node extent or operation differs")
        args = struct.unpack_from("<" + "Q" * argc, raw, cursor)
        cursor += argc * 8
        payload = raw[cursor:cursor + size]
        cursor += size
        if operation in (7, 8, 9):
            if identity:
                raise ValueError("effect node defines a native handle")
        else:
            if identity != next_handle or identity > MAX_HANDLES:
                raise ValueError("native DAG handles must be ordered and unique")
            next_handle += 1
        references = ()
        if operation == 1:
            if (argc != 1 or args[0] not in {
                    int.from_bytes(tag, "little")
                    for tag in (b"HIANAM01", b"HIARAW01", b"HIAKOBJ1")}):
                raise ValueError("native capture tag differs")
            captures.extend(_capture_paths(payload))
        elif operation in (2, 3, 13, 17):
            if argc != 1 or payload:
                raise ValueError("native unary node differs")
            references = args
        elif operation == 4:
            if argc != 3 or payload or args[2] not in (0, 1) or args[1] >= 12:
                raise ValueError("native pick node differs")
            references = args[:1]
        elif operation == 6:
            if argc != 3 or payload or args[1] not in (0, 1, 2, 3, 4):
                raise ValueError("native run node differs")
            references = (args[0], args[2])
        elif operation == 8:
            if argc != 2 or payload:
                raise ValueError("native equality node differs")
            references = args
        elif operation == 11:
            if argc:
                raise ValueError("native import has arguments")
            try:
                name = product_name(payload.decode("ascii"))
            except (UnicodeDecodeError, ValueError) as exc:
                raise ValueError("native import name differs") from exc
            if name in imports:
                raise ValueError("native product imported more than once")
            imports.append(name)
        elif operation == 12:
            if argc:
                raise ValueError("native literal has arguments")
        elif operation == 16:
            if not 1 <= argc <= 128 or payload:
                raise ValueError("native concat node differs")
            references = args
        elif operation == 7:
            if argc != 2:
                raise ValueError('release publication arguments differ')
            try:
                name = product_name(payload.decode('ascii'))
            except (UnicodeDecodeError, ValueError) as exc:
                raise ValueError('release publication name differs') from exc
            if name in outputs:
                raise ValueError('duplicate release publication')
            outputs.append(name)
            references = (args[0],) + ((args[1],) if args[1] else ())
        elif operation == 9:
            if argc != 1 or len(payload) != 32:
                raise ValueError('complete release digest check differs')
            references = args
        elif operation == 15:
            if argc != 3 or payload:
                raise ValueError('release slice extent differs')
            references = args[:1]
        if any(handle not in live for handle in references):
            raise ValueError("native DAG references an absent, future or released handle")
        if identity:
            live.add(identity)
        nodes.append((operation, identity, args, payload))
    if cursor != len(raw) or len(outputs) != publications:
        raise ValueError("native recipe trailing bytes or publication count differs")
    return {
        "nodes": tuple(nodes), "handles": next_handle - 1,
        "captures": tuple(captures), "imports": tuple(imports),
        "outputs": tuple(outputs), "remaining_handles": tuple(sorted(live)),
    }
