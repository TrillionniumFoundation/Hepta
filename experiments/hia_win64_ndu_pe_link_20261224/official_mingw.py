"""Acquire exact official MinGW packages from an authenticated historical Debian index.

Workspace extraction only. No package installation, hooks, system registration
or host OS/session change; refuse if exact snapshot unavailable or disk bound.
"""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import argparse,hashlib,json,lzma,subprocess,concurrent.futures,shutil,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"hia_linux_arm64_ndu_emulated_20261224"))
from official_toolchain import fetch,RELEASE_SHA,AUTH_SHA,INDEX_SHA,SIGNERS,sha
NAMES=("binutils-mingw-w64-x86-64","gcc-mingw-w64-base","gcc-mingw-w64-x86-64-posix",
       "gcc-mingw-w64-x86-64-posix-runtime","mingw-w64-common","mingw-w64-x86-64-dev")
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--authenticated-archive",type=Path,required=True);ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args();base=a.output.resolve();archive=a.authenticated_archive.resolve()
    assert not base.exists() and shutil.disk_usage(base.parent).free>=5<<30
    keyring=Path("/usr/share/keyrings/debian-archive-keyring.pgp")
    assert sha((archive/"InRelease").read_bytes())==RELEASE_SHA
    base.mkdir()
    sig=subprocess.run(["sqv","--keyring",str(keyring),"--cleartext","--output",str(base/"Release"),str(archive/"InRelease")],capture_output=True,check=True)
    assert set(sig.stdout.decode().split())==SIGNERS and not sig.stderr
    assert sha((base/"Release").read_bytes())==AUTH_SHA
    assert INDEX_SHA+"  9679304 main/binary-amd64/Packages.xz" in (base/"Release").read_text()
    index=(archive/"Packages.xz").read_bytes();assert len(index)==9679304 and sha(index)==INDEX_SHA
    packages={}
    for block in lzma.decompress(index).decode().split("\n\n"):
        d=dict(line.split(": ",1) for line in block.splitlines() if ": " in line and not line.startswith(" "))
        if d.get("Package") in NAMES:
            assert d["Package"] not in packages
            packages[d["Package"]]={k:d[k] for k in ("Package","Version","Filename","Size","SHA256","Installed-Size")}
    assert set(packages)==set(NAMES)
    estimated=sum(int(d["Size"])+1024*int(d["Installed-Size"]) for d in packages.values())
    assert shutil.disk_usage(base).free-estimated>=int(3.5*(1<<30))
    cache=base/"downloads";cache.mkdir()
    def get(n):
        row=packages[n];path=cache/Path(row["Filename"]).name
        fetch(row["Filename"],path,row["SHA256"],int(row["Size"]))
        return n,path
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:files=dict(ex.map(get,NAMES))
    root=base/"root";root.mkdir()
    for n in NAMES:
        subprocess.run(["dpkg-deb","-x",str(files[n]),str(root)],check=True)
    assert shutil.disk_usage(base).free>=int(3.5*(1<<30))
    report={"official_release_sha256":RELEASE_SHA,"signed_release_body_sha256":AUTH_SHA,
            "signed_package_index_sha256":INDEX_SHA,"verified_signers":sorted(SIGNERS),
            "existing_archive_keyring_sha256":sha(keyring.read_bytes()),"packages":packages,
            "workspace_extraction_only":True,"system_install":False}
    (base/"package-identities.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
