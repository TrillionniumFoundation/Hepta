"""Recheck a single HIA executable against every product of the two-tool matrix."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CAP = Path.cwd()/"examples/hia_selfhost_capacity"
PROGRAMS = ("2ce8afa4b6c2d7373f527e3efb11d146a4e143c19df57008854a095571849625",
            "67658659e04e696bc7de1c2b28e76eb7e0a06185eccb5945cf5fc551029c8f43",
            "a65737305209059cdac6bf5a6d4cb92f6ef55c89c191fbb3b65d605a195f1d08",
            "1c92bc0efa3059bbecb4a8ccbb64eab6ae655d2ae38bf1aa5b65f453d5a50367",
            "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db")
INDEX = "02493629cfe93b9ce2d04b7f3ac2de50a468e2534341f870850d4493df99f516"


EXTRA_TREE = "f09d415ee69186681dc68998a26f8f9b3dc722c8"
EXTRA_REVISION = "7f2349d5231c8ee3e1aea0dea461ccb1aba461c9"


def exact_inventory():
    def git(*args):
        return subprocess.check_output(["git",*args]).decode()
    if (git("write-tree").strip()!=EXTRA_TREE or git("diff","--name-only") or
            git("ls-files","--others")):
        raise ValueError("expected pinned source tree and no other files")
    names = git("ls-files","-z","--","*.hepta").split("\0")[:-1]
    if len(names)!=591 or len(set(names))!=591:
        raise ValueError("source inventory")
    return names


def main(exe,expanded=False):
    a = runpy.run_path(str(HERE/"matrix.py"))
    need,digest,invoke = a["need"],a["digest"],a["invoke"]
    actual_program = digest(exe.read_bytes())
    need(actual_program in PROGRAMS,"unreviewed command")
    a["pinned"](exe,actual_program)
    baseline = json.loads((HERE/"matrix-47b4604.json").read_bytes())
    rows = baseline["records"]
    need(a["record"](rows)==INDEX,"original product index")
    head = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    if expanded:
        head=EXTRA_REVISION
    if expanded or head=="a3b05d17d91020620cb13b0b07c62a414d56752e":
        extra = a["pinned"](HERE/"additional-a3b05d1.json",
                            "9171c134cd202d20d0108154157c2717a628c89aa5cb2da197b56fda0d6ac55e")
        rows = sorted(rows+json.loads(extra))
        index = "ac8c4e80c4b19b0196a8000caad3a1265fe798c8950c59d0b35ec06ee83fa85d"
        size,total = 583,591
        if expanded:
            extra = a["pinned"](HERE/"additional-7f2349d.json",
                                "e3f95873aa104978bdbbb6c17bd7193a230897c7b33c47401f638e6cc360d0d0")
            rows = sorted(rows+json.loads(extra))
            index = "60230653fd0bcf73cff1db1fb244905ebb6b9b4868587eea80c1e7091ea17d81"
            size,total = 591,599
    else:
        need(head==a["HEAD"],"unsupported source tree")
        index,size,total = INDEX,576,584
    names = exact_inventory() if expanded else a["inventory"](head,size)
    need(a["record"](rows)==index and [r[0] for r in rows]==names,"frozen index")

    def check(row):
        name,pin,syntax,raw_status,route,products = row
        raw = a["pinned"](Path(name),pin)
        if raw_status:
            need(invoke(exe,raw)==(raw_status,digest(b"")),name+" raw refusal")
        need(products,name+" empty reference")
        for prefix,expected in products:
            request = (b"composite\n" if route=="composite" else b"")+prefix.encode()+raw
            code,actual = invoke(exe,request)
            need(code==0 and actual==expected,name+" "+route+" "+str(code)+" "+actual)
        return len(products)

    ctl = runpy.run_path(str(CAP/"inputs/corpus.py"))
    legacy = runpy.run_path(str(CAP/"legacy/corpus.py"))
    history = json.loads((CAP/"residual/audit.json").read_bytes())
    negatives = ctl["controls"](legacy,CAP,history,exe)
    with ThreadPoolExecutor(max_workers=2) as workers:
        count = sum(workers.map(check,rows))
    need((exact_inventory() if expanded else a["inventory"](head,size))==names and digest(exe.read_bytes())==actual_program,"changed during replay")
    need(count==total and negatives==74,"coverage")
    return dict(schema="hepta.audit.single-native-cli.v1",revision=head,records=index,
                program=actual_program,program_bytes=exe.stat().st_size,programs_supplied=1,
                files=len(names),identical_artifacts=count,legacy_refusals=negatives,
                preserved_raw_refusals=sum(bool(r[3]) for r in rows),
                prefixes=Counter(r[4] for r in rows),outputs_executed=False,
                scope="Same fixed source corpus and same products. No claim of machine refinement.")


if __name__=="__main__":
    if sys.argv[2:] not in ([],["--index-7f2349d"]) or len(sys.argv)<2 or not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise SystemExit("use python3 -IB single.py PROGRAM [--index-7f2349d]")
    print(json.dumps(main(Path(sys.argv[1]).resolve(strict=True),len(sys.argv)==3),sort_keys=True,indent=2))
