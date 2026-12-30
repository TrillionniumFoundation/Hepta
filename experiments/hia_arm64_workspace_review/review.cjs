// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Pure ES2020. Receipts enter as strings. No file access or process invocation.
"use strict";

const workspaceReview = (() => {
  const revision = "dce6ad09d80f1770a1151fac375a0557c23afaac";
  // Key, path relative to experiments, Git blob ID, historical SHA-256 if published.
  const files = [
    ["entry_calls","hia_arm64_entry_calls/results.json","55d7dd65729746d9a6887a98160be69140a2eb52","b7652d7dbb928812e95246e2250aa0f18f1ab1c924a2a6f9016a6a5978e6ee46"],
    ["entry_batch","hia_arm64_entry_batch/results.json","1e797448df7834aa62f776486e878a62c3a231a4","fb72a67e7954ca2857e2b8b480b412ddf62b4c8b6b6a08d50d54a3284ddd8e5b"],
    ["link_calls","hia_arm64_link_calls/results.json","6493499b29ad88d86cb58642a58c795cf6d97a18","a3e48d7711456ef2633bb733ea3ad0b9da54181cf70c4a3331d09c035a2e79be"],
    ["machine_calls","hia_arm64_machine_calls/results.json","add656d397a1920795f4124e77c9d687a5558ad5","1f46c0285daeebaa07bb0222b3e2d0ce764006698eb92c7049ba69ad71cc07f8"],
    ["language_calls","hia_arm64_language_calls/results.json","d83a6b87db7533cd5f147c70019e74b70f5aa30a","a8f833625eb1f671fb660bc602a9d3cfeca82dcb920725adf690194cec0d48d7"],
    ["regex_calls","hia_arm64_regex_calls/results.json","dd9120a42fa85f997d93450e5fb42af6a78827ad","6ec86f7d2a23a627f8fda2b8913fdc4a702b7a7a19ed58d3860c849c8043feb6"],
    ["regex_controller","hia_arm64_regex_controller/results.json","2609ccbbe4ec41b2f05d8ae0671c30716f24fad9","2dbd840acfe1f64d854a712251637ccadc6ea6d60a87f35a5e1dff70a0c1a113"],
    ["coff_calls","hia_arm64_coff_calls/results.json","b1969b76f2833d14bea5435c02143e92090880bc","2119be2f5a739fcd9516722a24983ba91152e1918ea1c90ef84f29e58db890b8"],
    ["elf_calls","hia_arm64_elf_calls/results.json","77b9ea82959f4ca917904a0fb60fbbbd10cca856","87db7c3f54c18c11a981bfeb73787335def675fdd696568a5bc31ee6e0f5b995"],
    ["composite_calls","hia_arm64_composite_calls/results.json","c94369bfd8e4904811241e858015b4844a8c951b","55e4be9b5590f0bb3dc339b32eacd787451f4a22eb97291d30dd05ee0e09ee3f"],
    ["workspace_calls","hia_arm64_workspace_calls/results.json","50f436ab2b60d57c91e4fb56c0bf1251a0e68bae","c0f8fd7acf10317624c46acdf1c274382c5d05e3791bd977b4e494264d713098"],
    ["hepta","hia_arm64_runtime_targets/hepta.jsonl","95139b0755a89709b4822a44c05f56d6018a0f3c","e002d4b9803731a735f962b4e4e77e247708eddf9c9c24bb056de64c0319c85e"],
    ["runtime","hia_arm64_runtime_targets/runtime.jsonl","203692950f90f2afe6a1aa118e03450ed45cc4dc","9f6032ea5a4a2f01d22feaae050e218c36cb0d1418fcf1add5b9e622300daa1a"],
    ["binding","hia_arm64_entry_binding/results.json","078d14f37b693fb1b79ac551291b76ff8f02b6bf",null],
    ["observed","hia_scaled_entries/observed.jsonl","573e43c05635d1083fb49e46a1a4fa22cb2d7c69","9b1f0195372bb1c33fc13cd4446e14864d1fd290560c0356d38058588c25f434"],
    ["packer","hia_scaled_entries/workspace.json","b648f8b926a410f0df47a421260e1c536d73a0e1","8d9c47232a2a20f5c884ec07d234c4a030d49b748314e751aa7bd2d36e54ae2a"],
  ].map(row => Object.freeze(row));
  Object.freeze(files);
  const M = 1048576, BASE = 3000000, WIDE = 336*M;
  const targets = ["aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13","arm64-apple-ios16.0","aarch64-pc-windows-msvc"];
  const assembler = "a0de27a420b22129e82b3173cb26b638accceccff41e05e11518bb82563cb67e";
  const SHA = /^[0-9a-f]{64}$/;
  function need(test, code) {
    if (!test) throw new Error(code);
  }
  function hash(value) {
    return typeof value === "string" && SHA.test(value);
  }
  function nat(value) {
    return Number.isSafeInteger(value) && value >= 0;
  }
  function sum(rows, get) {
    return rows.reduce((n,x) => {
      const v = get(x);
      need(nat(v) && nat(n+v), "unsafe-sum");
      return n+v;
    },0);
  }
  function same(a,b) {
    if (a === b) return true;
    if (!a || !b || typeof a !== "object" || typeof b !== "object" ||
        Array.isArray(a) !== Array.isArray(b)) return false;
    const names = Object.keys(a);
    return names.length === Object.keys(b).length &&
      names.every(k => Object.prototype.hasOwnProperty.call(b,k) && same(a[k],b[k]));
  }
  function decode(sources) {
    const result = {};
    for (const [name,path] of files) {
      const raw = sources[path];
      need(typeof raw === "string" && raw.endsWith("\n"), "input-file");
      result[name] = path.endsWith(".jsonl")
        ? raw.slice(0,-1).split("\n").map(line => JSON.parse(line)) : JSON.parse(raw);
    }
    return result;
  }

  // Compact digests from the first two batches describe tests. Relate their
  // path keys to the target tables before counting Linux object identities.
  const stages = [
    ["entry_calls",null,85,[]],
    ["entry_batch",null,286,[]],
    ["link_calls","h",26,["h207","h210","h213","h265","h451","h496","h499"]],
    ["machine_calls","h",25,[]],
    ["language_calls","r",25,[]],
    ["regex_calls","r",6,[]],
    ["regex_controller","r",6,["r492","r494","r495","r497","r500"]],
    ["coff_calls","h",3,["h201"]],
    ["elf_calls","h",7,["h196","h197","h198","h201"]],
    ["composite_calls","h",10,[]],
    ["workspace_calls","h",13,["h201","h299","h542","h546","h547","h564"]]
  ];

  function index(snapshot) {
    const tables = new Map(), names = new Set(), binding = {};
    for (const [key,tag,n] of [["hepta","h",570],["runtime","r",796]]) {
      const rows = snapshot[key], census = snapshot.binding[key];
      let cursor = 0;
      for (let i=0; i<n; ++i) {
        if (tag === "r" && (i === 237 || i === 241)) continue;
        const item = rows[cursor++];
        need(item && typeof item.path === "string" && item.path.endsWith(".hepta")
          && !names.has(tag+item.path) && hash(item.source) && item.objects.length === 5
          && item.objects.every(hash) && item.sizes.length === 5
          && item.sizes.every(x => nat(x) && x > 0), "target-row");
        tables.set(tag+i,item);
        names.add(tag+item.path);
      }
      const groups = census.groups;
      const eligible = groups.direct+(groups.owned || 0);
      need(cursor === rows.length && census.checked === cursor &&
           census.eligible === eligible && sum(Object.values(groups),x => x) === cursor &&
           rows.filter(x => x.exports.length).length === groups.public &&
           sum(rows,x => x.exports.length) === census.existing_exports, "binding-totals");
      binding[tag] = {indexed:cursor,eligible};
    }
    const byID = new Map(), objects = new Set(), history = [];
    for (const [name,tag,count,overlap] of stages) {
      const doc = snapshot[name];
      const records = tag ? doc.records : doc.digests;
      need(Object.keys(records).length === count, "stage-count");
      if (tag) need(same(doc.targets,targets) && doc.assembler === assembler, "target-order");
      const repeat = [], before = objects.size;
      for (const [k,entry] of Object.entries(records)) {
        const id = tag ? tag+k : k;
        const item = tables.get(id);
        need(item && !item.exports.length, "indexed-private");
        if (!tag) need(hash(entry), "compact-digest");
        else if (name === "language_calls")
          need(entry.object === item.objects[0] && hash(entry.digest), "language-link");
        else need(entry.source === item.source && entry.path === item.path &&
                  same(entry.objects,item.objects), "five-target-link");
        if (byID.has(id)) repeat.push(id);
        else byID.set(id,{id,path:item.path,source:item.source,linux:item.objects[0],stages:[]});
        byID.get(id).stages.push(name);
        objects.add(item.objects[0]);
      }
      need(same(repeat.sort(),overlap), "stage-reuse");
      const total = byID.size, unique = objects.size;
      if (doc.summary && doc.summary.combined_paths !== undefined)
        need(total === doc.summary.combined_paths && unique === doc.summary.combined_objects,"cumulative");
      history.push({stage:name,rows:count,repeated:repeat,added:count-repeat.length,
                    new_linux:unique-before,paths:total,linux:unique});
    }
    const paths = Array.from(byID.values()).sort((a,b) => a.id[0] === b.id[0]
      ? Number(a.id.slice(1))-Number(b.id.slice(1)) : (a.id[0] < b.id[0] ? -1 : 1));
    for (const tag of ["h","r"]) {
      const rows = paths.filter(row => row.id[0] === tag);
      Object.assign(binding[tag],{paths:rows.length,linux:new Set(rows.map(row => row.linux)).size,
                                  remaining:binding[tag].eligible-rows.length});
    }
    const totalRows = sum(history,r => r.rows);
    const coverage = {rows:totalRows,repeat_rows:totalRows-paths.length,paths:paths.length,
      linux:objects.size,shared_linux:binding.h.linux+binding.r.linux-objects.size,
      eligible:binding.h.eligible+binding.r.eligible,remaining:binding.h.remaining+binding.r.remaining,
      hepta:binding.h,runtime:binding.r};
    return {history,coverage,paths};
  }

  function packet(row,wide) {
    need(hash(row.bound) && hash(row.linked) && hash(row.core) &&
         nat(row.stack) && row.stack > 0 && row.stack <= 8*M, "caller");
    if (wide) need(row.packet === WIDE && hash(row.wide), "wide-packet");
    else need(row.packet === undefined && row.wide === undefined,"small-packet");
  }

  function measure(log,id,x,out,work,wide,denied,limit) {
    const bytes = x.size === undefined ? x.bytes : x.size;
    need(hash(x.request) && hash(x.response) && x.request !== x.response,"frame-digests");
    need(nat(x.input_bytes) && bytes === 96+x.input_bytes+out+work &&
         bytes < (wide ? WIDE : 32*M), "frame-size");
    need(nat(x.status) && x.status > 0 && x.status <= 0xffffffff &&
         (denied ? x.status > out : x.status <= out), "status-range");
    need(x.vm_limit === limit && nat(x.vm_steps) && x.vm_steps > 0 && x.vm_steps <= limit &&
         (limit === BASE || x.vm_steps > BASE), "vm-limit");
    log.push({id,case:x.test === undefined ? x.index : x.test,input:x.input_bytes,bytes,
              denied,status:x.status,steps:x.vm_steps,limit,wide});
  }

  function composite(snapshot) {
    const doc = snapshot.composite_calls;
    const ledger = new Map(snapshot.observed.map(row => [row.path,row]));
    const log = [], indices = new Set();
    let finalFacts;
    for (let n=230; n<=239; ++n) {
      const row = doc.records[n];
      need(row && row.runs.length, "composite-path");
      packet(row,true);
      const observed = ledger.get(row.path);
      need(observed && observed.source === row.source && observed.checks.length === row.runs.length,
           "composite-ledger");
      const out = n === 239 ? 64*M : 65536;
      const work = n === 239 ? 128*M : (n === 237 || n === 238 ? 80*M : 192*M);
      for (const [pos,x] of row.runs.entries()) {
        const old = observed.checks[pos], j = x.index;
        need(nat(j) && j < 188 && !indices.has(j), "composite-index");
        indices.add(j);
        const scan = n === 232 && (j === 14 || j === 18);
        const historyLimit = BASE+4096*Math.min(x.input_bytes,8192)+(scan ? 256*2*(8192+262144) : 0);
        need((x.input_bytes === 0) === (n === 231 || n === 238) && x.input_bytes <= (n === 237 ? 192*M : 128*M),
             "composite-state");
        measure(log,"h"+n,x,out,work,true,false,scan ? historyLimit : BASE);
        need(old.facts.index === j && old.case === String(j) && old.bytes === x.input_bytes &&
             same(old.capacity,[out,work]) && old.status === x.status && old.denied === false &&
             old.vm_steps === x.vm_steps && old.vm_budget === historyLimit, "composite-vm-history");
        if (j === 187) finalFacts = old.facts;
      }
    }
    need(indices.size === 188 && same(finalFacts,doc.result) && doc.result.canonical_size === 1312 &&
         doc.result.canonical === "cc5fbd9a04e09cfcce62685daa424520e6606d707ccd8c9d35e522e5dad14281",
         "composite-core");
    return log.sort((a,b) => a.case-b.case);
  }

  const extents = {
    201:[M,M],263:[4096,0],299:[256,4096],306:[64*M+4096,16*M+8192],
    308:[M,M],310:[88*M,16*M+8192],478:[2*M,M],542:[M,M],546:[M,M],
    547:[M,M],564:[M,M],565:[M,0],566:[M,2048]
  };
  const errors = new Map([
    ["263/invalid-tag",0xffffffff],["478/truncated",0xffffffff],
    ["565/unknown-part",0xffffffff],["566/unknown-part",0xffffffff],
    ["299/link-missing",0xfffffff9],["308/resolve-missing",0xfffffff9],
    ["310/materialize-missing",0xfffffff9]
  ]);

  function workspace(snapshot) {
    const doc = snapshot.workspace_calls, trace = snapshot.packer;
    const log = [], cases = new Map();
    for (const [i,[out,work]] of Object.entries(extents)) {
      const row = doc.records[i], wide = i === "306" || i === "310";
      need(row && row.runs.length, "workspace-path");
      packet(row,wide);
      for (const x of row.runs) {
        const key = i+"/"+x.test, denied = errors.has(key);
        need(!cases.has(key) && typeof x.test === "string" && hash(x.input) &&
             x.input_bytes > 0, "workspace-case");
        need(x.denied === denied && (denied ? x.status === errors.get(key) && x.returned === null
             : hash(x.returned)), "workspace-verdict");
        const pack = key === "478/four-historical-components";
        const limit = pack ? BASE+32*x.input_bytes : BASE;
        measure(log,"h"+i,x,out,work,wide,denied,limit);
        cases.set(key,x);
      }
    }
    const used = new Set();
    function run(id,label) {
      const key = id+"/"+label;
      need(cases.has(key),"required-case");
      used.add(key);
      return cases.get(key);
    }
    const variants = doc.translation.variants;
    need(same(variants.map(v => v.numeric),[37,73]), "literal-set");
    for (const v of variants) {
      const take = (n,label) => run(n,label+"-"+v.numeric);
      const p = take(565,"plan");
      for (const n of [542,546,547]) {
        const part = take(n,"partition");
        need(part.input === p.returned && part.input_bytes === p.status && part.returned === v.graph,
             "plan-handoff");
      }
      const reader = take(201,"functions"), batch = take(565,"source"), writer = take(564,"canonical");
      need(reader.input === v.source && reader.input_bytes === v.input_bytes &&
           batch.status === v.input_bytes+8 && p.input_bytes === v.input_bytes+1 &&
           reader.returned === writer.input && reader.status === writer.input_bytes,"reader-handoff");
      let joined = 0;
      for (let n=0; n<4; ++n) {
        const frame = take(565,"frame-"+n), part = take(566,"part-"+n);
        need(frame.status === part.input_bytes+16 && part.status > 1,"writer-cursor");
        joined += part.status-1;
      }
      const facts = take(306,"facts"), link = take(299,"link"),
            core = take(308,"resolve"), asm = take(310,"materialize"), read = take(201,"reread");
      need(joined === v.workspace_bytes && [facts,core,asm].every(x =>
           x.input === v.workspace && x.input_bytes === joined),"workspace-handoff");
      need(facts.returned === v.facts && link.input === v.facts && link.input_bytes === facts.status &&
           link.returned === v.graph_result && core.returned === v.resolved && hash(v.model) &&
           asm.returned === v.text && read.input === v.text && read.input_bytes === asm.status &&
           read.returned === v.roundtrip, "resolved-handoff");
      need(v.outputs.length === 5 && v.outputs.every((o,k) =>
           hash(o.sha256) && hash(o.text) && o.size === [696,712,568,568,600][k] &&
           o.start === [64,64,320,320,140][k] && o.public_f0 === [108,120,120,120,132][k]),
           "object-abi");
    }
    const [a,b] = variants;
    need(a.graph === b.graph && a.facts === b.facts && a.graph_result === b.graph_result &&
         a.source !== b.source && a.workspace !== b.workspace && a.model !== b.model &&
         a.outputs.every((o,i) => o.sha256 !== b.outputs[i].sha256 && o.text !== b.outputs[i].text),
         "literal-effect");
    for (const key of errors.keys()) run(...key.split("/"));
    const bad = run(306,"facts-missing"), unresolved = doc.translation.unresolved;
    need(bad.returned === unresolved.facts && bad.input !== a.workspace &&
         run(299,"link-missing").input === bad.returned && run(308,"resolve-missing").input === bad.input &&
         run(310,"materialize-missing").input === bad.input && unresolved.status === 0xfffffff9,
         "unresolved-handoff");
    const packed = run(478,"four-historical-components"), baseline = trace.baseline;
    need(baseline.error === "E_HIA_BUDGET_STEPS" && baseline.budget === BASE &&
         baseline.packet === packed.input && baseline.input_bytes === packed.input_bytes &&
         trace.scaled_budget === packed.vm_limit && trace.vm_steps === packed.vm_steps &&
         trace.status === packed.status && trace.producer.frame === packed.returned &&
         packed.status === packed.input_bytes+16 && run(478,"truncated").input_bytes === packed.input_bytes-1 &&
         doc.packages.encoded === packed.returned && doc.packages.packet === packed.input &&
         same(doc.packages.workspace,trace.producer.components) && trace.native_limits_changed === false,
         "historical-packer");
    need(same(["object","linker"].map(k => run(263,"core-loan-module-"+k).returned),
              doc.packages.manifests) && used.size === cases.size, "workspace-protocol");
    return log;
  }

  function metrics(rows) {
    const ids = new Set(rows.map(x => x.id)), raised = rows.filter(x => x.limit > BASE);
    const denied = rows.filter(x => x.denied).length;
    return {
      paths:ids.size,calls:rows.length,accepted:rows.length-denied,denied,
      accepted_nonempty:rows.filter(x => !x.denied && x.input > 0).length,
      state_only:rows.filter(x => !x.input).length,
      input_bytes:sum(rows,x => x.input),max_input:Math.max(...rows.map(x => x.input)),
      frame_bytes_per_direction:sum(rows,x => x.bytes),max_frame:Math.max(...rows.map(x => x.bytes)),
      caller_336MiB:rows.filter(x => x.wide).length,
      default_calls:rows.length-raised.length,extended_calls:raised.length,
      vm_steps:sum(rows,x => x.steps),default_steps:sum(rows.filter(x => x.limit === BASE),x => x.steps),
      extended_steps:sum(raised,x => x.steps)
    };
  }

  function summarize(doc,log,stage,compositeStage) {
    const m = metrics(log);
    const own = new Set(Object.values(doc.records).map(r => r.objects[0]));
    const computed = {
      bytes:m.frame_bytes_per_direction,calls:m.calls,combined_objects:stage.linux,
      combined_paths:stage.paths,extended:m.extended_calls,max_frame:m.max_frame,objects:own.size,
      paths:m.paths,steps:m.vm_steps,targets:sum(Object.values(doc.records),r => r.objects.length)
    };
    if (compositeStage) computed.empty = m.state_only;
    else Object.assign(computed,{new:stage.added,denials:m.denied});
    need(same(computed,doc.summary),"reported-summary");
    return Object.assign(m,{linux:own.size,targets:computed.targets});
  }

  function analyze(snapshot) {
    const {history,coverage,paths} = index(snapshot);
    const c = composite(snapshot), w = workspace(snapshot), all = c.concat(w);
    const active = history.slice(-2);
    const composite_calls = summarize(snapshot.composite_calls,c,active[0],true);
    const workspace_calls = summarize(snapshot.workspace_calls,w,active[1],false);
    const ids = new Set(all.map(x => x.id));
    const combined = metrics(all);
    combined.linux = new Set(paths.filter(p => ids.has(p.id)).map(p => p.linux)).size;
    combined.targets = composite_calls.targets+workspace_calls.targets;
    combined.new_paths = sum(active,x => x.added);
    combined.new_linux = sum(active,x => x.new_linux);
    const extended = all.filter(x => x.limit !== BASE).map(x =>
      ({id:x.id,case:x.case,input_bytes:x.input,steps:x.steps,limit:x.limit}));
    return {paths,summary:{revision,history,coverage,composite_calls,workspace_calls,combined,extended}};
  }

  // Mutate parsed copies after any file integrity checks. Demand the intended diagnostic.
  function controls(snapshot) {
    const tests = [
      ["fragment-index","indexed-private",s => {
        const d = s.entry_calls.digests, id = Object.keys(d).find(k => k[0] === "r");
        d.r237 = d[id]; delete d[id];
      }],
      ["shift-runtime","five-target-link",s => {
        const r = s.runtime;
        [r[489],r[490]] = [r[490],r[489]];
      }],
      ["lost-first-h201","stage-reuse",s => {
        const d = s.entry_calls.digests;
        d.h230 = d.h201; delete d.h201;
      }],
      ["changed-h201","five-target-link",s => {s.workspace_calls.records[201].objects[0] = "0".repeat(64);}],
      ["reuse-as-new","reported-summary",s => {++s.workspace_calls.summary.new;}],
      ["paths-as-objects","cumulative",s => {
        s.workspace_calls.summary.combined_objects = s.workspace_calls.summary.combined_paths;
      }],
      ["repeat-index","composite-index",s => {s.composite_calls.records[230].runs[1].index = 0;}],
      ["state-as-payload","composite-state",s => {s.composite_calls.records[231].runs[0].input_bytes = 1;}],
      ["frame-byte","frame-size",s => {--s.workspace_calls.records[306].runs[0].bytes;}],
      ["raised-limit","vm-limit",s => {++s.composite_calls.records[232].runs[0].vm_limit;}],
      ["over-budget","vm-limit",s => {s.workspace_calls.records[478].runs[0].vm_steps = 58312065;}],
      ["changed-steps","composite-vm-history",s => {++s.composite_calls.records[230].runs[0].vm_steps;}],
      ["lost-denial","workspace-verdict",s => {s.workspace_calls.records[308].runs[1].denied = false;}],
      ["broken-join","resolved-handoff",s => {s.workspace_calls.records[201].runs[1].input = "0".repeat(64);}],
      ["object-offset","object-abi",s => {s.workspace_calls.translation.variants[0].outputs[0].public_f0 = 0;}],
      ["copied-variant","literal-effect",s => {
        const v = s.workspace_calls.translation.variants;
        v[1].outputs = v[0].outputs;
      }],
      ["wrong-summary","reported-summary",s => {++s.composite_calls.summary.steps;}]
    ];
    const result = {};
    for (const [name,code,change] of tests) {
      const fixture = JSON.parse(JSON.stringify(snapshot));
      change(fixture);
      let actual = "accepted";
      try { analyze(fixture); } catch (e) { actual = e.message; }
      need(actual === code,"control "+name+" returned "+actual+" expected "+code);
      result[name] = actual;
    }
    return result;
  }

  function review(sources) {
    const snapshot = decode(sources);
    const result = analyze(snapshot);
    result.summary.negative_controls = controls(snapshot);
    return result;
  }
  return Object.freeze({files,revision,decode,analyze,controls,review});
})();

if (typeof module !== "undefined" && module.exports) module.exports = workspaceReview;
