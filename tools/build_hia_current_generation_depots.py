"""Construct current generation depots with all original root comparisons."""
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
import fcntl,gzip,json,os,resource,stat,struct,subprocess,sys,time,traceback
from pathlib import Path
SOURCE=Path(__file__).resolve().parents[1]
if __package__ in (None,""):sys.path.insert(0,str(SOURCE))
from tools import hia_current_depot_catalogs as depots
from tools import hia_prepare_admission_release_successor as prepare_relation
from tools import generate_hia_generation_identity_catalog as catalog_author
RELEASE_DAGS = ["safe","constructor","core","additional","helper_extensions","agent_helpers","core_companions","controller","runtime","value","value_extension","llvm_engine","llvm_budget","llvm_public","proof","background_core","background_rank","generation_sidecar","generation_frontend","generation_prepare","generation_root","service_slot_lease","service_slot_lease_entry","ndu_evaluator","carrier_policies","collection","native_wheel","job_control_v1","typed_coordinator_v6","public_selfhost"]
from tools.hia_native_toolchain_binding import parse_graph,encode_graph,_capture_names
BASE_PUBLIC="a8c77836931c0c40820513c074677f539fbeff44"
SELF="tools/build_hia_current_generation_depots.py"
BOOT="examples/hia_bootstrap/"
CATALOG="docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json"
CATALOG_SOURCE=BOOT+"generation_component_identity_catalog.hepta"
ROOT_GRAPH=BOOT+"release_stage_generation_root.hiastd"
ROOT_PIN={"bytes":107716,"sha256":"372ea4e16d9465f70e1251503eb6c95d595263d5076b1418168f55435c20d208"}
CURRENT_PREPARE={"bytes":5632784,"sha256":"7cab9a6cd7f860a3cda0edc0e2c3d0a08c3ab78f7a73413c5fe88c36074ee3f7"}
HISTORICAL_PREPARE={"bytes":5612304,"sha256":"957af082da5810869c502d97a3022b0ecf1fb83d7f6d614aca86bb99916541ab"}
COMPILER_PIN={"bytes":646696,"sha256":"cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03"}
BUILDER_PIN={"bytes":819827,"sha256":"a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb"}
LIMIT=1830
PER_CALL=120
TARGETS={"generation_root":{
 "prepare_import":300,"component_catalog_source":10,"component_catalog_flat":22,"component_catalog_json":867,
 "proof_catalog_source":5,"proof_catalog_flat":17,"constructor_catalog_source":115,"constructor_catalog_flat":127,
 "global_packet":1045,"global_object":1050,"global_capsule_packet":1063,"global_capsule":1068,
 "background_packet":1129,"background_object":1134,"background_capsule_packet":1139,"background_capsule":1144,
 "root_packet":1255,"root_object":1260,"root_image":1272}}
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
captured,report,PINS={},{},{}
OUT=started=compiler=builder=None
def need(ok,reason):
 if not ok:raise ValueError("current generation depots: "+reason)
def pin(raw):
 need(type(raw)is bytes,"complete immutable bytes required")
 return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def canonical(value):
 return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def read(path):
 path=Path(path);fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  st=os.fstat(fd)
  need(stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size<=64<<20,"bounded regular input required: "+str(path))
  raw=b"".join(os.pread(fd,min(1<<20,st.st_size-i),i)for i in range(0,st.st_size,1<<20))
  stamp=lambda s:tuple(getattr(s,k)for k in FIELDS)
  identity=stamp(st)
  need(len(raw)==st.st_size and identity==stamp(os.fstat(fd))==stamp(path.lstat()),"physical input drift: "+str(path))
  old=captured.get(str(path))
  need(old is None or old==(raw,identity),"recaptured input differs: "+str(path))
  captured[str(path)]=raw,identity
  return raw
 finally:os.close(fd)

def save():
 report["elapsed_seconds"]=time.monotonic()-started
 (OUT/"report.json").write_bytes(canonical(report))

def retain(raw):
 identity=pin(raw);path=OUT/"native-cas"/(identity["sha256"]+".gz")
 if path.exists():need(gzip.decompress(path.read_bytes())==raw,"native evidence content differs")
 else:
  with path.open("xb")as stream:stream.write(gzip.compress(raw,compresslevel=3,mtime=0))
 return identity

