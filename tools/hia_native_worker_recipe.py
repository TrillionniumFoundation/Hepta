"""Author and validate source-bound native Worker capsule DAGs.

This module produces HIASTD01 data for the existing native installation DAG.
It never creates an installation receipt, builds a Python Worker, launches a
service, or accepts a historical binary as a newly generated recipe.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import PurePosixPath
import struct

from tools.hia_native_worker_capsule_roles import BOOTSTRAP_FILES, KINDS, checked_roles

MAX_RECIPE_BYTES = 1 << 20
MAX_NODES = 8192
MAX_HANDLES = 2048
MAX_ARGUMENTS = 128
MAX_PUBLICATIONS = 768
BOOT = "examples/hia_bootstrap/"


def relative_name(value, *, maximum=4095):
    if type(value) is not str:
        raise ValueError("native recipe path must be text")
    try:
        raw = value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("native recipe path must be ASCII") from exc
    if (not 1 <= len(raw) <= maximum or value.startswith("/")
            or any(part in ("", ".", "..", ".git") for part in value.split("/"))
            or any(c < 33 or c > 126 or c in (34, 92) for c in raw)):
        raise ValueError("native recipe path is not canonical")
    return value


def program(path):
    text = relative_name(str(path))
    return text if text.startswith(BOOT) else BOOT + text


def capture_payload(named):
    if type(named) is not dict or not 1 <= len(named) <= 12:
        raise ValueError("native capture requires 1..12 explicit named inputs")
    data = bytearray(struct.pack("<Q", len(named)))
    for alias, path in named.items():
        alias = relative_name(alias, maximum=127)
        if "/" in alias:
            raise ValueError("capture alias is not a leaf name")
        alias, path = alias.encode("ascii"), relative_name(path).encode("ascii")
        data += struct.pack("<2Q", len(alias), len(path)) + alias + path
    return bytes(data)


class NativeWorkerRecipe:
    def __init__(self):
        self.nodes = []
        self.next_handle = 1
        self.imports = {}
        self.kits = {}
        self.published = []
        self.constants = {}
        self.lengths = {}
        self.source_views = {}
        self.compiled = {}
        self.digests = {}
        self.empty = self.literal(b"")

    def node(self, operation, args=(), payload=b""):
        if type(operation) is not int or operation not in {
                1, 2, 3, 4, 6, 8, 11, 12, 13, 16, 17, 20, 21, 22}:
            raise ValueError("unsupported native capsule DAG operation")
        if (type(args) not in (tuple, list) or len(args) > MAX_ARGUMENTS
                or any(type(v) is not int or not 0 <= v < 1 << 64 for v in args)
                or type(payload) is not bytes or len(payload) > MAX_RECIPE_BYTES):
            raise ValueError("native capsule DAG node shape differs")
        if len(self.nodes) >= MAX_NODES:
            raise ValueError("native capsule DAG node budget exceeded")
        identity = 0
        if operation not in (8, 20, 21, 22):
            identity = self.next_handle
            if identity > MAX_HANDLES:
                raise ValueError("native capsule DAG handle budget exceeded")
            self.next_handle += 1
        self.nodes.append((operation, identity, tuple(args), payload))
        return identity

    def literal(self, raw):
        if type(raw) is not bytes:
            raise ValueError("native recipe literals must be exact bytes")
        if raw not in self.constants:
            self.constants[raw] = self.node(12, payload=raw)
        return self.constants[raw]

    def source(self, path):
        path = relative_name(str(path))
        if path not in self.source_views:
            captured = self.capture({PurePosixPath(path).name: path}, b"HIARAW01")
            self.source_views[path] = self.pick(captured, 0)
        return self.source_views[path]

    def binary(self):
        out = bytearray(struct.pack('<8s2Q', b'HIASTD01', len(self.nodes), len(self.published)))
        for operation, identity, args, payload in self.nodes:
            out += struct.pack('<4Q', operation, identity, len(args), len(payload))
            out += struct.pack('<' + 'Q' * len(args), *args) + payload
        return bytes(out)

    def capture(self, named, tag=b'HIANAM01'):
        return self.node(1, (int.from_bytes(tag, 'little'),), capture_payload(named))

    def pick(self, handle, ordinal, image=False):
        return self.node(4, (handle, ordinal, int(image)))

    def compile(self, named):
        captured = self.capture({alias: program(path) for alias, path in named.items()})
        compiled = self.node(2, (captured,))
        sources = {alias: self.pick(captured, i) for i, alias in enumerate(named)}
        images = {alias: self.pick(compiled, i, True) for i, alias in enumerate(named)}
        return sources, images

    def import_product(self, name):
        if name not in self.imports:
            self.imports[name] = self.node(11, payload=name.encode('ascii'))
        return self.imports[name]

    def kit(self, policy, application):
        key = (policy, application)
        if key not in self.kits:
            named = {'source_build_policy.hepta': program(policy),
                     'selfhost.hepta': program('selfhost.hepta'),
                     'source_build_packer.hepta': program(application)}
            captured = self.capture(named, b'HIAKOBJ1')
            executable = self.node(3, (captured,))
            sources = {alias: self.pick(captured, i) for i, alias in enumerate(named)}
            images = {alias: self.pick(executable, i, True) for i, alias in enumerate(named)}
            self.node(8, (images['selfhost.hepta'], self.import_product('selfhost.image.bin')))
            self.kits[key] = executable, sources, images
        return self.kits[key]

    def run(self, executable, wire, operation=3):
        return self.node(6, (executable, operation, wire))

    def q(self, *values):
        return self.literal(struct.pack('<' + 'Q' * len(values), *values))

    def concat(self, *parts):
        if not parts:
            return self.literal(b'')
        if len(parts) == 1:
            return parts[0]
        while len(parts) > 128:
            parts = tuple(self.node(16, parts[i:i + 128]) for i in range(0, len(parts), 128))
        return self.node(16, parts)

    def length(self, view):
        if view not in self.lengths:
            self.lengths[view] = self.node(17, (view,))
        return self.lengths[view]

    def digest(self, view):
        if view not in self.digests:
            self.digests[view] = self.node(13, (view,))
        return self.digests[view]

    def compile_paths(self, paths):
        pending = sorted(set(paths) - self.compiled.keys())
        for at in range(0, len(pending), 12):
            chunk = pending[at:at + 12]
            named = {f'unit-{i}.hepta': path for i, path in enumerate(chunk)}
            sources, images = self.compile(named)
            for alias, path in named.items():
                original = self.source_views.get(path)
                if original is not None:
                    self.node(8, (original, sources[alias]))
                self.source_views[path] = sources[alias]
                self.compiled[path] = images[alias]

    def policy(self, policy, leaf):
        return self.kit(policy, leaf)[0]

    def release_dead_views(self):
        def references(op,args):
            if op in (2,3,4,13,14,15,17,21):return args[:1]
            if op in (8,9):return args
            if op==5:return args[4:]
            if op==6:return (args[0],args[2])
            if op==7:return args[:2]
            if op==10:return args[2:]
            if op in (16,19,22):return args
            if op in (20,23):return (args[0],args[2])
            return ()
        last={identity:i for i,(_,identity,_,_) in enumerate(self.nodes) if identity}
        aliases={identity:args[:1] for op,identity,args,_ in self.nodes if op in (2,3,4,15)}
        for i,(op,_,args,_) in enumerate(self.nodes):
            for handle in references(op,args):
                if handle: last[handle]=max(last[handle],i)
        for handle in sorted(aliases,reverse=True):
            for parent in aliases[handle]:last[parent]=max(last[parent],last[handle])
        expire={}
        for handle,index in last.items():expire.setdefault(index,[]).append(handle)
        nodes=[]
        for i,node in enumerate(self.nodes):
            nodes.append(node)
            dead=sorted(expire.get(i,()),reverse=True)
            for at in range(0,len(dead),128):nodes.append((22,0,tuple(dead[at:at+128]),b''))
        self.nodes=nodes

    def publish(self,name,value,mode=0o400,expected=0):
        self.node(20,(value,mode,expected),name.encode());self.published.append(name)

    def retain(self,name,value):
        self.node(21,(value,),name.encode());self.published.append('@'+name)

    def leaf(self,name):return self.policy(name,'source_build_packer.hepta')

    def lp(self,*parts):return self.concat(*(item for part in parts for item in (self.length(part),part)))

    def wire(self,magic,words,parts):return self.concat(self.literal(magic+struct.pack('<'+'Q'*len(words),*words)),self.lp(*parts))

    def bind(self,mode,role,*parts):
        if not hasattr(self,'binder'):self.binder=self.leaf('source_worker_install_bind.hepta')
        return self.run(self.binder,self.wire(b'HIAWIB01',(mode,role,len(parts)),parts))

    def package(self):
        return self.import_product('worker-package-pin.bin')

    def authority(self,checker,body,mode,ordinal):
        pin=self.digest(body)
        wire=self.concat(self.literal(struct.pack('<8s2Q',b'HIAWCC01',mode,ordinal)),self.length(body),pin,body)
        response=self.run(checker,wire)
        self.node(8,(response,self.concat(self.literal(b'HIAWCO01'),pin)))
        return pin

def capsule(r,kind):
    ordinal=KINDS.index(kind)+1;checker=r.leaf('source_worker_capsule_check_'+kind.replace('-','_')+'.hepta');rows=[]
    for i,name in enumerate(checked_roles(kind),1):
        body=r.import_product(name);pin=r.authority(checker,body,2,i)
        rows.append(r.concat(r.q(i),r.length(body),pin))
    row_data=r.concat(*rows);pins=r.import_product('worker-identity-pins.bin');catalog=r.source('docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json')
    roots=r.q(0) if ordinal<=2 else r.import_product('worker-roots.bin');docs=r.empty;artifact=r.empty;compat=r.empty
    if ordinal>1:
        docparts=[r.literal(struct.pack('<8sQ',b'HIADBF01',len(BOOTSTRAP_FILES)))]
        for _,name in BOOTSTRAP_FILES:
            source=r.source('docs/'+name);docparts.extend((r.q(len(name)),r.length(source),r.literal(name.encode()),source))
        docs=r.concat(*docparts)
    if ordinal>2:
        compat=r.source('examples/hia_bootstrap/worker_verifier_compat.json')
        request=r.bind(6,0,pins,roots);artifact=r.run(r.import_product('hia-agent-discovery'),request,0)
    raw=r.bind(5,ordinal,pins,catalog,roots,compat,docs,artifact,row_data);r.authority(checker,raw,1,0)
    r.publish(kind+'-worker-capsule.bin',raw)
    r.publish(kind+'-worker.json',r.bind(7,ordinal,raw,r.import_product('hia-agent-'+kind+'-launcher'),r.package()))


def _capture_paths(payload):
    if len(payload) < 8:
        raise ValueError("truncated native capture")
    count, = struct.unpack_from("<Q", payload)
    if not 1 <= count <= 12:
        raise ValueError("native capture member budget differs")
    cursor, rows = 8, []
    for _ in range(count):
        if cursor > len(payload) - 16:
            raise ValueError("truncated native capture lengths")
        alias_size, path_size = struct.unpack_from("<2Q", payload, cursor)
        cursor += 16
        if (not 1 <= alias_size <= 127 or not 1 <= path_size <= 4095
                or alias_size + path_size > len(payload) - cursor):
            raise ValueError("invalid native capture extent")
        try:
            alias = payload[cursor:cursor + alias_size].decode("ascii")
            path = payload[cursor + alias_size:cursor + alias_size + path_size].decode("ascii")
        except UnicodeDecodeError as exc:
            raise ValueError("native capture is not ASCII") from exc
        cursor += alias_size + path_size
        relative_name(alias, maximum=127)
        relative_name(path)
        if "/" in alias or alias in {a for a, _ in rows}:
            raise ValueError("native capture alias differs")
        rows.append((alias, path))
    if cursor != len(payload):
        raise ValueError("native capture has trailing bytes")
    return tuple(rows)


def decode_recipe(raw):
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
    allowed = {1, 2, 3, 4, 6, 8, 11, 12, 13, 16, 17, 20, 21, 22}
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
        if operation in (8, 20, 21, 22):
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
                name = relative_name(payload.decode("ascii"), maximum=127)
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
        elif operation in (20, 21):
            if (argc != (3 if operation == 20 else 1)
                    or (operation == 20 and args[1] not in (0o400, 0o500))):
                raise ValueError("native publication mode or arguments differ")
            try:
                name = relative_name(payload.decode("ascii"), maximum=127)
            except (UnicodeDecodeError, ValueError) as exc:
                raise ValueError("native publication path differs") from exc
            if name.startswith("store/") or name in outputs:
                raise ValueError("native publication collides with a reserved or earlier path")
            outputs.append(name)
            references = (args[0],)
            if operation == 20 and args[2]:
                references += (args[2],)
        elif operation == 22:
            if not 1 <= argc <= 128 or payload or len(args) != len(set(args)):
                raise ValueError("native release-view set differs")
            references = args
        if any(handle not in live for handle in references):
            raise ValueError("native DAG references an absent, future or released handle")
        if operation == 22:
            live.difference_update(args)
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


def generate_recipe(kind):
    checked_roles(kind)
    recipe = NativeWorkerRecipe()
    capsule(recipe, kind)
    recipe.release_dead_views()
    raw = recipe.binary()
    plan = decode_recipe(raw)
    if plan["outputs"] != (kind + "-worker-capsule.bin", kind + "-worker.json"):
        raise ValueError("native capsule output domain differs")
    return raw


def recipe_requirements(kind):
    raw = generate_recipe(kind)
    plan = decode_recipe(raw)
    return {
        "schema": "hepta.hia.current-native-worker-capsule-recipe.v1",
        "kind": kind,
        "recipe_bytes": len(raw),
        "recipe_sha256": sha256(raw).hexdigest(),
        "native_roles": list(checked_roles(kind)),
        "source_paths": sorted({path for _, path in plan["captures"]}),
        "product_names": list(plan["imports"]),
        "outputs": list(plan["outputs"]),
        "nodes": len(plan["nodes"]),
        "handles": plan["handles"],
        "execution_protocol": "HIASTD01",
        "native_execution_observed": False,
        "worker_release_qualified": False,
    }


def _pin(row, label):
    if (type(row) is not dict or set(row) != {"bytes", "sha256"}
            or type(row["bytes"]) is not int or row["bytes"] < 1
            or type(row["sha256"]) is not str or len(row["sha256"]) != 64
            or any(c not in "0123456789abcdef" for c in row["sha256"])):
        raise ValueError("invalid explicit native " + label + " pin")
    return dict(row)


def admit_recipe(raw, kind, *, source_pins, product_pins):
    """Bind every actual capture/import; no result or history is manufactured.

    The caller must independently capture the pinned bytes under its original
    source/product custody. This function admits a finite authoring plan only.
    """
    if raw != generate_recipe(kind):
        raise ValueError("recipe differs from the current deterministic native author")
    plan = decode_recipe(raw)
    sources = sorted({path for _, path in plan["captures"]})
    products = list(plan["imports"])
    if (type(source_pins) is not dict or set(source_pins) != set(sources)
            or type(product_pins) is not dict or set(product_pins) != set(products)):
        raise ValueError("complete and exact native recipe inputs are required")
    source_rows = {path: _pin(source_pins[path], "source") for path in sources}
    product_rows = {name: _pin(product_pins[name], "product") for name in products}
    return {
        **recipe_requirements(kind),
        "source_pins": source_rows,
        "product_pins": product_rows,
        "complete_recipe_inputs": True,
        "native_execution_observed": False,
        "worker_release_qualified": False,
    }


def parse_member_plan(raw):
    """Read the actual finite member DAG declaration without inventing roles."""
    if type(raw) is not bytes or not 1 <= len(raw) <= 1 << 20:
        raise ValueError("native member declaration extent differs")
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise ValueError("native member declaration is not ASCII") from exc
    header = lines[0].split("\t")
    if len(header) != 2 or header[0] != "members" or not header[1].isdigit():
        raise ValueError("native member declaration header differs")
    count = int(header[1])
    if not 1 <= count <= 384 or len(lines) != count + 1:
        raise ValueError("native member declaration count differs")
    result, names = [], set()
    for index, line in enumerate(lines[1:]):
        cells = line.split("\t")
        if not 2 <= len(cells) <= 14:
            raise ValueError("native member row arity differs")
        name = relative_name(cells[0], maximum=127)
        if "/" in name or name in names:
            raise ValueError("native member names must be unique leaf names")
        names.add(name)
        packer = relative_name(cells[1])
        if not packer.endswith(".hepta"):
            raise ValueError("native member packer is not a HIA source")
        sources = {}
        for cell in cells[2:]:
            if cell.count("=") != 1:
                raise ValueError("native member source binding differs")
            alias, path = cell.split("=")
            relative_name(alias, maximum=127)
            relative_name(path)
            if ("/" in alias or alias in sources or not alias.endswith(".hepta")
                    or not path.endswith(".hepta")):
                raise ValueError("native member source alias differs")
            sources[alias] = path
        result.append({"index": index, "name": name, "packer": packer, "sources": sources})
    return tuple(result)


def member_relation(kind, member_plan):
    rows = parse_member_plan(member_plan)
    by_name = {row["name"]: row for row in rows}
    roles = checked_roles(kind)
    native = [name for name in roles if name in by_name]
    external = [name for name in roles if name not in by_name]
    return {
        "schema": "hepta.hia.current-native-worker-member-relation.v1",
        "kind": kind,
        "declared_members": len(rows),
        "native_role_count": len(roles),
        "ordered_native_members": native,
        "required_other_products": external,
        "complete_member_declaration_sha256": sha256(member_plan).hexdigest(),
        "full_worker_ready": False,
    }
