"""Exact byte grammar for the three reference functions. No executable loading."""
from hashlib import sha256
from struct import unpack_from
import subprocess

ORACLE = "67ea7908c6ab98e4e3130a98ccf4e57e83b651334cfe7339f7f44b5d67f38aa2"
REFS = {
    1: "97e54ef1c83bfa307c57ae01d530f0c6400cea09b491d36b8e7e5993a7039dd3",
    2: "c856ad846cc240d21bee1433112715f87488070ac20deeb15628a66606f7c706",
    4: "41442ecb0be3bf5a7b108f0ae9d5024f030b11321e54de8b7fbd1a10944eb6c4",
}
ENV = {"LC_ALL":"C", "PATH":"/usr/bin:/bin"}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def section(raw):
    need(raw[:7] == b"\x7fELF\x02\x01\x01" and raw[16:20] == b"\x01\x00\x3e\x00", "x64 ET_REL")
    start, = unpack_from("<Q", raw, 40)
    size, count, names = unpack_from("<HHH", raw, 58)
    need(size == 64, "section header")
    rows = [unpack_from("<IIQQQQIIQQ", raw, start+i*size) for i in range(count)]
    table = rows[names][4]
    sections = {raw[table+h[0]:].split(b"\0",1)[0]:h for h in rows}
    t = sections[b".text"]
    need(t == rows[1] and t[1:4] == (1,6,0) and
         not any(h[1] in (4,9) and h[5] and h[7] == 1 for h in rows), "text relocation")
    text = raw[t[4]:t[4]+t[5]]
    symbols = sections[b".symtab"]
    need(symbols[9] == 24, "symbol size")
    names = rows[symbols[6]][4]
    exports = []
    for offset in range(symbols[4],symbols[4]+symbols[5],24):
        name, info, visibility, index, address, length = unpack_from("<IBBHQQ", raw, offset)
        if info >> 4:
            exports.append((raw[names+name:].split(b"\0",1)[0], info, visibility, index, address, length))
    need(exports == [(b"both",18,0,1,0,len(text))], "both symbol and extent")
    return text


