from __future__ import annotations
import copy, hashlib, json, os, stat, sys, time, traceback
from pathlib import Path
ROOT, OUT = (Path(value).resolve(strict=True) for value in sys.argv[1:3])
MODE = sys.argv[3]
SLOTS = (
    "examples/hia_bootstrap/source_current_release_inventory.hepta",
    "examples/hia_bootstrap/source_release_cold_admit.hepta",
    "docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
)
START = time.monotonic_ns()
def require(value, message):
    if not value: raise ValueError(message)
def digest(raw): return hashlib.sha256(raw).hexdigest()
def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
def read(path):
    before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "ordinary single-link construction source required: "+str(path))
    descriptor=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        require(identity(os.fstat(descriptor))==identity(before), "opened source differs")
        with os.fdopen(descriptor,"rb",closefd=False) as stream: raw=stream.read()
        require(identity(os.fstat(descriptor))==identity(before)
                and identity(path.lstat())==identity(before), "source changed during complete read")
    finally: os.close(descriptor)
    return raw, identity(before)
def create(path, raw):
    descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(descriptor,"wb") as stream:
        require(stream.write(raw)==len(raw),"incomplete construction evidence write")
        stream.flush();os.fsync(stream.fileno())
def pin(raw): return {"bytes":len(raw),"sha256":digest(raw)}
def snapshot():
    result={}
    def walk(folder):
        for item in sorted(os.scandir(folder),key=lambda x:x.name):
            if folder==ROOT and item.name==".git": continue
            path=Path(item.path);name=path.relative_to(ROOT).as_posix()
            mode=path.lstat().st_mode
            if stat.S_ISDIR(mode): walk(path)
            else:
                raw,native=read(path)
                result[name]={"pin":pin(raw),"native9":native}
    walk(ROOT)
    return result
def equality_normalize(value):
    if isinstance(value,bool): return int(value)
    if isinstance(value,dict): return {key:equality_normalize(item) for key,item in value.items()}
    if isinstance(value,list): return [equality_normalize(item) for item in value]
    return value
report={"schema":"hepta.audit.explicit-current-construction-render.v1","status":"FAIL",
        "mode":MODE,"root":str(ROOT),"slots":list(SLOTS),"closure_errors":[],
        "native_calls":0,"source_author_complete_gate_qualified":False,
        "ordinary_source_qualified":False,"cold_qualified":False,"release_qualified":False,
        "native_v2_missing_author_substituted":False,
        "api_selection":"existing ordinary complete-Core render(root), with exact published golden comparison required by caller"}
