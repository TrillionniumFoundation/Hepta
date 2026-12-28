"""Compare full read-only discovery against a newly generated private local service."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib


HEAD="439ec91e217a13deec50d91043088c2dd1ffaeb1"
TREE="09fcacc9a08b6f51678bfe22a67bcd1b526547ab"
CAPTURE="360e041de891d9d40cda35683767e43032cfe26eb891ca07313c67bef5c77a57"
MANIFEST="e9525cc95adda2b6a3600f56c1f710dad75708733dfd114104622cf754a68e53"
LANGUAGE="1919cdb0d4d55dc392ab3c97baa446260e140eedb1f41988740c068a1de11c81"
CATALOG="e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9"


def need(check,key):
    if not check:
        raise ValueError(key)


def digest(raw):
    return sha256(raw).hexdigest()


def decode(blob):
    need(digest(blob)==CAPTURE,"capture")
    rows=json.loads(zlib.decompress(blob))
    contents={}
    details={}
    for name,parts,pin in rows:
        need(name not in contents and parts,"duplicate or empty")
        pieces=[page.encode() for page in parts]
        need(all(0<len(p)<=65536 for p in pieces),"page")
        raw=b"".join(pieces)
        need(digest(raw)==pin,name)
        contents[name]=raw
        details[name]=dict(sha256=pin,bytes=len(raw),pages=len(parts),page_sha256=[digest(p) for p in pieces])
    selected=json.loads(contents["manifest"])
    resources=selected["resources"]
    profiles=selected["profile_manifests"]
    need(len(resources)==32 and len(profiles)==8 and selected["catalog_sha256"]==CATALOG,"selection")
    expected={k:v["sha256"] for k,v in {**resources,**profiles}.items()}
    expected.update(manifest=MANIFEST,language=LANGUAGE)
    need(len(expected)==len(rows)==42 and expected=={k:digest(v) for k,v in contents.items()},"references")
    need(expected["tool_catalog"]==CATALOG and all(selected["profiles"][key]["sha256"]==row["sha256"]
                                                 for key,row in profiles.items()),"profiles")
    return contents,details


def generate():
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_opcodes import opcode_catalog
    with TemporaryDirectory() as tmp:
        service=HIAAgentService(Path(tmp)/"local")
        try:
            need(service.catalog_sha256==CATALOG and service.producer is None and service.hosted_scalar is None and
                 service.typed_workspace is None and service.scalar_call_execution is None and
                 service.complete_pipeline_source is None,"unexpected installation")
            refs={**service.resources,**service.profile_artifacts}
            schema="hepta.hia.program.v8"
            _,refs["language"]=service.store.profile(schema,opcode_catalog(schema))
            result={}
            for name,ref in refs.items():
                content,_=service.store.get(ref)
                need(digest(content)==ref["sha256"],"local bytes")
                result[name]=content
            return result
        finally:
            service.close()


def compare(root,capture):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"interpreter")
    need(root.is_absolute() and root.resolve()==root and capture.is_absolute(),"paths")

    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",root,*args],text=True).strip()

    def source():
        need(git("rev-parse","HEAD","HEAD^{tree}").split()==[HEAD,TREE] and
             not git("status","--porcelain","--untracked-files=normal"),"checkout")

    source()
    remote,info=decode(capture.read_bytes())
    sys.path.insert(0,str(root))
    local,other=generate(),generate()
    need(set(local)==set(other)==set(remote)-{"manifest"},"catalog coverage")
    changed={}
    volatile={}

    def differences(left,right):
        a,b=json.loads(left),json.loads(right)
        need(type(a) is type(b) is dict,"object mismatch")
        fields=sorted(k for k in set(a)|set(b) if k not in a or k not in b or a[k]!=b[k])
        need(fields,"unexplained byte difference")
        return fields

    for name,content in local.items():
        info[name]["local_sha256"]=digest(content)
        if content!=other[name]:
            volatile[name]=differences(content,other[name])
            info[name]["local_sha256"]=None
        if content!=remote[name]:
            fields=differences(content,remote[name])
            need(fields==differences(other[name],remote[name]),"changed scope")
            changed[name]=fields
        else:
            need(other[name]==content,"unstable equality")
    need(set(volatile)=={"verification_examples","scalar_call_validation"},"per-store references")
    source()
    need(digest(capture.read_bytes())==CAPTURE,"changed capture")
    return dict(schema="hia.mcp.registered-inventory.v1",code=digest(Path(__file__).read_bytes()),
                capture=CAPTURE,hepta=HEAD,tree=TREE,details=info,selected=40,compared=len(local),
                exact=len(local)-len(changed),differences=changed,local_variation=volatile,
                total_bytes=sum(r["bytes"] for r in info.values()),total_pages=sum(r["pages"] for r in info.values()),
                fresh_local_states=2,service_revision_verified=False,remote_program_submitted=False,
                target_executed=False,controller_source_join=False)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("capture",type=Path)
    print(json.dumps(compare(**vars(p.parse_args())),sort_keys=True,indent=2))
