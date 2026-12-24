"""Native Mac and existing NDK API24 link/observer build. No observer execution."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import base64,hashlib,json,os,platform,re,shutil,subprocess,sys,tempfile,zlib
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED={
"mac-resource.o":"ffc761c8081f3150e50c4ae884cd283a339aac70bd6f03eca1b7b7aa1041ab76",
"android-resource.o":"92ebf3276ea1035963d86893e293e2489e986c5e9821a17b857f013bc9c5f0e4",
"observer_macos.c":"2ce9b2cd3697aa49d33d6fe32555d92221c05733b8a09a87860be38fae9a2a74",
"observer_android.c":"1216bfbb9cbdd98062e2d7fc7ff6292d755951b68f9921adccaf9bb39e5eaab1",
"observer_macos.S":"357e5b273583f97ec4595e01717d3aeab92751edd1d3723721f49160a9a81fd4",
"observer_android.S":"5fba104ec38700385a2590f414839e5d36e840e84a38db06cf5f613e4ba57842",
"descriptor.json":"985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8"}
def main():
    assert platform.machine()=="arm64"
    v=subprocess.check_output(["/usr/bin/vm_stat"],text=True,timeout=10)
    page=int(re.search(r"page size of (\d+) bytes",v).group(1))
    n=lambda k:int(re.search(r"Pages "+k+r":\s+(\d+)\.",v).group(1))
    assert (n("free")+n("inactive")+n("speculative"))*page>=768<<20 and shutil.disk_usage("/tmp").free>=128<<20 and os.getloadavg()[0]<2*os.cpu_count()
    payload=json.load(sys.stdin);assert set(payload)==set(EXPECTED)
    files={k:zlib.decompress(base64.b64decode(v,validate=True)) for k,v in payload.items()}
    assert {k:sha(v) for k,v in files.items()}==EXPECTED
    out=Path(tempfile.mkdtemp(prefix="hia-v8-resource-native-build-"))
    for k,v in files.items():(out/k).write_bytes(v)
    clang=subprocess.check_output(["/usr/bin/xcrun","--find","clang"],text=True,timeout=10).strip()
    ndk=Path.home()/"Library/Android/sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/darwin-x86_64/bin/aarch64-linux-android24-clang"
    assert ndk.is_file()
    (out/"exports.txt").write_text("_source_plan_byte_length\n_source_plan_word_count\n_source_plan_word\n")
    (out/"exports.map").write_text("{ global: source_plan_byte_length; source_plan_word_count; source_plan_word; local: *; };\n")
    reports=[]
    def run(label,cmd):
        p=subprocess.run(cmd,cwd=out,capture_output=True,timeout=60)
        (out/(label+".stdout")).write_bytes(p.stdout);(out/(label+".stderr")).write_bytes(p.stderr)
        reports.append({"id":label,"exit":p.returncode,"stdout_sha256":sha(p.stdout),"stderr_sha256":sha(p.stderr),"stdout_bytes":len(p.stdout),"stderr_bytes":len(p.stderr)})
        if p.returncode!=0:
            print(json.dumps({"private_work":str(out),"failed":label,"stderr":p.stderr.decode(errors="replace")[-3000:]}),flush=True);raise SystemExit(1)
    run("mac-link",[clang,"-arch","arm64","-mmacosx-version-min=13.0","-dynamiclib","-Wl,-undefined,error","-Wl,-exported_symbols_list,exports.txt","-Wl,-install_name,@rpath/libresource_macos.dylib","mac-resource.o","-o","libresource_macos.dylib"])
    run("mac-observer",[clang,"-arch","arm64","-mmacosx-version-min=13.0","-O2","-Wall","-Wextra","-Werror","observer_macos.c","observer_macos.S","-o","observer_macos"])
    run("android-link",[str(ndk),"-shared","-Wl,--no-undefined","-Wl,-z,noexecstack","-Wl,-z,relro","-Wl,-z,now","-Wl,--version-script=exports.map","-Wl,-soname,libresource_android.so","android-resource.o","-o","libresource_android.so"])
    run("android-observer",[str(ndk),"-fPIE","-pie","-O2","-Wall","-Wextra","-Werror","observer_android.c","observer_android.S","-Wl,-z,noexecstack","-Wl,-z,relro","-Wl,-z,now","-o","observer_android","-ldl"])
    assert {k:sha((out/k).read_bytes()) for k in files}==EXPECTED
    products={k:(out/k).read_bytes() for k in ("libresource_macos.dylib","observer_macos","libresource_android.so","observer_android")}
    report={"private_work":str(out),"input_hashes":EXPECTED,"products":{k:{"sha256":sha(v),"bytes":len(v)} for k,v in products.items()},"commands":reports,"macos_clang":subprocess.check_output([clang,"--version"],text=True).splitlines()[0],"android_ndk_clang":subprocess.check_output([str(ndk),"--version"],text=True).splitlines()[0],"hia_body_compiled_by_clang":False,"actual_device_execution":False}
    (out/"build-report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True),flush=True)
    for k,b in products.items():print(k+" "+base64.b64encode(zlib.compress(b,9)).decode(),flush=True)
if __name__=="__main__":main()
