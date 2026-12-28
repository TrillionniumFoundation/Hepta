"""Source-only phone generation and complete observations of every on-disk record."""
from struct import unpack_from
from types import SimpleNamespace
from plan import r
import persist_plan as old
from persist_plan import need, pin, canonical
import store_route as route
import store_cases as cases
import store_stream as stream

CHECKPOINT = r'''for folder in store/request-archive-v11 store/request-audit; do
    for file in "$folder"/*.json; do
        test -f "$file" && test ! -L "$file" || exit 95
        name=$(basename "$file" .json)
        test "$(( $(printf %s "$name" | wc -c) ))" -eq 64 || exit 95
        printf %s "$name"
        sha256sum "$file" | head -c 64
    done
done
for file in store/blob-* store/page-* store/stage-*; do
    test -e "$file" || continue
    test -f "$file" && test ! -L "$file" || exit 95
    printf %s "${file#store/}"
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
                    for key in cases.ISSUED:
                        path = "store/"+cases.filename(key)
                        lines.extend(["cp "+key+" "+path,"chmod 400 "+path])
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
                 32768<=rc<=300000 and 0<ns<20000000000 and untouched==0,"complete service "+label)
            out = raw[len(code)+24:-len(code)]
            item = stream.measure(label,pin(src),out,raw,ns,pin(code))
            stream.validate(item,records)
            check = stream.files(records)
            need(data[start:start+len(check)]==check, "two private namespaces after "+label)
            item["files_sha256"] = pin(check)
            start += len(check)
            assets = stream.assets(label)
            need(data[start:start+len(assets)]==assets,"all private files "+label)
            item["assets_sha256"] = pin(assets)
            start += len(assets)
            result["sessions"].append(item)
        need(start == len(data),"all physical observations")
        return result
