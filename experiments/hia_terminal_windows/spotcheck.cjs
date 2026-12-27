// Independent V8 review of reference bytes on the 210 public terminal cases.
// No native loading. Read the original decimal strings to avoid lossy JSON numbers.
function review(reference, source) {
    const cases = JSON.parse(source.replace(/"arguments":\[(\d+),(\d+)\]/g,
        '"arguments":["$1","$2"]')).cases;
    if (cases.length !== 210) throw Error("public row count");
    const counts = {};
    for (const [plan, hex] of Object.entries(reference)) {
        const x64 = plan === "x86" || plan === "small";
        const code = hex.match(/../g).map(x=>parseInt(x,16));
        for (const row of cases) {
            if (row.function !== "wsp_terminal_majority" || !row.arguments.every(x=>typeof x==="string"))
                throw Error("unexpected inputs");
            const [a,b] = row.arguments.map(BigInt);
            const R = x64 ? {1:a,2:b} : {0:a,1:b,31:0n};
            let pc=0, left, right;
            function read(i) {
                if (!(i in R)) throw Error("undefined register");
                return R[i];
            }
            function set(i,v) {
                if (!(x64 ? [0,1,2,8,9] : [0,1,2,3,4,5,6,7,9]).includes(i))
                    throw Error("nonvolatile/reserved register");
                R[i]=v;
            }
            function take(n) {
                let r=0n;
                for (let i=0;i<n;++i) r+=BigInt(code[pc++])<<BigInt(i*8);
                return r;
            }
            for (;;) {
                if (pc>=code.length) throw Error("missing return");
                if (x64) {
                    let op=code[pc++], rex=0;
                    if (op===195) break;
                    if (op>=64 && op<=79) { rex=op; op=code[pc++]; }
                    if (op>=184 && op<192) {
                        set(op-184+8*(rex&1),take(rex&8?8:4));
                        continue;
                    }
                    const cc=op===15?code[pc++]-64:null, field=code[pc++];
                    const l=(field>>3&7)+2*(rex&4), r=(field&7)+8*(rex&1);
                    if (field<192 || !(rex&8)) throw Error("not register-only");
                    if (op===57) { left=read(r); right=read(l); }
                    else if (op===131 && l===7) { left=read(r); right=BigInt.asUintN(64,BigInt.asIntN(8,take(1))); }
                    else if (op===15) {
                        const yes={4:left===right,7:left>right,2:left<right}[cc];
                        if (yes===undefined) throw Error("condition");
                        set(l,yes?read(r):read(l));
                    } else throw Error("unknown AMD64 opcode");
                } else {
                    const op=Number(take(4)), d=op&31, l=op>>>5&31, r=op>>>16&31;
                    if (op===0xd65f03c0) break;
                    if ((op>>>23)===421) set(d,BigInt(op>>>5&65535)<<BigInt((op>>>21&3)*16));
                    else if ((op>>>22)===964 && d===31) { left=read(l); right=BigInt(op>>>10&4095); }
                    else if ((op>>>21)===1880 && d===31 && !(op&0xfc00)) { left=read(l); right=read(r); }
                    else if ((op>>>21)===1236 && !(op&0x800)) {
                        const yes={0:left===right,3:left<right,8:left>right,9:left<=right}[op>>>12&15];
                        if (yes===undefined) throw Error("condition");
                        set(d,yes?read(l):BigInt.asUintN(64,read(r)+BigInt(op>>>10&1)));
                    } else throw Error("unknown ARM64 opcode");
                }
            }
            if (pc!==code.length || row.expected.status!=="returned" ||
                read(0)!==BigInt(row.expected.values[0])) throw Error("result mismatch");
        }
        counts[plan]=cases.length;
    }
    return counts;
}

if (require.main === module) {
    const raw=require("node:fs").readFileSync(process.argv[2]);
    if (require("node:crypto").createHash("sha256").update(raw).digest("hex") !==
        "9d002723eaf78aaf6fc5c156f3123a330eeff94f91722f71c8e0c1fffdcf9607")
        throw Error("workload identity");
    console.log(JSON.stringify(review(require("./reference.json"),raw.toString("utf8"))));
}
