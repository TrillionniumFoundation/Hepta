"""Source-only phone generation and complete observations of every on-disk record."""
from struct import unpack_from
from types import SimpleNamespace
from plan import r
import persist_plan as old
from persist_plan import need, pin, canonical
import bulk_route as route
import bulk_layout
import bulk_cases as cases
import bulk_stream as stream

CHECKPOINT = r'''for folder in store/a/request-archive-v11 store/a/request-audit store/b/request-archive-v11 store/b/request-audit; do
    test -d "$folder" || continue
    for file in "$folder"/*.json; do
        test -f "$file" && test ! -L "$file" || exit 95
        name=$(basename "$file" .json)
        test "$(( $(printf %s "$name" | wc -c) ))" -eq 64 || exit 95
        printf %s "$name"
        sha256sum "$file" | head -c 64
    done
done
for file in store/blob-* store/page-* store/publication.lock store/stage-*; do
    test -e "$file" || continue
    test -f "$file" && test ! -L "$file" || exit 95
    printf %s "${file#store/}"
    sha256sum "$file" | head -c 64
done'''


class Replay(old.Replay):
    def __init__(self,root,seed):
        fixtures = SimpleNamespace(cases=lambda:cases.cases_for(root))
        generate = route.special(old.Replay.__init__,router=route,layout=bulk_layout.layout(),fixtures=fixtures)
        generate(self,root,seed)
        self.files.update(cases.files(root))
        self.report["observer_cpu_seconds"] = bulk_layout.CPU_SECONDS
        start = self.rows.index("mkdir -m 700 store")+1
        lines = self.rows[:start]
        lines.extend(["mkdir -m 700 store/a store/b",": > store/publication.lock","chmod 400 store/publication.lock"])
        self.outputs.update({"piece","response2"})
        lines.append("cat"+" unit"*16+" > piece")
        for k,n in cases.SIZES.items():
            dst = "store/"+cases.filename(k)
            if k=="tiny":
                lines.append("cat unit unit > "+dst)
            else:
                lines.append("cat"+" piece"*(n>>20)+" > "+dst)
            if k in ("tiny","tail"):
                ch = r"\377" if k=="tiny" else "z"
                lines.append("printf '"+ch+"' | dd of="+dst+" bs=1 seek="+str(n-1)+" conv=notrunc 2>/dev/null")
            if k=="over":
                lines.append("printf Y >> "+dst)
            lines.extend(["chmod 400 "+dst,"check "+dst+" "+cases.identity(k,True)+" 98"])
        lines.append("rm piece")
        for i,(label,_,_,_) in enumerate(self.events):
            if label=="right":
                continue
            pair = label=="left"
            indices = (i,i+1) if pair else (i,)
            launches = []
            outputs = []
            for j in indices:
                actor = self.events[j][1][32:33].decode()
                target = "response" if j==i else "response2"
                lines.append(f"check t{j} "+pin(self.files[f"t{j}"])+" 99")
                launches.append(f"(cd store/{actor} && ../../service < ../../t{j} > ../../{target})")
                outputs.append(target)
            identity = "check service "+self.report["service_sha256"]+" 90"
            lines.append(identity)
            if pair:
                lines.extend([launches[0]+" &","left=$!",launches[1]+" &","right=$!",
                              "a=0; b=0","wait \"$left\" || a=$?","wait \"$right\" || b=$?",
                              '[ "$a" = 0 ] && [ "$b" = 0 ] || exit 97'])
            else:
                lines.append(launches[0]+" || exit 97")
            lines.extend([identity,"cat "+" ".join(outputs),CHECKPOINT])
        need(lines.count(CHECKPOINT)==len(self.events)-1,"checkpoint after each batch")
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
                 32768<=rc<=300000 and 0<ns<600000000000 and untouched==0,"complete service "+label)
            out = raw[len(code)+24:-len(code)]
            item = stream.measure(label,pin(src),out,raw,ns,pin(code))
            stream.validate(item,records)
            check = b"" if label=="left" else stream.files(records)
            need(data[start:start+len(check)]==check, "two private namespaces after "+label)
            item["files_sha256"] = pin(check)
            start += len(check)
            assets = b"" if label=="left" else stream.assets(label)
            need(data[start:start+len(assets)]==assets,"all private files "+label)
            item["assets_sha256"] = pin(assets)
            start += len(assets)
            result["sessions"].append(item)
        need(start == len(data),"all physical observations")
        stream.concurrent(result["sessions"])
        return result
