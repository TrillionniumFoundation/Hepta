"""Exact official Debian user-mode emulator/toolchain retrieval into a new directory.

No apt install, package maintainer script, kernel binfmt registration or system
write. Download trusted official repository Release, verify with existing
Debian archive keyring and then exact signed Packages.xz + every payload hash.
If the exact snapshot is no longer available, fail rather than silent upgrade.
"""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import argparse,hashlib,json,lzma,subprocess,concurrent.futures,shutil
BASE="https://deb.debian.org/debian/"
RELEASE_SHA="bfacad4ca61899ce20d4a0d439f29339f66541561b67506364efb88e27dee870"
AUTH_SHA="85db0e6a65df5e63f8fc362ea469eac0f123df5b639a7eefdd08435cac082e83"
INDEX_SHA="be3d7d96a040eda0505c1808cccc67f183bbc05dff0842c50f88e6c396557412"
SIGNERS={"04B54C3CDCA79751B16BC6B5225629DF75B188BD",
         "41587F7DB8C774BCCF131416762F67A0B2C39DE4","B8B80B5B623EAB6AD8775C45B7C5D7D6350947F8"}
NAMES=("qemu-user","binutils-aarch64-linux-gnu","gcc-14-aarch64-linux-gnu-base",
       "cpp-14-aarch64-linux-gnu","gcc-14-aarch64-linux-gnu","libc6-arm64-cross",
       "libc6-dev-arm64-cross","linux-libc-dev-arm64-cross","libgcc-14-dev-arm64-cross","libgcc-s1-arm64-cross")
sha=lambda b:hashlib.sha256(b).hexdigest()

def fetch(relative,path,expected,size=None,staged=None):
    assert not path.exists() and not relative.startswith("/") and ".." not in relative.split("/")
    if staged is None:
        subprocess.run(["curl","--fail","--location","--max-time","240","--retry","0","-sS",BASE+relative,"-o",str(path)],check=True,timeout=250)
        b=path.read_bytes()
    else:
        # Download-only staging is not trusted by filename: the same exact
        # digest and size must pass before any copy/extraction or execution.
        candidate=staged/Path(relative).name
        assert candidate.is_file() and not candidate.is_symlink()
        b=candidate.read_bytes()
    assert sha(b)==expected and (size is None or len(b)==size)
    if staged is not None:
        with path.open("xb") as out:out.write(b)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--staged-downloads",type=Path)
    a=ap.parse_args();base=a.output.resolve();assert shutil.disk_usage(base.parent).free>=4<<30;base.mkdir(exist_ok=False)
    staged=a.staged_downloads.resolve(strict=True) if a.staged_downloads else None
    keyring=Path("/usr/share/keyrings/debian-archive-keyring.pgp")
    fetch("dists/trixie/InRelease",base/"InRelease",RELEASE_SHA,staged=staged)
    sig=subprocess.run(["sqv","--keyring",str(keyring),"--cleartext","--output",str(base/"Release"),str(base/"InRelease")],capture_output=True,check=True)
    assert set(sig.stdout.decode().split())==SIGNERS and not sig.stderr
    assert sha((base/"Release").read_bytes())==AUTH_SHA
    text=(base/"Release").read_text()
    assert ("Origin: Debian" in text and "Codename: trixie" in text and
        INDEX_SHA+"  9679304 main/binary-amd64/Packages.xz" in text)
    (base/"signature.stdout").write_bytes(sig.stdout);(base/"signature.stderr").write_bytes(sig.stderr)
    fetch("dists/trixie/main/binary-amd64/Packages.xz",base/"Packages.xz",INDEX_SHA,9679304,staged=staged)
    packages={}
    for block in lzma.decompress((base/"Packages.xz").read_bytes()).decode().split("\n\n"):
        d=dict(line.split(": ",1) for line in block.splitlines() if ": " in line and not line.startswith(" "))
        if d.get("Package") in NAMES:
            assert d["Package"] not in packages
            packages[d["Package"]]={k:d[k] for k in ("Package","Version","Filename","Size","SHA256")}
    assert set(packages)==set(NAMES)
    cache=base/"downloads";cache.mkdir()
    def get(n):
        row=packages[n];path=cache/Path(row["Filename"]).name
        fetch(row["Filename"],path,row["SHA256"],int(row["Size"]),staged=staged)
        return n,path
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:files=dict(ex.map(get,NAMES))
    root=base/"root";root.mkdir()
    for n in NAMES:
        if n=="qemu-user":
            # Only aarch64 emulator binary, no other guests or package hooks.
            p=subprocess.Popen(["dpkg-deb","--fsys-tarfile",str(files[n])],stdout=subprocess.PIPE)
            listing=subprocess.run(["tar","-t"],stdin=p.stdout,capture_output=True,check=True)
            p.stdout.close();assert p.wait()==0
            entries=[x for x in listing.stdout.decode().splitlines() if x.endswith("/qemu-aarch64")]
            assert entries==["./usr/bin/qemu-aarch64"]
            p=subprocess.Popen(["dpkg-deb","--fsys-tarfile",str(files[n])],stdout=subprocess.PIPE)
            subprocess.run(["tar","-x","-C",str(root),entries[0]],stdin=p.stdout,check=True)
            p.stdout.close();assert p.wait()==0
        else:subprocess.run(["dpkg-deb","-x",str(files[n]),str(root)],check=True)
    (base/"package-identities.json").write_text(json.dumps(packages,indent=2,sort_keys=True)+"\n")
    report={"official_release_sha256":RELEASE_SHA,"signed_release_body_sha256":AUTH_SHA,
            "signed_package_index_sha256":INDEX_SHA,"verified_signers":sorted(SIGNERS),
            "existing_archive_keyring_sha256":sha(keyring.read_bytes()),"packages":packages,
            "workspace_extraction_only":True,"system_install":False}
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()
