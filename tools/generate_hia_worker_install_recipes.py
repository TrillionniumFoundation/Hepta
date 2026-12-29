"""Author all seventeen current-source native Worker installation stages.

The owner keeps HIASTD01/HIAWOP03 and its original phase order. Manifest
requests use the source-bound HIAWMF04 author. Helpers, scheduling, identity,
capsules, entry, MCP aliases, workspace aliases, and Service bindings all
remain native DAG operations with explicit input and publication contracts.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import os
import stat
from hashlib import sha256
import json
from pathlib import Path
import struct
from tools.generate_hia_worker_install_owner import STAGES
from tools.generate_hia_worker_install_bind import PROFILE_IMAGES, REFERENCES
from tools.hia_worker_installation_declarations import (
    protocol as selected_protocol, PROTOCOLS, RELEASE_ALIASES, ALL_WORKSPACE_ALIASES,
)
from tools.hia_native_worker_recipe import (
    NativeWorkerRecipe, MAX_NODES, MAX_HANDLES, MAX_ARGUMENTS, MAX_RECIPE_BYTES,
    capsule, relative_name,
)
from tools.hia_native_worker_capsule_roles import KINDS
from tools.hia_current_worker_manifest import (
    REQUEST_MAGIC, SOURCE_PATH, TABLE_PATH, validate_model,
    recipes as manifest_recipes,
)
from tools.hia_worker_install_recipe_admission import decode_installation_recipe

ROOT = Path(__file__).resolve().parents[1]
BOOT = "examples/hia_bootstrap/"
SCHEMA = "hepta.hia.current-native-worker-installation-recipes.v1"
FALSE_FLAGS = dict(native_execution=False, complete_worker_authority=False,
    worker_release_qualified=False, installed_execution_qualified=False,
    request_recovery_qualified=False)


def recipe_path(number, kind):
    selected = selected_protocol(number)
    if type(kind) is not str or kind not in STAGES:
        raise ValueError("unknown original Worker installation stage")
    return BOOT + selected.install_stem + "_" + kind + ".hiastd"


class WorkerRecipe(NativeWorkerRecipe):
    def __init__(self, model, protocol="03"):
        validate_model(model)
        self.protocol = selected_protocol(protocol)
        self.model = model
        self.manifest_counts = {(r.mode, r.role): len(r.pieces) for r in manifest_recipes(model)}
        super().__init__()

    def node(self, operation, args=(), payload=b""):
        if operation in (10, 23):
            if (type(operation) is not int or type(args) not in (tuple, list)
                    or len(args) > MAX_ARGUMENTS
                    or any(type(v) is not int or not 0 <= v < 1 << 64 for v in args)
                    or type(payload) is not bytes or len(payload) > MAX_RECIPE_BYTES
                    or len(self.nodes) >= MAX_NODES):
                raise ValueError("native installation extension shape or budget differs")
            if operation == 10 and (len(args) != 8 or tuple(args[:2]) != (2, 3) or payload):
                raise ValueError("complete installed-entry ELF relation required")
            if operation == 23 and (self.protocol.number != "03" or len(args) != 3):
                raise ValueError("original protocol-03 release alias required")
            self.nodes.append((operation, 0, tuple(args), payload))
            return 0
        return super().node(operation, args, payload)

    def binary(self):
        raw = super().binary()
        decode_installation_recipe(raw)
        return raw

    def publish_release_alias(self, source, name, value, mode, expected):
        if ((source, name, mode) not in (*RELEASE_ALIASES, *ALL_WORKSPACE_ALIASES)
                or not expected):
            raise ValueError("unregistered original native release alias")
        self.node(23, (value, mode, expected), source.encode("ascii") + b"\0" + name.encode("ascii"))
        self.published.append(name)

    def manifest(self, mode, role, *parts):
        if (type(mode) is not int or type(role) is not int
                or self.manifest_counts.get((mode, role)) != len(parts)):
            raise ValueError("complete current manifest role and pieces required")
        if not hasattr(self, "framer"):
            self.framer = self.leaf(Path(SOURCE_PATH).name)
        if not hasattr(self, "tables"):
            self.tables = self.source(TABLE_PATH)
        return self.run(self.framer, self.wire(REQUEST_MAGIC,
            (mode, role, len(parts) + 1), (*parts, self.tables)))

    def identity(self, mode, *parts):
        if type(mode) is not int or mode not in (1, 2):
            raise ValueError("unknown native identity mode")
        if not hasattr(self, "identity_leaf"):
            self.identity_leaf = self.leaf("source_worker_install_identity.hepta")
        return self.run(self.identity_leaf, self.wire(b"HIAWID01", (mode, len(parts)), parts))

    def hex(self, view):
        return self.identity(2, view)

    def hexdigest(self, view):
        return self.hex(self.digest(view))

    def zjoin(self, parts):
        return self.concat(*(item for i, part in enumerate(parts)
            for item in ((self.literal(b"\0"), part) if i else (part,))))

    def compiler(self):
        return self.import_product("selfhost.image.bin")

    def inventory(self):
        return self.import_product("worker-source-inventory.bin")


def helpers(r,m):
    r.compile_paths([h['source'] for h in m['helpers']]);manifests=[]
    for h in m['helpers']:
        source,image=r.source_views[h['source']],r.compiled[h['source']]
        value=r.manifest(1,h['role'],source,image,r.compiler());manifests.append(value)
        if h['installed']:
            r.node(8,(image,r.import_product(h['image_path'])))
            r.node(8,(value,r.import_product(h['name']+'-manifest.json')))
        else:
            r.publish(h['name']+'/'+h['image_path'],image)
            r.publish(h['name']+'/manifest.json',value)
    r.publish('helpers.json',r.manifest(2,0,r.package(),*manifests))

def report(r,m):
    source_paths=['examples/hia_bootstrap/worker_report.hepta','examples/hia_bootstrap/json_wire.hepta'];r.compile_paths(source_paths);manifests=[]
    for i,(name,protocol,path) in enumerate(zip(('policy','wire'),('worker-report','json-wire'),source_paths),1):
        image=r.compiled[path];manifest=r.manifest(3,i,r.source_views[path],image,r.compiler());manifests.append(manifest)
        r.publish('report/'+name+'/'+protocol+'.image.bin',image);r.publish('report/'+name+'/manifest.json',manifest)
    bundle=r.manifest(4,0,*manifests);r.publish('report/manifest.json',bundle)
    r.publish('report.json',r.manifest(5,0,r.import_product('helpers.json'),bundle))

def scheduler(r,family):
    paths=[u['source'] for u in family['units']]
    policy='examples/hia_bootstrap/continuation_policy.hepta'
    r.compile_paths(paths+[policy]);manifests=[];images=[]
    for unit in family['units']:
        source,image=r.source_views[unit['source']],r.compiled[unit['source']];images.append(image)
        manifest=r.manifest(6,unit['role'],source,image,r.compiler());manifests.append(manifest)
        base=family['name']+'/policy/'+unit['name']+'/'
        r.publish(base+unit['image_path'],image);r.publish(base+'manifest.json',manifest)
    abi=r.source(family['abi_source']);bundle=r.manifest(7,family['role'],abi,r.compiler(),*manifests)
    r.publish(family['name']+'/policy/manifest.json',bundle)
    frame=r.manifest(10,family['role'],abi,r.compiled[policy],*images)
    packer_source=r.source('examples/hia_bootstrap/continuation_inprocess_packer.hepta')
    magic=b'HIAWCP01'
    wire=r.concat(r.literal(magic),r.length(packer_source),packer_source,frame)
    aggregate=r.run(r.leaf('source_worker_continuation_pack.hepta'),wire)
    r.publish(family['name']+'/continuation.image.bin',aggregate)
    manifest=r.manifest(8,family['role'],bundle,r.compiler(),aggregate,r.inventory())
    r.publish(family['name']+'/inprocess-manifest.json',manifest)

def profile(r,m):
    scheduler_manifests=[r.import_product(f['name']+'/inprocess-manifest.json') for f in m['families']]
    scheduling=r.manifest(9,0,r.import_product('report.json'),*scheduler_manifests,r.inventory());r.publish('schedulers.json',scheduling)
    refs=[]
    for name,path in REFERENCES:
        product=Path(path).name;raw=r.import_product(product);refs.append(raw)
        if name!='journal_cost':r.publish(path,raw,0o500)
    if 'native_source_authority' not in m:
        raise ValueError('native Worker requires its complete physical source authority')
    value=r.bind(1,0,r.package(),scheduling,*(r.import_product(name) for _,name,_ in PROFILE_IMAGES),*refs)
    r.publish('worker.json',value)

def identity(r,m):
    identity_table=r.source('examples/hia_bootstrap/worker_install_identity_paths.hiastd')
    worker_pin=r.identity(1,r.inventory(),identity_table)
    parts=[]
    from tools.hia_native_worker_source_authority import BACKEND_DOMAIN
    parts.extend((r.literal(BACKEND_DOMAIN),worker_pin,r.literal(b'\0')))
    # The current helper authority has no machine-encoding selector.
    parts.append(r.literal(b'native-machine-encoding\0\0'))
    plan=r.concat(r.hexdigest(r.source('examples/hia_bootstrap/machine_plan.hepta')),r.literal(b':'),r.hexdigest(r.import_product('machine-plan.image.bin')))
    parts.extend((r.literal(b'native-machine-plan\0'),plan,r.literal(b'\0')))
    for family in m['families'][1:]:
        continuation_sources=(family.get('continuation_resources',m['continuation_resources'])
                              +family.get('continuation_runtime',m['continuation_runtime']))
        continuation_pins=[r.hexdigest(r.source(p)) for p in continuation_sources]
        kind=family['name'];abi=r.source(family['abi_source'])
        parts.extend((r.literal((kind+'-abi').encode()+b'\0'),abi,r.literal(b'\0')))
        values=[r.literal(family.get('implementation_label','native-'+kind+'-v1').encode()),r.hexdigest(abi),r.hexdigest(r.import_product(kind+'/policy/manifest.json'))]
        for unit in family['units']:
            values.extend((r.literal(unit['source'].encode()),r.hexdigest(r.source(unit['source'])),r.hexdigest(r.import_product(kind+'/policy/'+unit['name']+'/'+unit['image_path']))))
        continuation=r.zjoin([r.literal(family.get('continuation_schema','hepta.hia.native-continuation-inprocess.v1').encode()),r.hexdigest(r.import_product(kind+'/inprocess-manifest.json')),r.hexdigest(r.import_product(kind+'/continuation.image.bin')),*continuation_pins])
        values.append(r.hex(continuation))
        parts.extend((r.literal(('native-'+kind).encode()+b'\0'),r.zjoin(values),r.literal(b'\0')))
    backend=r.digest(r.concat(*parts));catalog=r.digest(r.source('docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'));profile=r.digest(r.import_product('worker.json'))
    pins=r.concat(catalog,backend,worker_pin,profile);r.retain('worker-identity-pins.bin',pins)

def entry(r,m):
    policy='examples/hia_bootstrap/installed_worker_entry.hepta';r.compile_paths([policy])
    config=r.bind(3,0,r.import_product('worker.json'),r.import_product('evaluate-full-worker-capsule.bin'),r.import_product('hia-agent-evaluate-full-launcher'),r.import_product('worker-identity-pins.bin'),r.import_product('worker-roots.bin'),r.package())
    code=r.concat(r.compiled[policy],config,r.length(config));wire=r.concat(r.literal(b'HIAWEP01'),r.length(code),code)
    elf=r.run(r.import_product('hia-installed-worker-entry-pack'),wire,0)
    packer=r.source('examples/hia_bootstrap/installed_worker_entry_packer.hepta');adapter=r.source('tools/hia_installed_worker_entry.S')
    instructions=r.literal((struct.pack('<Q',1)+b'\xe8')*3)
    r.node(10,(2,3,elf,code,packer,adapter,r.q(0,0,0),instructions))
    bridge=r.import_product('hia-mcp-job-bridge')
    r.publish('controller/hia-mcp-job-bridge',bridge,0o500,r.digest(bridge))
    r.publish('hia-agent-worker',elf,0o500)
    if r.protocol.number == '03':
        from tools.generate_hia_worker_install_mcp_profile import publish_default_mcp
        publish_default_mcp(r, current=True)
        from tools.generate_hia_worker_install_workspace import publish_workspace, publish_scalar_workspace
        publish_scalar_workspace(r)
        publish_workspace(r)


def recipes(model, *, protocol="03"):
    validate_model(model)
    selected_protocol(protocol)
    result = {}
    for kind in STAGES:
        r = WorkerRecipe(model, protocol)
        if kind == "helpers":
            helpers(r, model)
        elif kind == "report":
            report(r, model)
        elif kind == "profile":
            profile(r, model)
        elif kind == "identity":
            identity(r, model)
        elif kind == "entry":
            entry(r, model)
        elif kind == "service_slot_lease":
            from tools.generate_hia_worker_install_service_slot_lease import service_slot_lease
            service_slot_lease(r, model)
        elif kind.replace("_", "-") in KINDS:
            capsule(r, kind.replace("_", "-"))
        else:
            families = [f for f in model["families"] if f["module"] == kind]
            if len(families) != 1:
                raise ValueError("original installation stage has no unique current family")
            scheduler(r, families[0])
        r.release_dead_views()
        raw = r.binary()
        plan = decode_installation_recipe(raw)
        if plan["remaining_handles"]:
            raise ValueError("native stage retains an unowned temporary view")
        result[kind] = r
    if tuple(result) != STAGES:
        raise ValueError("complete original seventeen-stage domain required")
    return result


def requirements(model):
    result, prior, external = [], set(), set()
    for kind, r in recipes(model).items():
        raw = r.binary()
        p = decode_installation_recipe(raw)
        for name in p["imports"]:
            if name not in prior:
                external.add(name)
        if prior.intersection(p["outputs"]):
            raise ValueError("two native installation stages publish the same path")
        prior.update(p["outputs"])
        result.append(dict(kind=kind, path=recipe_path("03", kind),
            bytes=len(raw), sha256=sha256(raw).hexdigest(), nodes=len(p["nodes"]),
            handles=p["handles"], source_paths=sorted({path for _, path in p["captures"]}),
            imports=list(p["imports"]), outputs=list(p["outputs"]), **FALSE_FLAGS))
    return dict(schema=SCHEMA, owner_protocol="HIAWOP03", recipe_protocol="HIASTD01",
        manifest_protocol=REQUEST_MAGIC.decode("ascii"), stages=result,
        required_initial_products=sorted(external), **FALSE_FLAGS)


def bind_stage_order(model, initial_products):
    if (type(initial_products) not in (tuple, list) or not initial_products
            or any(type(n) is not str for n in initial_products)
            or len(initial_products) != len(set(initial_products))):
        raise ValueError("complete explicit initial product domain required")
    for name in initial_products:
        relative_name(name, maximum=127)
    report = requirements(model)
    available = set(initial_products)
    for stage in report["stages"]:
        missing = sorted(set(stage["imports"]) - available)
        if missing:
            raise ValueError("native installation input absent before " + stage["kind"] + ": " + repr(missing))
        available.update(stage["outputs"])
    return report


def render(capture, context):
    from tools import hia_current_worker_manifest as manifest
    source, table, spec, stats, generated = manifest.render(capture, context)
    model = spec["sources"]
    root, rows, _ = manifest.core_inputs(capture, context)
    pins = {}
    dependencies = (
        "tools.generate_hia_worker_install_recipes", "tools.generate_hia_worker_install_owner",
        "tools.generate_hia_worker_install_bind", "tools.generate_hia_worker_install_workspace",
        "tools.generate_hia_worker_install_service_slot_lease",
        "tools.generate_hia_worker_install_mcp_profile", "tools.hia_worker_install_recipe_admission",
        "tools.hia_native_worker_recipe", "tools.hia_native_worker_capsule_roles",
        "tools.hia_worker_installation_declarations",
    )
    for name in dependencies:
        manifest._current_import(capture, root, rows, name, pins)
    from tools.generate_hia_worker_install_bind import render as bind_render
    binder, binder_stats = bind_render("03")
    if manifest._current(capture, root, rows,
            BOOT + "source_worker_install_bind.hepta", pins) != binder.encode():
        raise ValueError("current binding source differs from the complete current author")
    products = {SOURCE_PATH: source.encode(), TABLE_PATH: table, **generated}
    report = requirements(model)
    authority = model["native_source_authority"]["source_pins"]
    for kind, recipe in recipes(model).items():
        plan = decode_installation_recipe(recipe.binary())
        for _, name in plan["captures"]:
            if name not in authority and name not in products:
                raise ValueError("current installation source is absent from its exact authority: " + name)
        products[recipe_path("03", kind)] = recipe.binary()
    capture.close()
    report.update(core=context["core"], native_manifest=spec,
        manifest_stats=stats, binder_stats=binder_stats,
        authoring_source_pins=pins,
        products={name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                  for name, raw in sorted(products.items())})
    return products, report


@contextmanager
def output_directory(target, core_root=ROOT, *, check=False):
    """Bind a new or existing empty external directory; never replace an entry."""
    target, core_root = Path(target), Path(core_root)
    if (type(check) is not bool or not target.is_absolute()
            or target.parent.resolve(strict=True) != target.parent
            or core_root.resolve(strict=True) != core_root
            or target == core_root or core_root in target.parents or target in core_root.parents):
        raise ValueError("canonical external native-author directory required")
    if target.is_symlink():
        raise ValueError("native-author directory must not be a symbolic link")
    if not target.exists():
        if check:
            raise ValueError("checked native-author directory is absent")
        target.mkdir(mode=0o700)
    before = target.lstat()
    if (not stat.S_ISDIR(before.st_mode) or before.st_uid != os.geteuid()
            or stat.S_IMODE(before.st_mode) & 0o7022
            or stat.S_IMODE(before.st_mode) & 0o700 != 0o700
            or target.resolve(strict=True) != target):
        raise ValueError("owned private ordinary native-author directory required")
    identity = lambda value: tuple(getattr(value, name) for name in
        ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid"))
    fd = os.open(target, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        if identity(os.fstat(fd)) != identity(before):
            raise ValueError("native-author directory changed during open")
        if not check and os.listdir(fd):
            raise ValueError("native-author output directory must be empty")
        yield target
    finally:
        try:
            if identity(os.fstat(fd)) != identity(before) or identity(target.lstat()) != identity(before):
                raise ValueError("native-author directory identity changed")
        finally:
            os.close(fd)


def main(argv=None):
    from tools.generate_hia_current_worker_capsule_recipes import Capture, json_bytes
    from tools.generate_hia_current_worker_manifest import write_new
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--context", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--check", action="store_true")
    a = p.parse_args(argv)
    capture = Capture()
    try:
        raw_context = capture.read(a.context)
        products, report = render(capture, json_bytes(raw_context))
        report["context_sha256"] = sha256(raw_context).hexdigest()
        blobs = {Path(name).name: raw for name, raw in products.items()}
        if len(blobs) != len(products):
            raise ValueError("native stage output basenames collide")
        blobs["REPORT.json"] = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
        with output_directory(a.output, ROOT, check=a.check) as target:
            if a.check:
                if {x.name for x in target.iterdir()} != set(blobs):
                    raise ValueError("complete native author output domain differs")
                for name, raw in blobs.items():
                    if capture.read(target / name) != raw:
                        raise ValueError("native installation author output differs: " + name)
            else:
                for name, raw in blobs.items():
                    write_new(target / name, raw)
        capture.close()
        print(json.dumps(dict(status="CHECKED" if a.check else "AUTHORED", stages=len(STAGES), **FALSE_FLAGS), sort_keys=True))
        return 0
    finally:
        capture.close()


if __name__ == "__main__":
    raise SystemExit(main())
