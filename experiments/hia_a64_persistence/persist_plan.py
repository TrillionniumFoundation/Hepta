"""Construct a private, local Android archive run using only the previous device source bootstrap."""
from struct import pack, unpack_from
from plan import r, observe
from run_cold import Case, pin, need, canonical
import run_awk as boot
from service_plan import SCRIPT, SEED, Replay as Build
import router
import mobile_link as layout
import fixtures_local as fixtures

STORE = "store/request-archive-v11/"
BLANK = "0"*64
WIRE = r"""function little(n,sz) {
    while (sz-- > 0) {
        printf "%c",n%256
        n = int(n/256)
    }
}
BEGIN {
    if (mode==1) {
        little(1,4)
        little(size,4)
        little(1048576,4)
        little(1048576,4)
        little(0,8)
    } else little(size,8)
}"""


def filename(n):
    return STORE+str(n)*64+".json"


def artifact(raw):
    unit = r.wide.admit(raw)
    model = r.n.cycle.model(unit)
    summary = {k:model[k] for k in ("functions","operations","source_bytes","source_sha256","core_sha256")}
    code = r.n.encoding.reference(unit)
    need(0 < len(code) <= 786432, "body extent")
    return code, dict(summary,text_bytes=len(code),text_sha256=pin(code))


class Replay(Build):
    def __init__(self, root, seed):
        need(pin(seed) == boot.IMAGE and pin(seed[8192:280600]) == boot.TEXT, "retained boot")
        self.files, self.runs = {}, []
        self.outputs = {"response","service","utility","prefix","checksum","linked","descriptors","hashwire",
                        "linkwire","initial","final"}
        self.rows = [SCRIPT.replace("__TRIM__","$"+"{mark%% *}"), "export LC_ALL=C",
                     'if [ "$1" = badseed ]; then', "check "+SEED+" "+"0"*64+" 91", "exit 82", "fi"]
        self.programs = {SEED:(seed,seed[8192:280600])}
        raw = router.programs(root,r)
        parts = {k:artifact(src) for k,src in raw.items()}
        bodies = {k:t for k,(t,_) in parts.items()}
        self.report = dict(programs=[dict(role=router.ROLES.get(k,"router"),number=k,**meta)
                                     for k,(_,meta) in parts.items()])
        linker = layout.source()
        checksum = (root/"examples/hia_bootstrap/sha256.hepta").read_bytes()
        self.report.update(linker=artifact(linker)[1], checksum=artifact(checksum)[1])
        for name,src in (("utility",linker),("checksum",checksum)):
            (elf,_,body,_), _ = r.reference(src)
            self.programs["./"+name] = elf,body
            self.run(SEED, Case(name,r.frame(src),elf),name)
            self.rows.append("chmod 500 "+name)
        self.rows.append(": > descriptors")
        names = []
        for k,src in raw.items():
            name = "p"+str(k)
            names.append(name)
            self.outputs.add(name)
            self.run(SEED,Case(name,r.frame(src,2),bodies[k]),name)
            self.rows.extend([f"n=$(wc -c < {name})",
                              "awk -v size=\"$n\" -v mode=1 '"+WIRE+"' > hashwire",
                              f"cat {name} >> hashwire"])
            self.generated("./checksum",Case("digest-"+name,bodies[k],bytes.fromhex(pin(bodies[k]))),"hashwire")
            off = len(self.programs["./checksum"][1])+25
            self.rows.extend(["awk -v size=\"$n\" -v mode=0 '"+WIRE+"' >> descriptors",
                              f"tail -c +{off} response | head -c 32 >> descriptors"])
        pins,table = layout.descriptors(bodies)
        linked,service = layout.expected(bodies)
        self.files["pins"] = (pack("<I5I",1,len(pins+table),1<<20,1<<20,0,0)+pins)
        self.rows.extend(["check descriptors "+pin(table)+" 95","cat pins descriptors > linkwire"])
        self.generated("./utility",Case("layout",pins+table,linked),"linkwire","linked")
        self.rows.extend(["head -c 8192 linked > prefix", "cat prefix "+" ".join(names)+" > service",
                          'pad=$(tail -c +8201 linked | head -c 8 | od -An -t u4 | awk \'{ print $1 }\')',
                          '[ "$pad" -ge 0 ] && [ "$pad" -lt 65536 ] || exit 96',
                          'head -c "$pad" /dev/zero >> service',"check service "+pin(service)+" 90",
                          "chmod 500 service"])
        self.programs["./service"] = service,b"".join(bodies.values())
        # Drive the native linker with a mismatched fragment digest and an
        # invalid descriptor extent. No rejected bytes enter the service.
        self.rows.append("cat pins descriptors > linkwire")
        self.rows.append("printf '\\000\\000\\000\\000\\000\\000\\000\\000' | "
                         f"dd of=linkwire bs=1 seek={len(pins)+24} conv=notrunc 2>/dev/null")
        self.generated("./utility",Case("invalid-size",pins+bytes(8)+table[8:],rc=0xffffffff),"linkwire")
        self.rows.append("cat pins descriptors > linkwire")
        self.rows.append("head -c 32 /dev/zero | "
                         f"dd of=linkwire bs=1 seek={len(pins)+32} conv=notrunc 2>/dev/null")
        self.generated("./utility",Case("invalid-digest",pins+table[:8]+bytes(32)+table[40:],rc=0xffffffff),"linkwire")
        self.report.update(service_sha256=pin(service),service_bytes=len(service),text_bytes=sum(map(len,bodies.values())),
                           text_sha256=pin(self.programs["./service"][1]), descriptors_sha256=pin(table))
        self.rows.append("mkdir -m 700 store")
        self.events = fixtures.cases()
        for i,(name,src,_,_) in enumerate(self.events):
            wire = self.files["t"+str(i)] = pack("<I",1)+Case(name,src).wire()
            self.rows.extend([f"check t{i} {pin(wire)} 99", "check service "+pin(service)+" 90"])
            if name == "renamed-record":
                self.rows.append(f"if [ -f {filename(3)} ]; then mv {filename(3)} {filename(5)}; fi")
            self.rows.extend([f"(cd store && ../service < ../t{i} > ../response) || exit 97",
                              "check service "+pin(service)+" 90",f"check t{i} {pin(wire)} 99","cat response"])
            if name == "renamed-record":
                self.rows.append(f"if [ -f {filename(5)} ]; then mv {filename(5)} {filename(3)}; fi")
            if name in ("publish4","after"):
                for n in range(1,5):
                    path = filename(n)
                    self.rows.extend([f'if [ -f {path} ] && [ ! -L {path} ]; then',
                                      f"  sha256sum {path} | head -c 64",
                                      "else", "  printf %s "+BLANK,"fi"])
        self.files["driver"] = ("\n".join(self.rows)+"\n").encode()
        need(not any(b"\x7fELF" in blob for blob in self.files.values()), "no executable upload")
        self.report.update(files=len(self.files), upload_bytes=sum(map(len,self.files.values())),
                           uploaded=pin(canonical({k:pin(v) for k,v in self.files.items()})),
                           driver_sha256=pin(self.files["driver"]))

    def generated(self,program,case,wire,output=""):
        slot = "w"+str(len(self.runs))
        before = len(self.rows)
        self.run(program,case,output)
        self.rows[before:] = [line.replace(" "+slot+" "," "+wire+" ") for line in self.rows[before:]]
        del self.files[slot]

    def check(self,data,diagnostics=False):
        result = {}
        cut = sum(size for _,_,size in self.runs)
        result["build"] = super().check(data[:cut])
        code = self.programs["./service"][1]
        result["records"], result["snapshots"] = [],[]
        for name,src,expected,status in self.events:
            rc,ns,unchanged = unpack_from("<3Q",data,cut+len(code))
            n = len(code)*2+24+rc
            chunk = data[cut:cut+n]
            cut += n
            need(chunk[:len(code)] == code == chunk[-len(code):] and len(chunk) == n and 0 < ns <= 20000000000
                 and unchanged == 0 and 4096 <= rc <= 69632, "service observer "+name)
            out = chunk[len(code)+24:-len(code)]
            info = unpack_from("<512Q",out)
            if diagnostics and info[33] != status:
                print("first mismatch",name,status,info[32:39],[(k,info[40+k]) for k in router.ROLES if info[40+k]],
                      [(k,info[64+k]) for k in router.SYSCALLS if info[64+k]],flush=True)
                print("tail",[(x//1024,x%1024) for x in info[352:416] if x][-35:],flush=True)
            need(info[33] == status and info[34] == src[0] and 0 < info[32] < 30000, "archive status "+name)
            fixtures.verify_reply(name,src[0],expected,out[4096:])
            row = dict(name=name,source_sha256=pin(src),status=status,elapsed_ns=ns,reported=rc,
                       result_sha256=pin(out),payload_sha256=pin(out[4096:]),before=pin(chunk[:len(code)]),
                       after=pin(chunk[-len(code):]),stream_sha256=pin(chunk),
                       fields=[[i,x] for i,x in enumerate(info) if x])
            result["records"].append(row)
            if name in ("publish4","after"):
                hashes = [data[cut+j*64:cut+(j+1)*64].decode() for j in range(4)]
                need(hashes == [pin(fixtures.file_bytes(i,name=="after")) for i in range(1,5)], "files "+name)
                result["snapshots"].append(hashes)
                cut += 256
        need(len(data) == cut, "all physical responses")
        return result