before=after=None
try:
    require(MODE in ("compare-published","generate-empty-slots"),"explicit construction mode required")
    require(not any(key=="tools" or key.startswith("tools.") or key=="hepta"
                    or key.startswith("hepta.") for key in sys.modules),
            "candidate modules must not be preloaded")
    before=snapshot()
    create(OUT/"SOURCE_BEFORE.json",wire(before))
    originals={name:read(ROOT/name)[0] for name in SLOTS}
    if MODE=="generate-empty-slots":
        require(all(raw==b"" for raw in originals.values()),"all three construction slots must start empty")
    else:
        require(all(raw for raw in originals.values()),"all three published golden slots must be nonempty")
    sys.path.insert(0,str(ROOT))
    from tools import hia_selfhost_contract as contract
    from tools import generate_hia_current_release_inventory as inventory
    from tools import generate_hia_source_release_cold_admit as cold
    from tools import generate_hia_current_native_source_authority as authority
    from tools import refresh_hia_derived as maintenance
    names=contract._source_paths(ROOT)
    require(type(names) is list and names==sorted(set(names))
            and contract.CONTRACT_PATH not in names,"complete explicit Core source domain differs")
    paths=inventory.checked_paths(tuple(sorted((*names,contract.CONTRACT_PATH))))
    require(all(name in before for name in paths) and set(SLOTS).issubset(paths),
            "complete current source domain must contain every generation slot")
    support=contract.support_contract(ROOT)
    require(set(support["source_identity"]["files"])==set(names),
            "SUPPORT and original source membership differ")
    for name,expected in support["source_identity"]["files"].items():
        require(before[name]["pin"]["sha256"]==expected,"SUPPORT did not bind actual complete source: "+name)
    projector=inventory.generate(paths)
    cold_text,cold_record=cold.render(ROOT)
    cold_raw=cold_text.encode("utf-8")
    native_raw,native_record=authority.generated(ROOT)
    require(native_raw==authority.document(paths),"public native authority projection differs")
    outputs=dict(zip(SLOTS,(projector,cold_raw,native_raw),strict=True))
    require(all(type(raw) is bytes and raw for raw in outputs.values()),"nonempty generated outputs required")
    metadata=copy.deepcopy(support)
    del metadata["source_identity"]["files"]
    metadata_raw=json.dumps(equality_normalize(metadata),sort_keys=True,separators=(",",":"),
                            ensure_ascii=False,allow_nan=False).encode()
    table=inventory.path_table(paths)
    require(cold_record["source_count"]==len(paths)
            and cold_record["metadata_bytes"]==len(metadata_raw)
            and cold_record["metadata_sha256"]==digest(metadata_raw)
            and cold_record["path_set_sha256"]==digest(table),
            "cold renderer complete source-domain and semantic metadata bindings differ")
    unchanged=snapshot()
    require(unchanged==before,"original public rendering changed source inputs")
    commands=[[label,list(arguments)] for label,arguments in maintenance.maintenance_commands()]
    require(len(commands)==110 and len({row[0] for row in commands})==110,
            "complete original 110 maintenance command inventory required")
    create(OUT/"ORIGINAL_COMMANDS.json",wire(commands))
    create(OUT/"PATHS.json",wire(list(paths)))
    create(OUT/"METADATA.json",metadata_raw)
    create(OUT/"PATH_TABLE.bin",table)
    create(OUT/"COLD_RECORD.json",wire(cold_record))
    create(OUT/"AUTHORITY_RECORD.json",wire(native_record))
    for index,(name,raw) in enumerate(outputs.items()):
        create(OUT/("OUTPUT_"+str(index)+".bin"),raw)
        if MODE=="compare-published":
            require(raw==originals[name],"public rendering does not reproduce the actual published slot: "+name)
        else:
            descriptor=os.open(ROOT/name,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
            try:
                require(identity(os.fstat(descriptor))==tuple(before[name]["native9"])
                        and os.fstat(descriptor).st_size==0,"empty construction slot identity changed")
                with os.fdopen(descriptor,"wb",closefd=False) as stream:
                    require(stream.write(raw)==len(raw),"incomplete construction slot write")
                    stream.flush();os.fsync(stream.fileno())
            finally: os.close(descriptor)
    after=snapshot()
    require(set(after)==set(before),"complete construction source domain changed")
    for name,row in before.items():
        if MODE=="generate-empty-slots" and name in SLOTS:
            require(after[name]["pin"]==pin(outputs[name]),"published construction slot differs")
            old=row["native9"];new=after[name]["native9"]
            require(old[:6]==new[:6],"construction slot object identity changed")
        else: require(after[name]==row,"non-generation source changed: "+name)
    create(OUT/"SOURCE_AFTER.json",wire(after))
    report.update(status="PASS_EXACT_PUBLISHED_GENERATION" if MODE=="compare-published"
                  else "PASS_EXPLICIT_CURRENT_CONSTRUCTION_GENERATION",
                  generated={name:pin(raw) for name,raw in outputs.items()},
                  source_count=len(paths),native_source_count=len(authority.native_paths(paths)),
                  metadata=pin(metadata_raw),path_table=pin(table),
                  cold_record=cold_record,authority_record=native_record,
                  maintenance_commands=commands)
except BaseException as error:
    report.update(error=repr(error),traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    if before is not None:
        try:
            final=snapshot()
            if after is not None: require(final==after,"construction source changed during final observation")
            else: create(OUT/"SOURCE_FAILED_AFTER.json",wire(final))
        except BaseException as error: report["closure_errors"].append(repr(error))
    report["elapsed_ns"]=time.monotonic_ns()-START
    if report["closure_errors"]: report["status"]="FAIL"
    create(OUT/"REPORT.json",wire(report))
print(json.dumps(report,sort_keys=True),flush=True)
raise SystemExit(0 if report["status"].startswith("PASS_") else 1)
