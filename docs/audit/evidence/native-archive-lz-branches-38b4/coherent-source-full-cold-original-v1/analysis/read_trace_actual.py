import collections,json,pathlib,re
P=pathlib.Path("/workspace/scratch/38b49c2e4241/native-continuation-001/fullcold-original-001/analysis/full-cold.exec.trace")
rows={};counts=collections.Counter();signals=[]
for no,line in enumerate(P.open(),1):
 m=re.match(r"^(\d+)\s+(execveat|execve)\(",line)
 if m:
  pid=int(m[1]);a=re.search(r'\["([^"]*)"',line);role=a[1] if a else "unparsed";r=rows.setdefault(pid,{"pid":pid,"execs":[]});r["execs"].append({"line":no,"role":role,"raw":line.strip()});counts[m[2]]+=1
 e=re.match(r"^(\d+)\s+\+\+\+ (exited with (\d+)|killed by ([A-Z0-9]+))",line)
 if e:rows.setdefault(int(e[1]),{"pid":int(e[1]),"execs":[]})["termination"]={"line":no,"exit_code":int(e[3]) if e[3] else None,"signal":e[4]}
 s=re.match(r"^(\d+)\s+--- SIGCHLD .*si_pid=(\d+),.*si_status=([^,}]+).*si_utime=(\d+).*si_stime=(\d+)",line)
 if s:
  parent,child=int(s[1]),int(s[2]);rec={"parent":parent,"child":child,"line":no,"status":s[3].strip(),"utime_ticks":int(s[4]),"stime_ticks":int(s[5])};signals.append(rec);rows.setdefault(child,{"pid":child,"execs":[]}).setdefault("sigchld",[]).append(rec)
roles={}
for pid,r in rows.items():
 role=r["execs"][-1]["role"] if r["execs"] else "<unobserved exec>";v=roles.setdefault(role,{"pids":0,"exec_calls":0,"terminal":0,"exit_statuses":collections.Counter(),"signals":collections.Counter(),"sigchld_records":0,"reported_utime_ticks":0,"reported_stime_ticks":0});v["pids"]+=1;v["exec_calls"]+=len(r["execs"])
 if "termination" in r:
  v["terminal"]+=1;t=r["termination"];v["exit_statuses"][str(t["exit_code"])]+=1;v["signals"][str(t["signal"])]+=1
 for s in r.get("sigchld",[]):v["sigchld_records"]+=1;v["reported_utime_ticks"]+=s["utime_ticks"];v["reported_stime_ticks"]+=s["stime_ticks"]
children=collections.defaultdict(list)
for s in signals:children[s["parent"]].append(s)
masters=[]
for r in rows.values():
 if r["execs"] and r["execs"][-1]["role"]=="hia-cold-master":
  ch=children[r["pid"]];r["direct_observed_child_count"]=len(ch);r["direct_child_roles"]=dict(collections.Counter(rows[s["child"]]["execs"][-1]["role"] if rows[s["child"]]["execs"] else "<unobserved exec>" for s in ch));masters.append(r)
out={"exec_syscalls":dict(counts),"roles":roles,"unique_pid_rows":len(rows),"sigchld_records":len(signals),"master_processes":masters,"no_syscall_duration_or_timestamp_in_trace":True,"fork_syscall_not_observed":True,"warning":"SIGCHLD CPU fields preserved raw; nested totals are not asserted exclusive or wall times."}
(P.parent/"EXEC_DECOMPOSITION.json").write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");(P.parent/"PID_ROWS.json").write_text(json.dumps(rows,sort_keys=True)+"\n")
print(json.dumps({"roles":roles,"pids":len(rows),"signals":len(signals),"masters":[{"pid":r["pid"],"parent":r.get("sigchld",[{}])[-1].get("parent"),"utime_ticks":r.get("sigchld",[{}])[-1].get("utime_ticks"),"stime_ticks":r.get("sigchld",[{}])[-1].get("stime_ticks"),"children":r["direct_observed_child_count"],"child_roles":r["direct_child_roles"]} for r in masters]},indent=2))
