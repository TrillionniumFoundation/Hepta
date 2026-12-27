"""Explicit opt-in syntax experiment for non-executing, pure scalar HIA."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FROZEN = {"head":"3f622aba742181d329ff87e59e1868bad097c658",
          "tree":"23a07778528b1cc5f78b0940c1c3b2f848bc3617","files":4564,
          "file_inventory_sha256":"4b4794a1a47d2d194e06fab7ba9886c75480186ab8f6b02560a53da56af6127b"}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def wire(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def verify_tree(root):
    def git(*argv):
        return subprocess.check_output(["git","--no-optional-locks","--no-replace-objects",
                                        "-C",str(root),*argv],text=True,timeout=30).strip()
    check(git("rev-parse","--show-toplevel")==str(root) and git("rev-parse","HEAD")==FROZEN["head"]
          and git("rev-parse","HEAD^{tree}")==FROZEN["tree"] and not git("status","--porcelain"),
          "complete clean 3f622ab required")
    from tools.qualify_hia_capability_trace import checkout_identity
    check(checkout_identity(FROZEN["head"],required_sources=("hepta/hia_agent_assembly.py",
          "hepta/hia_program.py","hepta/hia_program_native.py","hepta/hia_source_map.py"))==FROZEN,
          "raw checkout inventory differs")


def identities():
    return {name:sha256((HERE/name).read_bytes()).hexdigest()
            for name in ("syntax.py","trial.py","controls.py","evaluate.py")}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    subs = cli.add_subparsers(dest="action",required=True)
    for name in ("official","pack","expand","map","diagnose","campaign"):
        cmd = subs.add_parser(name)
        if name=="campaign":
            cmd.add_argument("--initial",type=Path,default=HERE.parent/"scalar-general/campaign.json")
            cmd.add_argument("--selected",type=Path,default=HERE.parent/"scalar-simplify/summary.json")
        else:
            cmd.add_argument("input",type=Path)
    args = cli.parse_args()
    check(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and
          not any(k.startswith(("HEPTA_","HIA_")) for k in os.environ),"use isolated -I -B without selectors")
    os.environ.update({"LC_ALL":"C","GIT_NO_LAZY_FETCH":"1","GIT_NO_REPLACE_OBJECTS":"1",
                       "GIT_OPTIONAL_LOCKS":"0","PATH":"/usr/bin:/bin"})
    root = args.checkout.resolve(strict=True)
    sys.path[:0] = [str(root),str(HERE)]
    verify_tree(root)
    pins = identities()
    from hepta import hia_agent_assembly as official
    import trial
    captured = {}
    def take(path,limit):
        check(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,"bounded ordinary file required")
        raw = path.read_bytes()
        check(len(raw)<=limit,"input changed")
        captured[path] = raw
        return raw
    stream = sys.stdout.buffer
    status = 0
    if args.action=="campaign":
        import evaluate,controls
        suites = evaluate.corpus(take(args.initial,2<<20),take(args.selected,2<<20))
        weighted, = [r["shorthand"].encode() for r in suites["original"] if r["function"]=="weighted"]
        tests = controls.run(trial.translate(weighted,opt_in=True)[1],root)
        report = {"schema":trial.LANG+".campaign","checkout":FROZEN,"implementation":pins,
                  "original_campaign_sha256":evaluate.PIN_INITIAL,"selected_campaign_sha256":evaluate.PIN_SELECTED,
                  "totals":{key:evaluate.totals(values) for key,values in suites.items()},
                  "unique_sources":len({v["original"]["sha256"] for rows in suites.values() for v in rows}),
                  "cases":suites,"controls":tests,"default_enabled":False,"executed":False,
                  "changed_production_grammar":False,"grants_admission":False,
                  "model_tokenizer":None,"lexeme_pattern":evaluate.LEXEME.pattern}
        data = wire(report)
    else:
        raw = take(args.input,official.MAX_SOURCE_BYTES+1)
        if args.action in ("official","diagnose"):
            result = (official.diagnose_assembly(raw,include_source_map=True) if args.action=="official"
                      else trial.diagnose(raw,opt_in=True))
            status = 0 if result["accepted"] else 2
            data = wire(result)
        else:
            try:
                if args.action=="pack":
                    data = trial.compress(raw)
                else:
                    _,output,mapping = trial.translate(raw,opt_in=True)
                    data = output if args.action=="expand" else wire(mapping)
            except (trial.CoreRefusal,trial.Refused,official.HIAProgramRejected) as exc:
                stream = sys.stderr.buffer
                status = 2
                if isinstance(exc,trial.Refused):
                    data = wire({"accepted":False,"diagnostic":exc.details,
                                 "source_sha256":trial.digest(raw),"deployment_authority":False})
                else:
                    details = trial.diagnose(raw,opt_in=args.action!="pack")
                    check(details["accepted"] is False,"diagnostic and selected parser disagree")
                    data = wire(details)
    check(identities()==pins and all(path.read_bytes()==raw for path,raw in captured.items()),"source changed")
    verify_tree(root)
    stream.write(data)
    return status


if __name__=="__main__":
    raise SystemExit(main())