class Reader:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.trace = []
        self.edges = {}
        self.labels = {}

    def read(self, name, code, n=0):
        raw = bytes.fromhex(code)
        start = self.pos
        self.pos += len(raw)+n
        need(self.text.startswith(raw,start) and self.pos <= len(self.text), (start,name,code))
        self.trace.append((start,name,self.text[start:self.pos]))
        if n:
            return int.from_bytes(self.text[self.pos-n:self.pos],"little",signed=True)

    def mark(self, label):
        need(label not in self.labels, label)
        self.labels[label] = self.pos

    def jump(self, name, label):
        predicate = {"jb":2,"jae":3,"je":4,"jne":5,"jbe":6}[name]
        pc = self.pos
        if self.text[pc] == 0x0f:
            disp = self.read(name,f"0f8{predicate}",4)
        else:
            disp = self.read(name,f"7{predicate}",1)
        self.edges[pc] = (label,self.pos+disp)

    def error(self, status):
        need(self.read("mov","b8",4) == status, "error code")
        self.read("shl","48c1e020")
        self.read("ret","c3")

    def tally(self, offset, masked):
        # EVEX.512.F2.0F.W0 6F /r. Compressed disp8 scales by 64.
        pc = self.pos
        if masked:
            self.read("vmovdqu8","62f17fcb6f07")
        elif offset == 0:
            self.read("vmovdqu8","62f17f486f07")
        else:
            value = self.read("vmovdqu8","62f17f486f47",1)
            need(64*value == offset, "vector displacement")
        # Mask destinations zero suppressed bits. imm8 5 selects signed NLT.
        self.read("vpcmpeqb", "62f17d4b74c9" if masked else "62f17d4874c9")
        predicate = self.read("vpcmpnltb","62f37d4b3fd2" if masked else "62f37d483fd2",1)
        need(predicate == 5, "comparison predicate")
        for code in ("c461fb93c1","c461fb93ca"):
            self.read("kmovq",code)
        for code in ("f34d0fb8c0","f34d0fb8c9"):
            self.read("popcnt",code)
        self.read("add","4401c0")
        self.read("add","4401ca")
        return pc

    def loop(self, k, label, next_label):
        size = k*64
        n = 1 if size < 128 else 4
        cmp = "83fe" if n == 1 else "81fe"
        need(self.read("cmp",cmp,n) == size, "entry width")
        self.jump("jb",next_label)
        self.mark(label)
        tallies = [self.tally(i*64,False) for i in range(k)]
        need(self.read("add","4883c7" if n == 1 else "4881c7",n) == size, "pointer update")
        need(self.read("sub","83ee" if n == 1 else "81ee",n) == size, "remaining update")
        need(self.read("cmp",cmp,n) == size, "back edge width")
        self.jump("jae",label)
        return tallies

    def decode(self, words, needle):
        need(words in REFS and 0 <= needle < 256,"parameter domain")
        need(self.read("cmp","4881fe",4) == 65535, "cap")
        self.jump("jbe","check")
        self.error(1)
        self.mark("check")
        self.read("xor","31c0")
        self.read("test","85f6")
        self.jump("jne","nonempty")
        self.read("ret","c3")
        self.mark("nonempty")
        self.read("test","4885ff")
        self.jump("jne","ptr")
        self.error(2)
        self.mark("ptr")
        self.read("mov","4889f9")
        self.read("add","4801f1")
        self.jump("jae","init")
        self.error(3)
        self.mark("init")
        byte = self.pos+1
        need(self.read("mov","ba",4) == needle, "needle")
        self.read("vpbroadcastb","62f27d487aca")
        need(self.read("mov","ba",4) == 192, "signed threshold")
        self.read("vpbroadcastb","62f27d487ad2")
        self.read("xor","31d2")
        tallies = []
        if words > 1:
            tallies.extend(self.loop(words,"big","single"))
        self.mark("single")
        tallies.extend(self.loop(1,"one","rest"))
        self.mark("rest")
        self.read("test","85f6")
        self.jump("je","finish")
        self.read("mov","89f1")
        need(self.read("mov","41ba",4) == 1, "mask seed")
        self.read("shl","49d3e2")
        self.read("dec","49ffca")
        self.read("kmovq","c4c1fb92da")
        tail = self.tally(0,True)
        self.mark("finish")
        self.read("shl","c1e210")
        self.read("or","09d0")
        self.read("vzeroupper","c5f877")
        self.read("ret","c3")
        need(self.pos == len(self.text), "trailing instructions")
        need(all(self.labels[label] == target for label,target in self.edges.values()), "branch target")
        return dict(needle_offset=byte, instructions=len(self.trace), labels=self.labels,
                    full_loads=tallies, masked_load=tail, branches=len(self.edges))

    def crosscheck(self, obj):
        listing = subprocess.check_output(["/usr/bin/objdump","-d","-w","-M","intel","-j",".text",obj],
                                          env=ENV, text=True, timeout=15)
        rows = []
        for line in listing.splitlines():
            if "\t" not in line:
                continue
            addr, data, asm = line.split("\t")
            pc = int(addr.strip()[:-1],16)
            rows.append((pc,asm.split()[0],bytes.fromhex(data)))
            if pc in self.edges:
                need(int(asm.split()[1],16) == self.edges[pc][1], "objdump branch")
        need(rows == self.trace, "objdump decoding")


def assemble_all(oracle, work, expected):
    source = oracle.read_bytes()
    need(digest(source) == ORACLE, "pinned oracle.S")
    (work/"oracle.S").write_bytes(source)
    obj = work/"sample.o"
    reports = {}
    for k, pin in REFS.items():
        variants = {}
        baseline = None
        for q in [10]+[i for i in range(256) if i != 10]:
            cmd = ["/usr/bin/as","--64","--defsym",f"WORDS={k}","--defsym",f"NEEDLE={q}",
                   "oracle.S","-o","sample.o"]
            result = subprocess.run(cmd,cwd=work,env=ENV,capture_output=True,timeout=15)
            need(result.returncode == 0 and not result.stdout and not result.stderr,"assembly failed")
            raw = obj.read_bytes()
            text = section(raw)
            need(text == expected[k,q],("HIA ledger text disagreement",k,q))
            reader = Reader(text)
            meta = reader.decode(k,q)
            if q == 10:
                need(digest(raw) == pin, "reference object identity")
                reader.crosscheck(obj)
                baseline = bytearray(text)
                report = dict(**meta, object_sha256=pin, text_sha256=digest(text), text_size=len(text))
            baseline[report["needle_offset"]] = q
            need(baseline == text, ("non-immediate text change",k,q))
            variants[q] = bytes([q])+sha256(text).digest()
        family = digest(b''.join(variants[q] for q in range(256)))
        reports[k] = dict(**report, family_sha256=family, variants=len(variants))
    return reports
