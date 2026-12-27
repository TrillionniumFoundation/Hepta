from pathlib import Path
from hashlib import sha256
import argparse,sys,json

HERE=Path(__file__).resolve().parent
FACTS="60a3c361c52bdd26a2cf8087c4018345b3db68faf4d6c8c4e13f7efe4a9fdf9a"
PIN="1efbe7c5c30a7445ddff79848d430e2fa9f8d24110bd4399190bb8a72df65286"

def need(cond,msg):
    if not cond:
        raise ValueError(msg)

def sha(buf):
    return sha256(buf).hexdigest()

def init():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--facts-dir",type=Path,default=HERE.parent/"native-module-facts")
    early,rest=p.parse_known_args()
    folder=early.facts_dir.resolve(strict=True)
    raw=(folder/"SHA256SUMS").read_bytes()
    need(sha(raw)==FACTS,"facts inventory")
    for line in raw.decode().splitlines():
        pin,name=line.split("  ")
        file=folder/name
        need(file.resolve()==file and sha(file.read_bytes())==pin,"facts source")
    sys.path.insert(0,str(folder))
    sys.argv[1:]=rest
    import driver
    args,c,*rest=driver.setup()
    records=[json.loads((folder/(k+".json")).read_bytes())["records"][k] for k in ("general","control")]
    return args,c,records

def build(records):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    import author_resume,bridge,driver,compose
    originals=[driver.compile_reader()[0],bridge.kernel()[0]]
    deps=[fn for p in originals for fn in p.as_dict()["functions"]]
    helper=author_resume.source(records,deps)
    need(helper==(HERE/"resume.hepta").read_bytes(),"HIA reproducibility")
    text=helper+(driver.HERE/"facts.hepta").read_bytes().split(b"\n",1)[1]
    text+=(bridge.HERE/"partition.hepta").read_bytes().split(b"\n",1)[1]
    ctrl=assemble_program(text)
    doc=ctrl.as_dict()
    need(ctrl.sha256==PIN and doc["functions"][-len(deps):]==deps and ctrl.sha256==verify_program(ctrl.canonical_bytes).sha256,
         "exact dependency bodies and re-verification")
    return ctrl,dict(core=ctrl.sha256,nodes=compose.size(doc)[0],functions=len(doc["functions"]),
                     bytes=len(ctrl.canonical_bytes),dependencies=[d.sha256 for d in originals],
                     exact_reuse=len(deps),helpers=sha(helper),source=sha(text))
