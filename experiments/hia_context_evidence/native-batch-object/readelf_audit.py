"""Independent GNU readelf check. Object data is only passed to the static reader."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import zlib

HERE = Path(__file__).resolve().parent


def check(ok):
    if not ok:
        raise ValueError("unexpected readelf symbol or relocation table")


def inspect():
    exe = Path("/usr/bin/readelf")
    def run(*flags):
        p = subprocess.run([exe,*flags],text=True,encoding="ascii",env={"LC_ALL":"C"},
                           capture_output=True,check=True,timeout=5)
        check(not p.stderr)
        return p.stdout
    raw = (HERE/"controlled.json").read_bytes()
    samples = []
    chain = sha256()
    symbols,public,objects = 0,0,0
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        f = Path(d)/"candidate.o"
        for row in json.loads(raw)["records"]:
            if row["core_status"]:
                check("object_zlib_base64" not in row)
                continue
            dec = zlib.decompressobj()
            obj = dec.decompress(base64.b64decode(row["object_zlib_base64"],validate=True),3817)
            check(dec.eof and not dec.unused_data and len(obj)==row["object_bytes"]<=3816 and
                  sha256(obj).hexdigest()==row["object_sha256"])
            f.write_bytes(obj)
            output = run("-Wr","-Ws",f)
            chain.update(sha256(output.encode()).digest())
            check("There are no relocations in this file." in output)
            rows = [s.split() for s in output.splitlines() if s.strip().split(":")[0].isdigit()]
            functions = sorted(row["functions"],key=lambda x:(x["global"],x["name"]))
            check(len(rows)==len(functions)+2 and rows[1][3:]==["SECTION","LOCAL","DEFAULT","1",".text"])
            for i,(record,expected) in enumerate(zip(rows[2:],functions,strict=True),2):
                index,start,size,typ,binding,visibility,section,name = record
                g = expected["global"]
                check(index==str(i)+":" and typ=="FUNC" and section=="1" and name==expected["name"] and
                      int(start,16)==expected["offset"] and int(size)==expected["size"] and
                      (binding,visibility)==(("GLOBAL","DEFAULT") if g else ("LOCAL","HIDDEN")))
                symbols += 1
                public += int(g)
            objects += 1
            if row["name"] in ("public_pair","mixed_claimed"):
                samples.append(dict(case=row["name"],object_sha256=row["object_sha256"],stdout=output))
    check((objects,symbols,public,len(samples))==(30,111,85,2))
    return dict(schema="hia.external.batch.readelf.v1",readelf=run("--version").splitlines()[0],
                tool_sha256=sha256(exe.read_bytes()).hexdigest(),controller_report_sha256=sha256(raw).hexdigest(),
                stdout_digest_chain_sha256=chain.hexdigest(),objects=objects,globals=public,hidden=symbols-public,
                generated_target_invoked=False,samples=samples)


if __name__=="__main__":
    print(json.dumps(inspect(),sort_keys=True,indent=2))
