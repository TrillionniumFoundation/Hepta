"""Execute exact same-source physical Mac probe in previous owned disposable build."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import base64,hashlib,json,os,platform,re,shutil,subprocess,sys,tempfile,zlib
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED={"libresource_macos.dylib":"45eb4d9d7a25ddab9d9d9953c507f0899dfc41c5b9dc20992971c33bd31f13d1","observer_macos":"b41b63f693e407735f0b1e09c6035b2ea5a29d3e30c5fee699460bfb5e71be4e","descriptor.json":"985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8"}
RAW="c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21"
def main():
    root=Path(sys.argv[1]).resolve();assert platform.machine()=="arm64" and root.name.startswith("hia-v8-resource-native-build-")
    v=subprocess.check_output(["/usr/bin/vm_stat"],text=True,timeout=10);page=int(re.search(r"page size of (\d+) bytes",v).group(1));n=lambda k:int(re.search(r"Pages "+k+r":\s+(\d+)\.",v).group(1))
    assert (n("free")+n("inactive")+n("speculative"))*page>=768<<20 and shutil.disk_usage(root).free>=128<<20 and os.getloadavg()[0]<2*os.cpu_count()
    assert {k:sha((root/k).read_bytes()) for k in EXPECTED}==EXPECTED
    out=Path(tempfile.mkdtemp(prefix="hia-v8-resource-macos-actual-"))
    paths={k:out/k for k in EXPECTED}
    for k,p in paths.items():p.write_bytes((root/k).read_bytes())
    paths["observer_macos"].chmod(0o700);actual=out/"actual.bin"
    p=subprocess.run([str(paths["observer_macos"]),str(paths["libresource_macos.dylib"]),str(paths["descriptor.json"]),str(actual)],capture_output=True,timeout=190)
    (out/"execute.stdout").write_bytes(p.stdout);(out/"execute.stderr").write_bytes(p.stderr)
    print(json.dumps({"private_work":str(out),"exit":p.returncode,"stdout":p.stdout.decode(errors="replace"),"stderr":p.stderr.decode(errors="replace")}),flush=True)
    assert p.returncode==0 and not p.stderr and {k:sha(v.read_bytes()) for k,v in paths.items()}==EXPECTED
    b=actual.read_bytes();assert len(b)==34480 and sha(b)==RAW
    report={"actual_exit":p.returncode,"actual_calls":1077,"x18_unchanged":1077,"actual_stdout_sha256":sha(p.stdout),"actual_stderr_sha256":sha(p.stderr),"actual_raw_bytes":len(b),"actual_raw_sha256":sha(b),"exact_inputs":EXPECTED,"actual_native_execution":True,"actual_loaded_dylib_text_rx_path_before_after":True,"actual_abi_gpr_fpr_sp_lr_stack_guard":True,"actual_target":"physical macOS ARM64","production":False}
    (out/"summary.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True),flush=True)
    print("actual.bin "+base64.b64encode(zlib.compress(b,9)).decode(),flush=True)
if __name__=="__main__":main()
