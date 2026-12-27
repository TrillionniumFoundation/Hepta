"""Call only fixed published bytesum results in the project's isolated observer."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
root,out=[Path(v).resolve(strict=True) for v in sys.argv[1:]]
sys.path.insert(0,str(root))
from tools.qualify_hia_selfhost import digest, hash_reference, invoke

orig="73ccc6835e2bb924795067013ff83c7757e9cb859d3f36a27060eb16f879d794"
edited="83114c9b755253c68a2a50c1fa16e9c4afa5523b9f610f623b16ea3282ed742a"
cases=[b"",b"HIA native bootstrap",bytes(range(256))*4,*[bytes((j*53+23)%256 for j in range(n))
                                                       for n in (1,7,8,15,16,31,32,63,64,65,4095,4096,4097,32768)]]
runs={}
with TemporaryDirectory() as folder:
    directory=Path(folder)
    for stage in ("B0","B3","M3"):
        src=(out/("sample-"+stage+".image.bin")).read_bytes()
        assert digest(src)==(edited if stage=="M3" else orig)
        assert len(src)==1549
        if stage=="B0":
            baseline=src
        if stage=="M3":
            assert src[:7]==baseline[:7] and src[8:]==baseline[8:] and (baseline[7],src[7])==(64,80)
        image=directory/(stage+".bin")
        image.write_bytes(src)
        rows=[]
        for i,raw in enumerate(cases):
            result,buf=invoke(directory,stage+"-test-"+str(i),image,raw,capacity=1,workspace_size=1)
            assert result["status"]=="returned" and result["abi_status"]==0
            assert result["source_unchanged"] and not result["forbidden_compiler_modules_loaded"]
            value=hash_reference(raw)
            assert result["core_u32"]==value and buf==bytes([value&255])
            rows.append(dict(size=len(raw),sha256=digest(raw),result=value,byte=buf[0]))
        runs[stage]=rows
assert runs["B0"]==runs["B3"]==runs["M3"]
print(json.dumps(dict(stages=list(runs),calls=sum(map(len,runs.values())),changed_offset=7,
                      original=orig,modified=edited,matched=runs["B0"]),sort_keys=True,indent=2))
