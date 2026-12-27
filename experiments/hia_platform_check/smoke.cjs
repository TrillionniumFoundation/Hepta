// Independent BigInt smoke test. Only the three exact ZIP layouts pinned below.
"use strict";

function probe(seven, aar, xc) {
    function need(ok, reason) {
        if (!ok) throw Error(reason);
    }
    function hex(b) {
        return Array.from(b, v => v.toString(16).padStart(2,"0")).join("");
    }
    function layout(inputs) {
        const [q,a,x] = inputs;
        const leaf = "0008019b000003ebc0035fd6";
        need(hex(q.slice(4982+60,4982+83)) === "4889c8480fafc24989c24d01c24d89d34d29cb4c89d8c3", "win64");
        const d = 16384;
        need(hex(a.slice(d+1032,d+1068)) === "fd7bbfa9fd030091e00302aae10303aae20304aae30305aa48000094fd7bc1a8c0035fd6", "jni");
        need(hex(a.slice(d+1344,d+1356)) === leaf, "android");
        for (const [offset,platform] of [[6832,"02000000"],[2774,"07000000"]]) {
            const obj = offset + 1792;
            need(hex(x.slice(obj+192,obj+196)) === platform, "platform");
            need(hex(x.slice(obj+320,obj+332)) === leaf, "ios");
        }
    }
    const inputs = [seven,aar,xc];
    layout(inputs);
    const rejected = [];
    for (const [i,k,label] of [
        [0,4982+62,"win64"], [1,16384+1042,"jni"], [1,16384+1346,"android"],
        [2,6832+1792+192,"platform"],[2,2774+1792+322,"ios"]
    ]) {
        const changed = inputs.slice();
        changed[i] = new Uint8Array(changed[i]);
        changed[i][k] ^= 1;
        try { layout(changed); } catch (e) { if (e.message === label) rejected.push(label); }
    }
    need(rejected.length === 5, "negative controls");
    // The pinned uncompressed manifest contains integers too wide for JSON.parse Numbers.
    const manifest = String.fromCharCode(...seven.slice(6243,6243+13409));
    const rows = [...manifest.matchAll(/"arguments"\s*:\s*\[([\d,\s]+)\]/g)]
        .map(m => m[1].split(",").map(BigInt));
    need(rows.length === 43 && rows.every(r => r.length === 4), "initial vectors");
    const h = 1n<<63n, mask = (h<<1n)-1n, values = [0n,1n,2n,h-1n,h,h+1n,mask-1n,mask];
    for (const x of values) for (const g of values)
        for (const b of values) for (const c of values) rows.push([x,g,b,c]);
    const distinct = new Set(rows.map(args => args.join(","))).size;
    need(rows.length === 4139 && distinct === 4128, "corpus");
    // Template semantics. Register decoding and archive provenance belong to check.py.
    const u = v => BigInt.asUintN(64,v);
    const s = v => BigInt.asIntN(64,v);
    const win = (rcx,rdx,r8,r9) => u(u(u(s(rcx)*s(rdx))+r8)-r9);
    const arm = (x0,x1,x2,x3) => u(u(x0*x1+x2)-x3);
    const jni = (env,cls,x2,x3,x4,x5) => arm(x2,x3,x4,x5);
    let comparisons = 0;
    for (const [x,g,b,c] of rows) {
        const want = (x*g+b-c)&mask;
        for (const actual of [win(x,g,b,c),jni(null,null,x,g,b,c),arm(x,g,b,c),arm(x,g,b,c)]) {
            need(actual === want, "template arithmetic");
            ++comparisons;
        }
    }
    return {rows:rows.length,distinct,comparisons,rejected,execution:false};
}

if (require.main === module) {
    const fs = require("node:fs"), path = require("node:path"), crypto = require("node:crypto");
    const inputs = [
        ["six-qual/weighted-seven.zip","5cae8a11b3008d9e49522c40b817616fe76ae94f1233dac6d426e3de2c504939"],
        ["wsp-mobile-kit/hia-wsp.aar","a877995f9eee44c678a42a8d05174634b98b97fdc25764a6d95c595d4289df33"],
        ["wsp-mobile-kit/HIAWSP.xcframework.zip","4522fdbceae5f52b0bc616d267a560b5a0316a111389889b2b0b4c80f34ac46e"]
    ].map(([name,pin]) => {
        const data = fs.readFileSync(path.join(__dirname,"../hia_context_evidence",name));
        if (crypto.createHash("sha256").update(data).digest("hex") !== pin) throw Error(name);
        return new Uint8Array(data);
    });
    console.log(JSON.stringify(probe(...inputs)));
}
