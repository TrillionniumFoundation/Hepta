"""Rebuild the selected source CI subset from fixed tokens on the six-target tree."""
import argparse, concurrent.futures, hashlib, json, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
HEAD="7e09c66e6487a3f5052c2eaf01d6f25d282584a2"
WORKFLOW="14ebe5b4481bf2b637ef4c37e316161e500f542ab78b1b09e1cea4771b13d207"
def sha(b):
    return hashlib.sha256(b).hexdigest()
def main(a):
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    assert sys.version_info[:2]==(3,14) and sys.platform=="linux"
    h=a.checkout.resolve(strict=True)
    def clean():
        def git(*args):
            return sp.check_output(["git","--no-replace-objects","-C",str(h),*args],text=True).strip()
        assert git("rev-parse","HEAD")==HEAD and not git("status","--porcelain")
        assert sha((h/".github/workflows/hia-core.yml").read_bytes())==WORKFLOW
    clean()
    out=a.output.resolve()
    assert not out.is_relative_to(h)
    src=(HERE/"local.json").read_bytes()
    assert sha(src)=="8f36b9fa27be3ed1bf14103dd27e0802f6ede545ef2ae41ffca4f2383b4affc7"
    cases=json.loads(src)
    assert len(cases)==52
    clang=a.clang.resolve(strict=True)
    assert clang.is_file() and os.access(clang,os.X_OK)
    out.mkdir(mode=0o700)
    bindir=out/"bin"
    bindir.mkdir(mode=0o700)
    (bindir/"clang").symlink_to(clang)
    env=dict(HOME=str(Path.home()),LANG="C.UTF-8",LC_ALL="C.UTF-8",PATH=str(bindir)+":/usr/bin:/bin",
             TZ="UTC",TMPDIR=str(out),RUNNER_TEMP=str(out),GITHUB_WORKSPACE=str(h))
    def run(pair):
        i,row=pair
        path=out/(str(i)+".log")
        args=[s.replace("$GITHUB_WORKSPACE",str(h)) for s in row["cmd"]]
        t=time.monotonic()
        with path.open("xb") as log:
            p=sp.run([sys.executable,*args],cwd=h,env=env,stdout=log,stderr=sp.STDOUT)
        b=path.read_bytes()
        m=re.search(rb"Ran (\d+) tests?",b)
        return [i,row["step"],p.returncode,int(m[1]) if m else None,b.count(b" ... skipped "),
                 round(time.monotonic()-t,2),sha(b)]
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(run,enumerate(cases)))
    (out/"suite.json").write_text(json.dumps(rows))
    clean()
    assert all(r[2]==0 and r[4]==0 and r[3]==v["tests"] for r,v in zip(rows,cases,strict=True))
    print(len(rows),sum(r[3] or 0 for r in rows),sha((out/"suite.json").read_bytes()))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument("--checkout",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--clang",required=True,type=Path)
    main(p.parse_args())
