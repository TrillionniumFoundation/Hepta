from pathlib import Path
import csv,collections,hashlib,json,statistics,sys
p=Path(sys.argv[1]);plan=json.loads((p/'PLAN.json').read_bytes());files=sorted(p.glob('macro-*.csv'))
rows=[r for f in files for r in csv.DictReader(f.open())];assert len(files)==3 and len(rows)==6*21*4
groups=collections.defaultdict(dict)
for r in rows:groups[int(r['group'])].setdefault((int(r['phase']),int(r['pair'])),{})[int(r['arm'])]=r
labels=['stack','register','native_budget','greedy'];out=[]
for g,groupsrows in groups.items():
 expected=plan['actual_calibration_groups'][g];pairs=list(groupsrows.values());assert len(pairs)==21
 for q in pairs:
  assert set(q)==set(range(4)) and len({r['checksum'] for r in q.values()})==1 and len({r['invocations'] for r in q.values()})==1
  for i,label in enumerate(labels):assert int(q[i]['mask'])==expected['arms'][label]['mask']
 out.append({'group':g,'masks':{label:expected['arms'][label]['mask'] for label in labels},'actual_median_total_ns':{label:statistics.median(int(v[i]['total_cpu_ns']) for v in pairs) for i,label in enumerate(labels)},'actual_median_compile_ns':{label:statistics.median(int(v[i]['compile_cpu_ns']) for v in pairs) for i,label in enumerate(labels)},'actual_pair_native_speedups':{label:statistics.median(int(v[i]['total_cpu_ns'])/int(v[2]['total_cpu_ns']) for v in pairs) for i,label in enumerate(labels)},'actual_native_compile_budget_exceed_count':sum(int(v[2]['compile_cpu_ns'])>int(v[2]['budget_ns']) for v in pairs),'actual_compile_budget_ns':int(pairs[0][2]['budget_ns']),'calibration_quantized_all_register_feasible':expected['arms']['register']['calibration_budget_feasible_exact_quantized']})
result={'schema':'hepta.audit.native-macro-compile-portfolio-heldout.v1','actual_macro_groups':len(out),'actual_paired_macro_workflows':sum(len(x) for x in groups.values()),'actual_macro_workflows':len(rows),'actual_target_invocations':sum(int(r['invocations']) for r in rows),'actual_native_compile_queries':sum(int(r['native_compile_queries']) for r in rows),'actual_group_results':out,'actual_median_group_native_speedup_vs_stack':statistics.median(x['actual_pair_native_speedups']['stack'] for x in out),'actual_median_group_native_speedup_vs_register':statistics.median(x['actual_pair_native_speedups']['register'] for x in out),'actual_median_group_native_speedup_vs_greedy':statistics.median(x['actual_pair_native_speedups']['greedy'] for x in out),'actual_macro_budget_exceeds':sum(x['actual_native_compile_budget_exceed_count'] for x in out),'raw_macro_csv_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},'scope':'independent actual macro process-CPU workflow compile each exact graph with selected native planner and invoke already-linked exact matched generated functions on new 64-input sets. No claim hard time cap, universal NDU, or deployment.'}
(p/'HELDOUT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True))
