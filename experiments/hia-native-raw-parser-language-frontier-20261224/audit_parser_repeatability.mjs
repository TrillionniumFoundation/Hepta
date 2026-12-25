import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {dirname,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

function auditParser(bench, logs) {
 const ok=(x,m)=>{if(!x)throw Error(m)};
 const med=x=>{const a=[...x].sort((a,b)=>a-b),n=a.length;return n%2?a[(n-1)/2]:(a[n/2-1]+a[n/2])/2};
 const geom=x=>Math.exp(x.reduce((s,v)=>s+Math.log(v),0)/x.length);
 const near=(a,b)=>Math.abs(a-b)<=1e-12*Math.max(1,Math.abs(a),Math.abs(b));
 const per=(a)=>a.length===1?[a]:a.flatMap((x,i)=>per(a.filter((_,j)=>i!==j)).map(y=>[x,...y]));
 const score=(r)=>r>1?"win":r<1?"loss":"tie";
 const rows=[];let total=0,samples=0,ratioCount=0;
 ok(logs.length===16,"log roster");
 const seen=new Set();
 for(const log of logs) {
  const {group,workload,split,run}=log;
  const key=[group,workload,split,run].join("/");
  ok(!seen.has(key),"duplicate campaign");seen.add(key);
  ok(["baselines","layout"].includes(group)&&["diamond","loop"].includes(workload)&&["calibration","heldout"].includes(split)&&[1,2].includes(run),"unknown campaign");
  const b=bench[group][workload][split][run];
  const layout=group==="layout",arms=layout?[0,1,2,3]:[0,1,2],candidate=layout?1:0,refs=arms.filter(x=>x!==candidate),n=layout?24:12,repeat=layout?1:2;
  const parsed=log.raw.trim().split(/\r?\n/).map(t=>t.split(/\s+/).map(Number));
  ok(parsed.length===n*arms.length,"row count "+key);
  ok(parsed.every(r=>r.length===5&&r.every(Number.isSafeInteger)&&r[2]>0&&r[3]>0),"invalid number "+key);
  ok(JSON.stringify(parsed)===JSON.stringify(b.raw_rows),"raw/summary mismatch "+key);
  const perms=new Map(),perArm=Object.fromEntries(arms.map(a=>[a,[]])),ratios=Object.fromEntries(refs.map(a=>[a,[]]));
  let jointWins=0,jointLosses=0,mixed=0;
  const cpp=layout?2:1,rust=layout?3:2;
  for(let i=0;i<n;i++){
    const rr=parsed.slice(i*arms.length,(i+1)*arms.length);
    ok(rr.every(r=>r[0]===i),"round "+key);
    const order=rr.map(r=>r[1]);ok(new Set(order).size===arms.length&&order.every(a=>arms.includes(a)),"arm order "+key);
    const o=order.join(",");perms.set(o,(perms.get(o)||0)+1);
    ok(new Set(rr.map(r=>r[3])).size===1&&new Set(rr.map(r=>r[4])).size===1,"byte/checksum identity "+key);
    for(const r of rr)perArm[r[1]].push(r[2]/r[3]);
    const by=Object.fromEntries(rr.map(r=>[r[1],r[2]]));
    for(const r of refs){ratios[r].push(by[r]/by[candidate]);ratioCount++}
    if(by[cpp]>by[candidate]&&by[rust]>by[candidate])jointWins++;
    else if(by[cpp]<by[candidate]&&by[rust]<by[candidate])jointLosses++;
    else mixed++;
  }
  ok(perms.size===per(arms).length&&per(arms).every(a=>perms.get(a.join(","))===repeat),"unbalanced campaign "+key);
  ok(arms.every(a=>near(med(perArm[a]),b.median_cpu_ns_per_byte[a])),"median per byte "+key);
  const count=parsed.reduce((s,r)=>s+r[3],0);
  ok(count===b.actual_timed_byte_calls,"call count "+key);
  const comparisons={};
  for(const a of refs){
    const v=ratios[a],q=b.comparisons[a],m=med(v);
    ok(v.length===q.paired_ratios.length&&v.every((x,i)=>near(x,q.paired_ratios[i])),"reported ratio "+key);
    ok(near(m,q[layout?"ratio_other_over_fast":"ratio_reference_over_hia"]),"reported median "+key);
    const wins=v.filter(x=>x>1).length,losses=v.filter(x=>x<1).length;
    ok(wins===q[layout?"fast_wins":"hia_wins"]&&losses===q[layout?"fast_losses":"hia_losses"],"reported wins/losses "+key);
    const name=layout?({0:"prior",2:"cpp",3:"rust"})[a]:({1:"cpp",2:"rust"})[a];
    comparisons[name]={median:m,wins,losses,ties:v.length-wins-losses,geometric_mean_ratios:geom(v)};
  }
  rows.push({group,workload,split,run,source_log_blob:log.blob,rounds:n,raw_rows:parsed.length,original_byte_calls:count,comparisons,simultaneous_against_cpp_and_rust:{wins:jointWins,losses:jointLosses,mixed_or_tied:mixed}});
  total+=count;samples+=parsed.length;
 }
 const summary={};
 for(const group of ["baselines","layout"]){
  const x=rows.filter(y=>y.group===group);
  const metrics=Object.keys(x[0].comparisons);
  const z={campaign_count:x.length,timed_byte_calls:x.reduce((s,y)=>s+y.original_byte_calls,0),original_rows:x.reduce((s,y)=>s+y.raw_rows,0),comparisons:{},simultaneous_rounds:{wins:0,losses:0,mixed_or_tied:0}};
  for(const m of metrics){
    const v=x.map(y=>y.comparisons[m].median);
    const splitSummary={};
    for(const split of ["calibration","heldout"]){
       const ys=x.filter(y=>y.split===split);const vv=ys.map(y=>y.comparisons[m].median);
       splitSummary[split]={winning_campaigns:vv.filter(r=>r>1).length,losing_campaigns:vv.filter(r=>r<1).length,geom_campaign_medians:geom(vv)};
    }
    z.comparisons[m]={winning_campaigns:v.filter(r=>r>1).length,losing_campaigns:v.filter(r=>r<1).length,geom_campaign_medians:geom(v),round_wins:x.reduce((s,y)=>s+y.comparisons[m].wins,0),round_losses:x.reduce((s,y)=>s+y.comparisons[m].losses,0),by_split:splitSummary};
  }
  for(const y of x)for(const k of Object.keys(z.simultaneous_rounds))z.simultaneous_rounds[k]+=y.simultaneous_against_cpp_and_rust[k];
  z.simultaneous_winning_campaigns=x.filter(y=>y.comparisons.cpp.median>1&&y.comparisons.rust.median>1).length;
  z.simultaneous_losing_campaigns=x.filter(y=>y.comparisons.cpp.median<1&&y.comparisons.rust.median<1).length;
  summary[group]=z;
 }
 return {source_commit:"2d54df019b453015e5fc5f20a87fea4bb3aa42a1",source_pr:1979,scope:"Existing numeric data readback and descriptive stability only; no native execution, new timings, code generation, production, or universal performance claim.",ratios_direction:"other arm CPU time / HIA candidate CPU time; >1 favors candidate",campaigns:16,original_timed_byte_calls:total,original_timing_rows:samples,paired_ratios_recomputed:ratioCount,summary,rows};
}
const PINS = {
  "bench": {
    "baselines": "be9bb2239e5c096969d0332576c0eb51e9e3360f",
    "layout": "cff484e3d7ac8b2cc7ba192ee6c11a7f8ab0278b"
  },
  "logs": [
    {
      "group": "baselines",
      "workload": "diamond",
      "split": "calibration",
      "run": 1,
      "path": "baselines/diamond/calibration-bench1.log",
      "blob": "0f7b601c5940d340c3d8388c3b2b05aa9cec7cf7"
    },
    {
      "group": "baselines",
      "workload": "diamond",
      "split": "calibration",
      "run": 2,
      "path": "baselines/diamond/calibration-bench2.log",
      "blob": "82edf1c7750258d54a1bafc74cf4878d8cf65da4"
    },
    {
      "group": "baselines",
      "workload": "diamond",
      "split": "heldout",
      "run": 1,
      "path": "baselines/diamond/heldout-bench1.log",
      "blob": "62be037434b3ccc9bbba769189757673f6f34eb9"
    },
    {
      "group": "baselines",
      "workload": "diamond",
      "split": "heldout",
      "run": 2,
      "path": "baselines/diamond/heldout-bench2.log",
      "blob": "dc0a948399948a395571b26dff28ffe11fb52290"
    },
    {
      "group": "baselines",
      "workload": "loop",
      "split": "calibration",
      "run": 1,
      "path": "baselines/loop/calibration-bench1.log",
      "blob": "97158f641ccbb029e26f081a23b78c434aa23648"
    },
    {
      "group": "baselines",
      "workload": "loop",
      "split": "calibration",
      "run": 2,
      "path": "baselines/loop/calibration-bench2.log",
      "blob": "5e5a8e5cfbfadaeceb64361a3d946016b9a781d9"
    },
    {
      "group": "baselines",
      "workload": "loop",
      "split": "heldout",
      "run": 1,
      "path": "baselines/loop/heldout-bench1.log",
      "blob": "ccf02886f8839cffe839fdaa4586966b3a36d354"
    },
    {
      "group": "baselines",
      "workload": "loop",
      "split": "heldout",
      "run": 2,
      "path": "baselines/loop/heldout-bench2.log",
      "blob": "ef4336f9bdbd150c801e54dbbc1420e212a8be54"
    },
    {
      "group": "layout",
      "workload": "diamond",
      "split": "calibration",
      "run": 1,
      "path": "layout/diamond/calibration-bench1.log",
      "blob": "16b81ef5a520cf87d69857467f589176dba8abdf"
    },
    {
      "group": "layout",
      "workload": "diamond",
      "split": "calibration",
      "run": 2,
      "path": "layout/diamond/calibration-bench2.log",
      "blob": "4f66baf75c87f990e48415067e808cf1c9ae6b3e"
    },
    {
      "group": "layout",
      "workload": "diamond",
      "split": "heldout",
      "run": 1,
      "path": "layout/diamond/heldout-bench1.log",
      "blob": "eb7242a2a569a2ea7262f9f7d2cbd3216f40f3bb"
    },
    {
      "group": "layout",
      "workload": "diamond",
      "split": "heldout",
      "run": 2,
      "path": "layout/diamond/heldout-bench2.log",
      "blob": "14353d0147e1ad82e2e7471e60e136127c39fa18"
    },
    {
      "group": "layout",
      "workload": "loop",
      "split": "calibration",
      "run": 1,
      "path": "layout/loop/calibration-bench1.log",
      "blob": "ca4360ca523ac198c13992bcc2dd139e3b0a008b"
    },
    {
      "group": "layout",
      "workload": "loop",
      "split": "calibration",
      "run": 2,
      "path": "layout/loop/calibration-bench2.log",
      "blob": "0d6872178bed59e766a5f5d5a734bb23356af5bc"
    },
    {
      "group": "layout",
      "workload": "loop",
      "split": "heldout",
      "run": 1,
      "path": "layout/loop/heldout-bench1.log",
      "blob": "80eac42c0c08d001bf57cbb53b1319a5fbfe7e54"
    },
    {
      "group": "layout",
      "workload": "loop",
      "split": "heldout",
      "run": 2,
      "path": "layout/loop/heldout-bench2.log",
      "blob": "c97ef32a24825f30fedbc1db447a067f5faadff4"
    }
  ]
};
function readPinned(root,path,expected){
 const data=readFileSync(resolve(root,path));
 const actual=createHash('sha1').update(`blob ${data.length}\0`).update(data).digest('hex');
 if(actual!==expected)throw Error('git blob mismatch: '+path);
 return data.toString('utf8');
}
const root=process.argv[2] || dirname(fileURLToPath(import.meta.url));
const bench=Object.fromEntries(Object.entries(PINS.bench).map(([group,blob])=>[group,JSON.parse(readPinned(root,group+'/BENCH.json',blob))]));
const logs=PINS.logs.map(x=>({...x,raw:readPinned(root,x.path,x.blob)}));
console.log(JSON.stringify(auditParser(bench,logs),null,2));
