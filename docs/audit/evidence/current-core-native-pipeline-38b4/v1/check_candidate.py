import ast,difflib,hashlib,json,pathlib
base=pathlib.Path(__file__).resolve().parent
v=json.loads((base/"CANDIDATE_INPUTS.json").read_bytes())
diff=[];code=[]
for path,new in v["files"].items():
 old=v["originals"].get(path,"")
 chunk="".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile="a/"+path,tofile="b/"+path))
 diff.append(chunk)
 if not path.endswith(".hepta"):code.append(chunk)
 if path.endswith(".py"):ast.parse(new)
 raw=new.encode();row=next(x for x in v["pins"] if x["path"]==path)
 assert len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"] and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["git_blob"]
old=ast.parse(v["originals"]["tools/hia_selfhost_contract.py"])
new=ast.parse(v["files"]["tools/hia_selfhost_contract.py"])
pick=lambda t:next(n for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="SOURCE_FILES" for x in n.targets))
a,b=pick(old),pick(new)
added=tuple(sorted(set(v["files"])-set(v["originals"])))
assert isinstance(a.value,ast.Tuple) and isinstance(b.value,ast.Tuple)
assert tuple(ast.literal_eval(n) for n in b.value.elts[:len(added)])==added
assert [ast.dump(n,include_attributes=False) for n in b.value.elts[len(added):]]==[ast.dump(n,include_attributes=False) for n in a.value.elts]
b.value=a.value
assert ast.dump(old,include_attributes=False)==ast.dump(new,include_attributes=False)
assert v["files"]["MANIFEST.in"]==v["originals"]["MANIFEST.in"]+"".join("include "+p+"\n" for p in added)
(base/"SOURCE.diff").write_text("".join(diff))
(base/"SOURCE_CODE.diff").write_text("".join(code))
r={"status":"SOURCE_DATA_STATIC_PASS","base_commit":v["base_commit"],"base_tree":v["base_tree"],"changed_paths":list(v["originals"]),"new_paths":list(added),"native_execution":False,"current_cold_or_installed_qualification":False,"all_old_contract_AST_except_SOURCE_FILES_retained":True,"both_original_registration_lists_exactly_preserved":True,"source_pins":v["pins"]}
(base/"STATIC.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
print(json.dumps({"paths":len(v["files"]),"new":len(added),"diff_bytes":len("".join(diff).encode()),"code_diff_bytes":len("".join(code).encode()),"status":r["status"]}))
