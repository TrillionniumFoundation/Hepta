"""Source-only phone generation and complete observations of every on-disk record."""
from struct import unpack_from
from types import SimpleNamespace
from plan import r
import persist_plan as old
from persist_plan import need, pin, canonical
import read_route as route
import read_cases as cases
import read_stream as stream

CHECKPOINT = r'''for folder in store/request-archive-v11 store/request-audit; do
    for file in "$folder"/*.json; do
        test -f "$file" && test ! -L "$file" || exit 95
        name=$(basename "$file" .json)
        test "$(( $(printf %s "$name" | wc -c) ))" -eq 64 || exit 95
        printf %s "$name"
        sha256sum "$file" | head -c 64
    done
done
for file in store/entry0 store/entry1; do
    test -f "$file" && test ! -L "$file" || exit 95
    sha256sum "$file" | head -c 64
done'''


class Replay(old.Replay):
    def __init__(self,root,seed):
        fixtures = SimpleNamespace(cases=lambda:cases.cases_for(root))
        generate = route.special(old.Replay.__init__,router=route,layout=route.layout(),fixtures=fixtures)
        generate(self,root,seed)
        self.files.update(cases.files(root))
        lines = []
        trial = 0
        for row in self.rows:
            if row.startswith("check t"+str(trial)+" "):
                if trial==0:
                    lines.extend(["cp sample0 store/entry0", "cp sample1 store/entry1",
                                  "chmod 400 store/entry0 store/entry1"])
                if trial in (2,3):
                    source = "changed" if trial==2 else "sample0"
                    lines.extend(["rm store/entry0","cp "+source+" store/entry0","chmod 400 store/entry0"])
                trial += 1
            lines.append(row)
            if row=="cat response" and len(lines)>1 and lines[-2].startswith("check t"):
                lines.append(CHECKPOINT)
        need(trial==lines.count(CHECKPOINT)==len(self.events),"checkpoint all service exits")
        self.files["driver"] = ("\n".join(lines)+"\n").encode()
        need(not any(b"\x7fELF" in blob for blob in self.files.values()), "no executable upload")
        self.report.update(files=len(self.files),upload_bytes=sum(map(len,self.files.values())),
                           uploaded=pin(canonical({k:pin(v) for k,v in self.files.items()})),
                           driver_sha256=pin(self.files["driver"]),catalog_sha256=cases.CATALOG)

    def check(self,data,diagnostics=False):
        start = sum(size for _,_,size in self.runs)
        result = dict(build=old.Build.check(self,data[:start]),sessions=[])
        code = self.programs["./service"][1]
        records = []
        for label,src,name,spec in self.events:
            rc,ns,untouched = unpack_from("<3Q",data,start+len(code))
            n = len(code)*2+24+rc
            raw = data[start:start+n]
            start += n
            need(raw.startswith(code) and raw.endswith(code) and len(raw)==n and
                 32768<=rc<=131072 and 0<ns<20000000000 and untouched==0,"complete service "+label)
            out = raw[len(code)+24:-len(code)]
            item = stream.measure(label,pin(src),out,raw,ns,pin(code))
            stream.validate(item,records)
            check = stream.files(records)
            need(data[start:start+len(check)]==check, "two private namespaces after "+label)
            item["files_sha256"] = pin(check)
            start += len(check)
            item["asset_hashes"] = [data[start+i*64:start+(i+1)*64].decode() for i in range(2)]
            need(item["asset_hashes"]==stream.assets(label),"current file checksums "+label)
            start += 128
            result["sessions"].append(item)
        need(start == len(data),"all physical observations")
        return result
