"""Full-byte data readers shared by the explicit diagnostic fixture phases."""
import hashlib,io,json,os,stat,struct,time,zipfile
from pathlib import Path
import run_opcode_source as c
import wrapper_profile as p
TARGET={"bytes":1172649,"sha256":"0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0"}
CASES={"bytes":2310836,"sha256":"640231742ee043922dd335e7581bcb3d319ee8b12145ebf713eff9241b4a62f4"}
SELECTED=(43,44,45,48,55,152)
PREFIX="qualification-opcode-original-native-v1/"

def strict(raw):
    def unique(rows):
        value={}
        for key,item in rows:
            c.need(key not in value,"duplicate JSON field")
            value[key]=item
        return value
    def invalid(value):raise ValueError("nonfinite JSON value")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)

def zip_cases(raw,expected_index):
    c.need(c.pin(raw)==CASES,"fixed whole original case archive")
    result=[];inventory=[];names=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        c.need(len(infos)==1191 and len({i.filename for i in infos})==1191,
               "all1191 unique original case ZIP members")
        bodies={}
        for info in infos:
            c.check();name=info.filename
            c.need(name and not name.startswith("/") and ".." not in Path(name).parts
                   and not info.is_dir() and stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG),
                   "ordinary original case member")
            body=z.read(info)
            c.need(len(body)==info.file_size,"entire case member bytes and CRC")
            bodies[name]=body
            inventory.append({"path":name,"mode":info.external_attr>>16,**c.pin(body)})
        index=bodies["case-index.json"]
        c.need(c.pin(index)==expected_index,"actual original full case index")
        cases=strict(index)
        c.need(len(cases)==170 and [v["ordinal"] for v in cases]==list(range(170)),"all170 original case order")
        names.add("case-index.json")
        for row in cases:
            c.need(len(row["members"])==7,"seven complete original signed case records")
            for name,wanted in row["members"].items():
                c.need(name not in names and name in bodies and c.pin(bodies[name])==wanted,"case full pin or ownership")
                names.add(name)
            prefix=row["prefix"]
            argv=tuple(bytes.fromhex(v) for v in row["argv_hex"])
            c.need(argv in ((b"child",),(b"child",b"--agent-compact")),"original selected argv domain")
            c.need(row["environment_hex"]==[v.hex() for v in (b"PATH=",b"LANG=C.UTF-8",b"LC_ALL=C.UTF-8",b"TZ=UTC")],
                   "original complete environment")
            c.need(type(row["exit_code"]) is int and 0<=row["exit_code"]<=255,"original exit status")
            result.append((row,bodies[prefix+".stdin"],bodies[prefix+".stdout"],bodies[prefix+".stderr"],argv))
        c.need(names==set(bodies) and sum(row[0]["exit_code"]==0 for row in result)==152
               and sum(row[0]["exit_code"]!=0 for row in result)==18,"complete152positive18negative inventory")
    return result,inventory

def held_take(path,physical,expected=None,maximum=64<<20):
    path=Path(path).absolute();raw,version=c.held(path,maximum)
    if expected is not None:c.need(c.pin(raw)==expected,"entire input identity "+str(path))
    if str(path) in physical:c.need(physical[str(path)]==(raw,version),"input changed between reads")
    physical[str(path)]=(raw,version)
    return raw

def reread(physical):
    for name,value in physical.items():
        c.check();c.need(c.held(Path(name),max(64<<20,len(value[0])))==value,"full same-FD input changed "+name)

def publish(out,name,raw,mode=0o600):
    c.check();path=out/name
    with path.open("xb") as f:
        os.fchmod(f.fileno(),mode);f.write(raw);f.flush();os.fsync(f.fileno())
    c.need(c.held(path,max(64<<20,len(raw)))[0]==raw,"whole output publication")
    c.check();return path

def hold(out,report,error):
    """Preserve a bounded refusal after a work deadline; never publish late PASS."""
    report.update(passed=False,status="HOLD",error_type=type(error).__name__,error=str(error))
    raw=c.encoded(report)
    if len(raw)>2<<20:
        raw=c.encoded({"passed":False,"status":"HOLD","error_type":type(error).__name__,"error":str(error),
                      "oversized_original_report":c.pin(raw)})
    path=out/"failure.json"
    with path.open("xb") as f:
        os.fchmod(f.fileno(),0o600);f.write(raw);f.flush();os.fsync(f.fileno())
    if path.read_bytes()!=raw:raise ValueError("failure custody changed")
    print("WRAPPER_DIAGNOSTIC_HOLD "+json.dumps({"passed":False,"error":str(error),"failure":c.pin(raw)}),flush=True)