def run(label,image,argv,wire):
 need(image[:4]==b"\x7fELF" and len(image)<=64<<20 and len(wire)<=64<<20,"bounded native call required")
 remaining=LIMIT-(time.monotonic()-started)
 need(remaining>0,"original construction budget exceeded")
 folder=OUT/"calls"/("%04d"%len(report["native_calls"]));folder.mkdir()
 fd=os.memfd_create("hia-current-depot-construction",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
 try:
  at=0
  while at<len(image):
   n=os.write(fd,image[at:]);need(n>0,"short executable write");at+=n
  fcntl.fcntl(fd,getattr(fcntl,"F_ADD_SEALS",1033),15)
  need(fcntl.fcntl(fd,getattr(fcntl,"F_GET_SEALS",1034))==15,"executable seals missing")
  begin=time.monotonic()
  with (folder/"stdout.bin").open("xb")as out,(folder/"stderr.bin").open("xb")as err:
   result=subprocess.run(["/proc/self/fd/"+str(fd),*argv],input=wire,stdout=out,stderr=err,pass_fds=(fd,),cwd=OUT,env={"PATH":""},timeout=min(PER_CALL,remaining))
  elapsed=time.monotonic()-begin
  need(os.pread(fd,len(image),0)==image and fcntl.fcntl(fd,getattr(fcntl,"F_GET_SEALS",1034))==15,"sealed image drift")
 finally:os.close(fd)
 need((folder/"stdout.bin").stat().st_size<=64<<20 and (folder/"stderr.bin").stat().st_size<=1<<20,"native output extent differs")
 stdout,stderr=(folder/"stdout.bin").read_bytes(),(folder/"stderr.bin").read_bytes()
 row={"ordinal":len(report["native_calls"]),"label":label,"image":retain(image),"argv":list(argv),"stdin":retain(wire),"stdout":retain(stdout),"stderr":retain(stderr),"returncode":result.returncode,"elapsed_seconds":elapsed,"sealed_memfd":True,"environment":{"PATH":""},"per_call_limit_seconds":PER_CALL}
 report["native_calls"].append(row);(folder/"call.json").write_bytes(canonical(row));save()
 need(result.returncode==0 and stderr==b"","actual native call failed: "+label)
 return stdout


def named(rows, tag=b'HIANAM01'):
    need(1 <= len(rows) <= 128 and len({name for name, _ in rows}) == len(rows), 'named inventory differs')
    return tag + struct.pack('<Q', len(rows)) + b''.join(
        struct.pack('<2Q', len(name.encode('ascii')), len(raw)) + name.encode('ascii') + raw
        for name, raw in rows)

def compiled_members(raw, rows):
    need(raw[:8] == b'HIAREL01' and len(raw) >= 24, 'native source bundle magic differs')
    count, reserved = struct.unpack_from('<2Q', raw, 8)
    need(count == 2 * len(rows) and reserved == 0, 'complete native source bundle inventory differs')
    members = {}
    at = 24
    for _ in range(count):
        need(at + 24 <= len(raw), 'truncated bundle')
        n, mode, extent = struct.unpack_from('<3Q', raw, at)
        at += 24
        need(1 <= n <= 127 and mode == 0o400 and 0 < extent <= 1 << 20
             and at + n + extent <= len(raw), 'bundle member extent/mode differs')
        name = raw[at:at+n].decode('ascii')
        at += n
        need(name not in members, 'duplicate native bundle member')
        members[name] = raw[at:at+extent]
        at += extent
    expected = {n for n, _ in rows} | {n + '.bin' for n, _ in rows}
    need(at == len(raw) and set(members) == expected
         and all(members[n] == value for n, value in rows), 'native source capture or inventory differs')
    return [(name, members[name + '.bin']) for name, _ in rows]

def kit_objects(raw):
    need(len(raw) > 240 and raw[:4] == b'\x7fELF', 'complete native kit required')
    extent, one, two, three, a, b, c, magic = struct.unpack_from('<7Q8s', raw, len(raw)-64)
    sizes, sites = (one, two, three), (a, b, c)
    prefix = extent - sum(sizes)
    need(magic == b'HIAKIMG1' and extent == len(raw)-64 and prefix >= 176
         and struct.unpack_from('<2Q', raw, 96) == (extent, extent)
         and len(set(sites)) == 3 and all(0 < n <= 1 << 20 for n in sizes), 'native kit framing differs')
    images = []
    at = prefix
    for size, site in zip(sizes, sites, strict=True):
        need(176 < site <= prefix-4 and raw[site-1] == 0xe8
             and site + 4 + struct.unpack_from('<i', raw, site)[0] == at, 'native kit call target differs')
        images.append(raw[at:at+size])
        at += size
    return images

def operands(op, args):
    if op in (1, 11, 12):
        return ()
    if op in (2, 3, 4, 13, 15, 17):
        return args[:1]
    if op == 6:
        return args[0], args[2]
    if op in (7, 8, 16):
        return args
    raise ValueError('unexpected original graph operation')


class Graph:
    def __init__(self, stage, raw, overrides, imports, label, discover=False):
        self.stage, self.raw, self.overrides, self.imports = stage, raw, overrides, imports
        self.label, self.discover = label, discover
        self.published, self.nodes = parse_graph(raw)
        need(encode_graph(self.published, self.nodes) == raw and self.published == PINS[stage][3]
             and len(self.nodes) == PINS[stage][2], 'complete graph shape differs')
        self.defs, self.users = {}, {}
        for index, (op, handle, args, payload) in enumerate(self.nodes):
            if handle:
                need(handle not in self.defs, 'duplicate graph handle')
                self.defs[handle] = index, op, args, payload
            for parent in operands(op, args):
                if parent:
                    need(parent in self.defs and self.defs[parent][0] < index, 'graph operand order differs')
                    self.users.setdefault(parent, []).append(index)
        self.allowed = {}
        for role, target in TARGETS.get(stage, {}).items():
            for view_op, field in ((13, 'sha256'), (17, 'bytes')):
                views = [(index, h) for index, (op,h,a,p) in enumerate(self.nodes)
                         if op == view_op and a == (target,) and not p]
                need(len(views) == 1, 'one original complete product view required')
                view_index, view = views[0]
                found = []
                for index in self.users[view]:
                    op, h, args, payload = self.nodes[index]
                    if op != 8:
                        need(field == 'bytes' and op == 16
                            and not payload and args.count(view) == 1,
                            'unexpected complete actual-length data consumer')
                        continue
                    need(op == 8 and h == 0 and not payload and len(args) == 2
                         and args.count(view) == 1, 'product view has non-comparison consumer')
                    found.append(args[1-args.index(view)])
                need(len(set(found)) == 1, 'original product view selects different literals')
                literal = found[0]
                i, op, args, payload = self.defs[literal]
                need(op == 12 and args == () and len(payload) == (32 if field == 'sha256' else 8),
                     'original product literal shape differs')
                for index in self.users[literal]:
                    op, h, args, p = self.nodes[index]
                    need((op == 8 and h == 0 and not p and args in ((view,literal),(literal,view)))
                         or (op == 7 and h == 0 and field == 'sha256' and args == (target,literal)),
                         'product literal has an extra data consumer')
                need(literal not in self.allowed, 'overlapping product identity literals')
                self.allowed[literal] = {'node': i, 'handle': literal, 'subject': target,
                    'role': role, 'field': field, 'view': view, 'view_node': view_index,
                    'consumers': self.users[literal], 'before_hex': payload.hex()}
        self.values, self.bundles, self.capture_rows = {}, {}, {}
        self.changes, self.comparisons, self.publications = {}, [], {}
        self.composer = None

    def source(self, name):
        physical = read(SOURCE / name)
        return self.overrides.get(name, physical)

    def _composer(self):
        if self.composer is None:
            names = [('source_build_policy.hepta', 'source_release_kit.hepta'),
                     ('selfhost.hepta', 'selfhost.hepta'), ('source_build_packer.hepta', 'source_build_packer.hepta')]
            rows = [(a, self.source(BOOT+p)) for a,p in names]
            compiled = run(self.label+':composer-sources', builder, ['sources'], named(rows))
            compiled_members(compiled, rows)
            self.composer = run(self.label+':composer-pack', builder, ['pack'], compiled)
        return self.composer

    def value(self, handle):
        if handle in self.values:
            return self.values[handle]
        index, op, args, payload = self.defs[handle]
        if op == 1:
            rows = [(alias, self.source(path)) for alias,path in _capture_names(payload)]
            self.capture_rows[handle] = rows
            tag = struct.pack('<Q', args[0])
            need(tag in (b'HIANAM01', b'HIARAW01', b'HIAKOBJ1'), 'unregistered capture tag')
            if tag == b'HIARAW01':
                need(len(rows) == 1, 'one complete raw source required')
                raw = rows[0][1]
            else:
                raw = named(rows, tag)
        elif op == 2:
            wire = self.value(args[0]); rows = self.capture_rows[args[0]]
            raw = run(self.label+':node-'+str(index)+':sources', builder, ['sources'], wire)
            self.bundles[handle] = compiled_members(raw, rows)
        elif op == 3:
            wire = self.value(args[0]); rows = self.capture_rows[args[0]]
            raw = run(self.label+':node-'+str(index)+':kit', self._composer(), ['build'], wire)
            self.bundles[handle] = [(name,image) for (name,_),image in zip(rows,kit_objects(raw),strict=True)]
        elif op == 4:
            parent, ordinal, image = args
            self.value(parent)
            rows = self.bundles[parent] if image else self.capture_rows[parent]
            need(0 <= ordinal < len(rows), 'source/image ordinal differs')
            raw = rows[ordinal][1]
        elif op == 6:
            image, operation, wire = args
            need(operation in (0,2,3), 'native operation domain differs')
            raw = run(self.label+':node-'+str(index)+':run', self.value(image),
                      {0: [], 2: ['pack'], 3: ['build']}[operation], self.value(wire))
        elif op == 11:
            name = payload.decode('ascii')
            if name == 'hia-source-build':
                raw = builder
            elif name == 'selfhost.image.bin':
                raw = compiler
            else:
                raw = self.imports.product(name)
        elif op == 12:
            raw = payload
        elif op == 13:
            raw = sha256(self.value(args[0])).digest()
        elif op == 15:
            original = self.value(args[0]); start, size = args[1:]
            size = len(original)-start if size == (1 << 64)-1 else size
            need(0 <= start <= len(original) and 0 <= size <= len(original)-start, 'bounded original view differs')
            raw = original[start:start+size]
        elif op == 16:
            raw = b''.join(self.value(h) for h in args)
        elif op == 17:
            raw = struct.pack('<Q', len(self.value(args[0])))
        else:
            raise ValueError('unexpected original value operation')
        need(type(raw) is bytes and len(raw) <= 64 << 20, 'complete graph value exceeds original limit')
        self.values[handle] = raw
        return raw

    def compare(self, index, args):
        left, right = (self.value(h) for h in args)
        matched = left == right
        if not matched:
            literals = [h for h in args if h in self.allowed]
            need(self.discover and len(literals) == 1, 'unreviewed original comparison failure: '+self.stage+':'+str(index))
            literal = literals[0]
            row = self.allowed[literal]
            need(args[1-args.index(literal)] == row['view'], 'changed assertion selects another product')
            actual = self.value(row['view'])
            need(len(actual) == len(self.value(literal)), 'identity literal extent changed')
            need(literal not in self.changes or self.changes[literal]['after_hex'] == actual.hex(),
                 'same identity literal selects different actual values')
            self.changes[literal] = dict(row, after_hex=actual.hex())
        self.comparisons.append({'node': index, 'args': list(args), 'matched': matched,
                                 'left': pin(left), 'right': pin(right)})

    def execute(self):
        for index, (op, handle, args, payload) in enumerate(self.nodes):
            if handle:
                self.value(handle)
            elif op == 8:
                self.compare(index, args)
            elif op == 7:
                product = self.value(args[0]); expected = self.value(args[1])
                matched = sha256(product).digest() == expected
                need(matched or (self.discover and args[1] in self.changes
                    and bytes.fromhex(self.changes[args[1]]['after_hex']) == sha256(product).digest()),
                    'original publication digest differs')
                name = payload.decode('ascii')
                need(name not in self.publications, 'duplicate original publication')
                self.publications[name] = product
            else:
                raise ValueError('unregistered original statement')
        need(len(self.publications) == self.published, 'complete original publication count differs')
        return self.publications

    def proposed(self):
        nodes = list(self.nodes)
        for row in self.changes.values():
            index = row['node']
            op, handle, args, payload = nodes[index]
            need(op == 12 and handle == row['handle'] and args == () and payload.hex() == row['before_hex'],
                 'original literal changed before proposal')
            nodes[index] = op, handle, args, bytes.fromhex(row['after_hex'])
        raw = encode_graph(self.published, nodes)
        need(len(raw) == len(self.raw) and all(a[:3] == b[:3] and (i in {r['node']for r in self.changes.values()} or a == b)
            for i,(a,b) in enumerate(zip(self.nodes,nodes,strict=True))), 'proposal changed an execution or unrelated assertion')
        return raw

    def observation(self):
        return {'graph': pin(self.raw), 'nodes': len(self.nodes), 'original_publications': self.published,
            'comparisons': self.comparisons, 'literal_edits': sorted(self.changes.values(),key=lambda r:r['node']),
            'subjects': {role: pin(self.value(h)) for role,h in TARGETS.get(self.stage, {}).items()},
            'publications': {name: pin(raw) for name,raw in self.publications.items()},
            'native_recipe_qualification_claimed': False}



def git(*args):
 return subprocess.check_output(["/usr/bin/git","-c","core.fsmonitor=false",*args],cwd=SOURCE,env=dict(os.environ,GIT_NO_LAZY_FETCH="1",GIT_CONFIG_NOSYSTEM="1"),timeout=30)

def source_state():
 need(git("status","--porcelain","--untracked-files=all")==b"","clean complete source checkout required")
 return {"commit":git("rev-parse","HEAD").decode().strip(),"tree":git("rev-parse","HEAD^{tree}").decode().strip()}

class Registry:
 def __init__(self,raws,external=None):
  self.raws=raws;self.external=dict(external or {});self.graphs={};self.products={};self.active=set();self.publishers={}
  for stage,raw in raws.items():
   _,nodes=parse_graph(raw)
   for index,(op,handle,args,payload)in enumerate(nodes):
    if op==7:
     name=payload.decode("ascii")
     need(name not in self.publishers,"one explicit publication producer required: "+name)
     self.publishers[name]=(stage,index,args)
 def graph(self,stage):
  if stage not in self.graphs:
   self.graphs[stage]=Graph(stage,self.raws[stage],{},self,"dependency:"+stage)
  return self.graphs[stage]
 def product(self,name):
  if name in self.external:return self.external[name]
  if name in self.products:return self.products[name]
  need(name in self.publishers and name not in self.active,"finite registered product dependency required: "+name)
  self.active.add(name)
  try:
   stage,index,args=self.publishers[name]
   graph=self.graph(stage);raw=graph.value(args[0])
   need(args[1] and graph.value(args[1])==sha256(raw).digest(),"complete dependency publication identity differs: "+name)
   self.products[name]=raw
   destination=OUT/"dependency-products"/name
   destination.write_bytes(raw)
   report["dependencies"][name]={"stage":stage,"publication_node":index,"complete_product":retain(raw),"evaluated_value_handles":sorted(graph.values),"whole_dependency_dag_executed":False}
   save();return raw
  finally:self.active.remove(name)

def catalog_for(prepare):
 before=read(SOURCE/CATALOG);source=read(SOURCE/CATALOG_SOURCE)
 need(pin(before)=={"bytes":3370,"sha256":"33768fc7bed022c4448544690b9cb1c4f553fd9de46e818a264715b30f7b671c"},"complete previous component catalog differs")
 baseline=catalog_author.parse(before)
 need(canonical(baseline)==before and len(baseline["components"])==7,"canonical seven-component domain required")
 render=lambda value:catalog_author.render_assembly(catalog_author.document(catalog_author._source_program(value["components"]),"generation_component_identity_catalog")).encode()
 need(render(baseline)==source,"complete previous component-catalog source differs from original author")
 value=deepcopy(baseline);row=value["components"][2]
 need(row["id"]==3 and row["artifact"]=="hia-generation-prepare.so" and row["source_directory"]=="" and len(row["exports"])==10 and {k:row[k]for k in ("bytes","sha256")}==HISTORICAL_PREPARE,"complete previous prepare catalog identity differs")
 row.update(pin(prepare))
 restored=deepcopy(value);restored["components"][2].update(HISTORICAL_PREPARE)
 need(restored==baseline,"unrelated component catalog field changed")
 return {CATALOG:canonical(value),CATALOG_SOURCE:render(value)}

def finalize_sources(state):
 for name,(raw,identity)in tuple(captured.items()):
  need(read(name)==raw,"complete final input bytes differ: "+name)
 need(source_state()==state,"source Git identity changed")
 report["input_captures"]={name:dict(pin(raw),physical_stamp=list(identity))for name,(raw,identity)in sorted(captured.items())}
 report["source_after"]=state


def main():
 global OUT,started,compiler,builder
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--compiler",type=Path,required=True)
 parser.add_argument("--source-builder",type=Path,required=True)
 parser.add_argument("--seed-report",type=Path,required=True)
 parser.add_argument("--output",type=Path,required=True)
 args=parser.parse_args()
 OUT=args.output.resolve();OUT.mkdir(mode=0o700,exist_ok=False)
 for name in ("calls","candidate","native-cas","dependency-products","products"):
  (OUT/name).mkdir()
 started=time.monotonic()
 report.update({"schema":"hepta.hia.current-generation-depot-native-construction.v1","passed":False,
  "scope":"COMPONENT_CONSTRUCTION_ONLY","whole_cold_qualified":False,"whole_release_qualified":False,
  "same_installation_qualified":False,"source_modified":False,"historical_qualification_transferred":False,
  "budget_seconds":LIMIT,"per_native_call_seconds":PER_CALL,"native_calls":[],"dependencies":{},
  "observer":pin(read(SOURCE/SELF)),"base_public":BASE_PUBLIC})
 try:
  state=source_state();report["source_before"]=state
  changed=git("diff","--name-only",BASE_PUBLIC,"HEAD").decode().splitlines()
  need(set(changed)=={depots.SELF,SELF},"only the two explicit construction authors may extend the public source base")
  compiler,builder=read(args.compiler),read(args.source_builder)
  need(pin(compiler)==COMPILER_PIN and pin(builder)==BUILDER_PIN,"actual compiler or source builder identity differs")
  seed=read(args.seed_report);seed_value=json.loads(seed)
  need(seed_value["passed"]is True and seed_value["scope"]=="EXPLICIT_SEED_ONLY_INPUT_CONSTRUCTION"
       and seed_value["whole_native_delivery_qualified"]is False
       and seed_value["generations"][-1]["product"]==COMPILER_PIN
       and seed_value["source_builder"]["product"]==BUILDER_PIN,"explicit seed-only provenance differs")
  report["inputs"]={"compiler":retain(compiler),"source_builder":retain(builder),"seed_report":retain(seed),"seed_source_commit":seed_value["source_head"]}
  (OUT/"seed-report.json").write_bytes(seed)
  for module in tuple(sys.modules.values()):
   name=getattr(module,"__file__",None)
   if name and Path(name).is_relative_to(SOURCE) and name.endswith(".py"):read(name)
  for name in depots.SOURCES:read(SOURCE/name)
  raws={}
  for stage in RELEASE_DAGS:
   name=BOOT+"release_stage_"+stage+".hiastd";raw=read(SOURCE/name)
   need(raw==git("show",BASE_PUBLIC+":"+name),"full public graph bytes differ: "+stage)
   published,nodes=parse_graph(raw)
   need(encode_graph(published,nodes)==raw,"complete public graph round trip differs")
   raws[stage]=raw;PINS[stage]=(len(raw),sha256(raw).hexdigest(),len(nodes),published)
  need(pin(raws["generation_root"])==ROOT_PIN,"complete root predecessor differs")
  need(PINS["generation_root"][2:]==(1867,1),"original root operation/publication inventory differs")
  need(sum(op==8 for op,h,a,p in parse_graph(raws["generation_root"])[1])==578,"all original root comparisons required")
  report["public_graphs"]={stage:{"bytes":p[0],"sha256":p[1],"nodes":p[2],"publications":p[3]}for stage,p in PINS.items()}
  registry=Registry(raws)
  old_prepare_sources={}
  for name in prepare_relation.NATIVE_PATHS:
   physical=read(SOURCE/name)
   need(pin(physical)==prepare_relation.CONSTANTS["after"][name],"current prepare source is outside its exact domain")
   old=prepare_relation.predecessor(name,physical)
   need(pin(old)==prepare_relation.CONSTANTS["before"][name],"complete historical prepare source differs")
   old_prepare_sources[name]=old
  prepared={}
  for label,raw,overrides,expected in (
   ("retained-prepare",old_prepare_sources[prepare_relation.GRAPH],old_prepare_sources,HISTORICAL_PREPARE),
   ("current-prepare",raws["generation_prepare"],{},CURRENT_PREPARE)):
   graph=Graph("generation_prepare",raw,overrides,registry,label)
   products=graph.execute();need(set(products)=={"hia-generation-prepare.so"},"complete prepare publication domain differs")
   product=products["hia-generation-prepare.so"]
   need(pin(product)==expected,"actual native prepare product differs: "+label)
   (OUT/"products"/(label+".so")).write_bytes(product)
   report[label]=graph.observation();prepared[label]=product;save()


  registry.external["hia-generation-prepare.so"]=prepared["retained-prepare"]
  retained=Graph("generation_root",raws["generation_root"],{},registry,"retained-root")
  retained_products=retained.execute()
  need(len(retained.comparisons)==578 and all(x["matched"]for x in retained.comparisons),"complete historical root comparisons differ")
  need(set(retained_products)=={"hia-generation-component-root.so"},"complete root product inventory differs")
  for name,raw in retained_products.items():(OUT/"products"/("retained-"+name)).write_bytes(raw)
  report["retained_root"]=retained.observation();save()
  overrides={name:depots.forward(name,read(SOURCE/name))for name in depots.ROWS}
  overrides.update(catalog_for(prepared["current-prepare"]))
  need(set(overrides)=={depots.PROOF,depots.CONSTRUCTOR,CATALOG,CATALOG_SOURCE},"exact four source/data inputs required")
  registry.external["hia-generation-prepare.so"]=prepared["current-prepare"]
  discovery=Graph("generation_root",raws["generation_root"],overrides,registry,"current-discovery",discover=True)
  discovery_products=discovery.execute();candidate=discovery.proposed()
  need(discovery.changes and len(discovery.comparisons)==578,"complete discovery retained all comparisons")
  restored_nodes=list(parse_graph(candidate)[1])
  for row in discovery.changes.values():
   op,handle,args,payload=restored_nodes[row["node"]]
   need(payload.hex()==row["after_hex"],"candidate literal preimage differs")
   restored_nodes[row["node"]]=(op,handle,args,bytes.fromhex(row["before_hex"]))
  need(encode_graph(1,restored_nodes)==raws["generation_root"],"complete root inverse differs")
  report["discovery"]=discovery.observation()
  report["candidate_graph"]=retain(candidate)
  report["candidate_sources"]={name:{"before":pin(read(SOURCE/name)),"after":retain(raw)}for name,raw in overrides.items()}
  all_candidates=dict(overrides);all_candidates[ROOT_GRAPH]=candidate
  for name,raw in all_candidates.items():
   path=OUT/"candidate"/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
  replay_products=[]
  for ordinal in (1,2):
   graph=Graph("generation_root",candidate,overrides,registry,"current-strict-replay-"+str(ordinal))
   products=graph.execute()
   need(len(graph.comparisons)==578 and all(row["matched"]for row in graph.comparisons)
        and not graph.changes and products==discovery_products,"strict complete current root replay differs")
   report["replay_"+str(ordinal)]=graph.observation();replay_products.append(products)
   for name,raw in products.items():(OUT/"products"/("current-"+str(ordinal)+"-"+name)).write_bytes(raw)
   save()
  need(replay_products[0]==replay_products[1],"two current complete native root constructions differ")
  report["current_products"]={name:retain(raw)for name,raw in replay_products[0].items()}
  finalize_sources(state)
  report.update(passed=True,complete_captured_inputs_unchanged=True,two_current_constructions_identical=True,
                original_comparison_count=578,original_node_count=1867,original_publication_count=1)
  save()
  print(json.dumps({key:report[key]for key in ("passed","source_before","candidate_graph","current_products","elapsed_seconds","whole_release_qualified")},sort_keys=True),flush=True)
 except BaseException as error:
  report["failure"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
  try:save()
  except BaseException:pass
  traceback.print_exc();raise

if __name__=="__main__":main()
