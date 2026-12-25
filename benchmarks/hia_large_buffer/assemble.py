"""Assemble and check 64 MCP roles with the raw large-buffer profile.

This is a separate direct-input experiment. It does not issue a G3
partition or ABI-bridge receipt, or activate any installed controller.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

PIN = "8fe14b8a3b27d7c304fea0ba8533b61c44a50f12"
CLI = "5c331f5acbc740db8f3c2f9df61b3f29bbfc41047e004657a9ab76631e5f9a35"
FLAT = "ee33bf90bde3aa486dd40175f1930cca660a00167c081221c22938897e6b74bd"
SCHEMA = "hepta.audit.direct-large-mcp-assembly.v1"


def digest(b):
    return sha256(b).hexdigest()


def require(ok,label):
    if not ok:
        raise ValueError(label)


def write(path,data):
    with path.open("xb") as stream:
        stream.write(data)
    require(path.read_bytes()==data,path.name)


def save(path,document):
    data = json.dumps(document,indent=2,sort_keys=True,allow_nan=False).encode()+b"\n"
    write(path,data)
    return digest(data)


def source_ok(root):
    require(subprocess.check_output(["git","-C",root,"rev-parse","HEAD"]).decode().strip()==PIN
            and not subprocess.check_output(["git","-C",root,"status","--porcelain"]), "clean source")


def main(root,cold,compiler,stage,output):
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"Python -IB")
    require(root==Path.cwd().resolve() and root not in output.parents and root!=output
            and stage not in output.parents and stage!=output,"locations")
    source_ok(root)
    sys.path.insert(0,str(root))
    from tools.build_hia_large import ENTRY, LIMITS, PROFILE, MODULE, run_image
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    from tools.qualify_hia_selfhost import compile_stage
    from experiments.hia_current_mcp_package import run_current_mcp_package as runner

    p = runner.admission_module()
    output.mkdir(mode=0o700)
    objects = output/"flat"
    objects.mkdir(mode=0o700)
    base,observer,_,selection,*_ = p.current().bootstrap(root,output)
    require(base==root,"experiment source")
    ctx = SimpleNamespace(root=base,observer=observer,selection=selection)
    package_pins,retained = p.snapshot(selection,observer)
    held = list(retained)

    def capture(path):
        evidence = selection.capture_file(path,64<<20)
        held.append(evidence)
        return evidence.raw

    original,report = capture(compiler),capture(cold)
    inventory = admit_cold_build(original,report)
    large = capture(stage/"manifest.json")
    manifest = json.loads(large)
    exe = stage/ENTRY
    flat = stage/"compiler.bin"
    require(manifest["schema"]==PROFILE and manifest["compiler"]==digest(original)
            and manifest["cold"]==digest(report) and manifest["source"]==inventory[MODULE]
            and manifest["limits"]==LIMITS and manifest["executable"]["sha256"]==digest(capture(exe))==CLI
            and digest(capture(flat))==FLAT and all(manifest["images"][name]==FLAT for name in ("G2","G3","G4"))
            and manifest["reproduces_flat"] and manifest["reproduces_executable"],"cold producer")
    roles = p.catalog(root).ROLE_PATHS
    paths = sorted(set(roles.values()))
    sources = {path:capture(root/path) for path in paths}
    require(len(roles)==64 and len(paths)==62 and len(set(Path(k).stem for k in paths))==62
            and all(inventory[path]==digest(raw) for path,raw in sources.items()),"complete cold domain")

    def compile_one(path):
        with TemporaryDirectory(dir=output) as wd:
            here = Path(wd)
            raw = sources[path]
            result = run_image(here,"from-stdin",exe,raw)
            ordinary,_ = compile_stage(here,"from-flat",flat,raw,workspace_fill=0xa5)
            require(ordinary.read_bytes()==result,"direct CLI/flat disagreement "+path)
            return path,result

    images,rows = {},{}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for path,image in pool.map(compile_one,paths):
            images[path] = image
            name = Path(path).stem+".bin"
            write(objects/name,image)
            require(capture(objects/name)==image,name)
            rows[path] = {"source":digest(sources[path]),"file":name,"bytes":len(image),
                          "flat_equals_standalone":True,"sha256":digest(image)}
    print("verified both producers",len(images),flush=True)
    selection_record = dict(schema=SCHEMA,hepta=PIN,roles=roles,inputs=rows,cold=digest(report),
                            seed=digest(original),large=digest(large),exe=CLI,flat=FLAT)
    input_pin = save(output/"sources.json",selection_record)
    lineage = observer.canonical({"schema":"hepta.audit.large-direct-parents.v1",
                "selection":input_pin,"compiler":manifest,"observer":digest(Path(__file__).read_bytes())})
    write(output/"direct-lineage.json",lineage)
    prepared = dict(context=ctx,package_pins=package_pins,lineage=lineage,manifest_sha256=input_pin)
    # The reference ELF template invokes binutils on the three existing
    # syscall adapters. Only native packer output may enter a later packet.
    families = p.families(root)
    products,binaries,trees = {},{},[]
    for name in ("bridge","audit","service"):
        spec = families[name]
        parts = {role:images[path] for role,path in spec["paths"].items()}
        if name=="service":
            parts.update(bridge=binaries["bridge"],audit=binaries["audit"])
        packet,expected = p.composition(spec,parts)
        packer = images[spec["packer_source"]]
        suite = []
        for idx,case in enumerate(p.cases(spec,packet,expected)):
            folder = output/(name+"-case-%03d"%idx)
            actual,record,tree = runner.run_call(prepared,name,case,packer,expected,folder)
            trees.append(tree)
            require(actual==(expected if idx==0 else b"") and record["native"]["core_u32"]==case[3],
                    "packer result "+case[0])
            suite.append(dict(case=case[0],code=case[3],bytes=len(actual),
                              report=record["native_report_sha256"],owner=record["owner"]["receipt_sha256"]))
            if idx==0:
                binaries[name] = actual
        require([q["case"] for q in suite]==list(p.case_names(spec)),"case order")
        result = binaries[name]
        filename = p.PRODUCT_FILES[name]
        write(output/filename,result)
        require(capture(output/filename)==expected,"final body "+name)
        products[name] = dict(file=filename,bytes=len(result),sha256=digest(result),cases=suite,
                              source=spec["packer_source"],packer=digest(packer),packet=digest(packet),
                              prefix_and_all_bodies_agree=True)
        print(name,len(suite),len(result),digest(result),flush=True)
    require(sum(len(x["cases"]) for x in products.values())==35,"35 controls")
    for item in (*held,*trees):
        item.recheck()
    require(current_sources()==inventory and digest((output/"sources.json").read_bytes())==input_pin
            and (output/"direct-lineage.json").read_bytes()==lineage,"custody")
    source_ok(root)
    facts = dict(selection_record,inputs_sha256=input_pin,products=products,authoring_template_uses_binutils=True,
                 driver=digest(Path(__file__).read_bytes()),physical_calls=35,
                 partitioned_sources=0,python_semantic_lowering_used=False,
                 original_g3_admission_inherited=False,service_executed_by_this_step=False,
                 production_activated=False)
    print("report",save(output/"direct.json",facts),flush=True)


if __name__=="__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
