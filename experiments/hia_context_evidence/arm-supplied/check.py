"""Rebuild the six-member bundle, check four supplied objects, replay generated obligations."""
import sys
import subprocess as sp
from pathlib import Path
import json
from hashlib import sha256
import tempfile
import zipfile
import os
import cvc5

HERE=Path(__file__).resolve().parent
PINS=("e4d959311828f184f84b3455e9154c4cd07ce8e7","9628db1b819d5b7c1d2ea5fdb2836c347795802a")
TARGETS=("arm64-apple-ios16","arm64-apple-ios16-simulator","arm64-apple-macos13","aarch64-linux-android")
def check(ok,why):
    if not ok:
        raise ValueError(why)

def digest(b):
    return sha256(b).hexdigest()

def second(raw):
    s=cvc5.Solver()
    s.setOption("tlimit-per","15000")
    p=cvc5.InputParser(s)
    p.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,"(set-logic QF_BV)\n"+raw,"object.smt2")
    sequence=[]
    while True:
        cmd=p.nextCommand()
        if cmd.isNull():
            break
        name=cmd.getCommandName()
        check(name in ("set-logic","set-info","declare-fun","assert","check-sat"),"command")
        sequence.append(name)
        answer=cmd.invoke(s,p.getSymbolManager()).strip()
        check(not answer if name!="check-sat" else answer in ("sat","unsat"),"undecided")
    check(sequence==["set-logic","set-info"]+["declare-fun"]*sequence.count("declare-fun")+
          ["assert","check-sat"] and len(s.getAssertions())==1,"query")
    return answer

def review(root):
    root=Path(root).resolve()
    def git(*args):
        return sp.check_output(["git","--no-replace-objects","-C",root,*args],text=True).strip()
    head=git("rev-parse","HEAD")
    check(head in PINS and not git("status","--porcelain"),"checkout")
    rows={}
    source=HERE.parent/"six-targets"/"weighted.hepta"
    env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        bundle=work/"weighted.zip"
        sp.run([sys.executable,"-B",root/"tools/build_hia_portable_scalar.py",source,
                "--ios-simulator","--output",bundle],cwd=root,env=env,check=True,stdout=sp.PIPE,timeout=45)
        bsha=digest(bundle.read_bytes())
        check(bsha==("28f07864da6bd9530852a738338fb07219924b8ded6ddc2d946ef70bed66b23b",
                     "aa904e58171597ded181b91649ff228ee36937688e0036dd00b1bfdce76afeaa")[PINS.index(head)],"bundle")
        with zipfile.ZipFile(bundle) as z:
            for name in ["program.core.hepta",*(t+".o" for t in TARGETS)]:
                (work/name).write_bytes(z.read(name))
        core=work/"program.core.hepta"
        for i,target in enumerate(TARGETS):
            obj=work/(target+".o")
            def invoke(sel,dst,program=core):
                return sp.run([sys.executable,"-B",root/"tools/check_hia_arm64_scalar_object.py",
                    "--target",sel,"--source",program,"--object",obj,"--output",dst,
                    "--source-sha256",digest(program.read_bytes()),"--object-sha256",digest(obj.read_bytes())],
                    env=env,cwd=root,capture_output=True,timeout=30)
            dst=work/("proof-"+target)
            q=invoke(target,dst)
            check(q.returncode==0,"CLI validation "+target)
            a=json.loads((dst/"attempt.json").read_bytes())
            receipt=json.loads(q.stdout)
            check(receipt["receipt_sha256"]==digest((dst/"attempt.json").read_bytes()) and
                  receipt["inputs"]==a["inputs"] and receipt["ok"] and a["ok"] and
                  receipt["status"]==a["status"]=="smt_validated_not_executed","owner")
            v=json.loads((dst/"worker.json").read_bytes())["validation"]
            binding=v["object_binding"]
            check(v["ok"] and binding["object_sha256"]==digest(obj.read_bytes()) and v["target"]==target,"binding")
            check(v["scope"]["supplied_object_only"] and not any(
                  x for k,x in v["scope"].items() if k!="supplied_object_only"),"scope")
            machine=v["machine"]
            check(machine["full_text_consumed"] and machine["instructions_executed"]==41,"coverage")
            results=[]
            for test in v["obligations"]:
                raw=(dst/"queries"/test["query_file"]).read_bytes()
                check(digest(raw)==test["smt2_sha256"] and raw==test["smt2"].encode(),"query digest")
                status=second(raw.decode())
                check(status==test["result"]==test["expected"],"cross-solver disagreement")
                results.append(dict(name=test["name"],sha256=digest(raw),both=status))
            check([r["both"] for r in results]==["sat"]+["unsat"]*4,"obligation sequence")
            rows[target]=dict(binding=binding,instructions=41,frame=machine["frame_bytes"],proofs=results)
            bad=work/"other.core.hepta"
            check(core.read_bytes().count(b"int.sub.wrap")==1,"negative control")
            bad.write_bytes(core.read_bytes().replace(b"int.sub.wrap",b"int.add.wrap"))
            refuted=work/("refuted-"+target)
            test=invoke(target,refuted,bad)
            trial=json.loads(test.stdout)
            check(test.returncode==1 and trial["status"]=="refuted" and not trial["ok"] and
                  trial["receipt_sha256"]==digest((refuted/"attempt.json").read_bytes()),"wrong Core admitted")
            case=json.loads((refuted/"worker.json").read_bytes())["validation"]["obligations"][-1]
            text=(refuted/"queries"/case["query_file"]).read_bytes()
            check(case["name"]=="full_x0_equals_zero_extended_core_result" and case["witness"] and
                  digest(text)==case["smt2_sha256"] and second(text.decode())==case["result"]=="sat","witness")
            rows[target]["wrong_core"]=dict(both="sat",status=trial["status"],query=digest(text))
            if i<2:
                other=TARGETS[1-i]
                failed=invoke(other,work/("wrong-"+target))
                report=json.loads(failed.stdout)
                check(failed.returncode==1 and report["status"]=="unsupported","cross-platform")
                rows[target]["wrong_platform_status"]=report["status"]
        check(not git("status","--porcelain") and head==git("rev-parse","HEAD"),"checkout changed")
        return dict(head=head,bundle_sha256=bsha,core_sha256=digest(core.read_bytes()),objects=rows,
                    cvc5=cvc5.__version__,executed=False)

if __name__=="__main__":
    print(json.dumps(review(sys.argv[1]),indent=2,sort_keys=True))
