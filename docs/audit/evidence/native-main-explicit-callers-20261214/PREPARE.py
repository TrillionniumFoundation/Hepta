import ast,difflib,hashlib,json,pathlib,sys,time
spec=json.load(sys.stdin)
root=pathlib.Path(spec["root"]); root.mkdir(mode=0o700)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def methods(raw):
    tree=ast.parse(raw)
    return {cls.name+"."+node.name:ast.dump(node,include_attributes=False)
            for cls in tree.body if isinstance(cls,ast.ClassDef)
            for node in cls.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))}
rows=[]; diffs=[]
for path,value in spec["files"].items():
    before=value["before"].encode(); after=value["content"].encode()
    assert sha(before)==value["before_sha256"] and blob(before)==value["before_git_blob"]
    assert sha(after)==value["sha256"] and len(after)==value["bytes"]
    ast.parse(before,filename=path);ast.parse(after,filename=path)
    prior=root/"retained"/path;current=root/"source"/path
    prior.parent.mkdir(parents=True,exist_ok=True);current.parent.mkdir(parents=True,exist_ok=True)
    prior.write_bytes(before);current.write_bytes(after)
    old_methods,new_methods=methods(before),methods(after)
    assert old_methods.keys()==new_methods.keys()
    changed=[name for name in old_methods if old_methods[name]!=new_methods[name]]
    rows.append({"path":path,"before_git_blob":blob(before),"before_sha256":sha(before),"git_blob":blob(after),"sha256":sha(after),"bytes":len(after),"method_inventory":list(old_methods),"changed_method_ast":changed})
    diffs.append("".join(difflib.unified_diff(before.decode().splitlines(True),after.decode().splitlines(True),fromfile="a/"+path,tofile="b/"+path)))
for label in ("resource","development"):
    value=spec["files"][spec["paths"][label]]
    retained=value["content"].replace("emit_program_aarch64_direct_with_native_inputs","emit_program_aarch64_direct")
    if label=="development":retained=retained.replace("NATIVE_INPUT_PROFILE","PROFILE")
    assert retained==value["before"]
frame=spec["files"][spec["paths"]["frame"]]
retained=frame["content"]
for current,previous in spec["frame_inverse"]:
    assert retained.count(current)==1
    retained=retained.replace(current,previous,1)
assert retained==frame["before"]
old_m,new_m=methods(frame["before"]),methods(frame["content"])
assert all(new_m[name]==body for name,body in old_m.items() if name.startswith("NativeScalarLeafFrameTests.test_"))
linker=spec["files"][spec["paths"]["linker"]]
old_m,new_m=methods(linker["before"]),methods(linker["content"])
allowed={"ScalarLeafLinkerSourceTests.test_authored_image_preserves_original_limits_and_checker","NativeScalarLeafLinkerTests.test_syscall_only_delivery_emits_same_bytes_and_refuses_bad_inputs"}
assert all(new_m[name]==body for name,body in old_m.items() if name not in allowed)
inverse=linker["content"].replace("component_executable_source","executable_source")
assert methods(inverse)["NativeScalarLeafLinkerTests.test_syscall_only_delivery_emits_same_bytes_and_refuses_bad_inputs"]==old_m["NativeScalarLeafLinkerTests.test_syscall_only_delivery_emits_same_bytes_and_refuses_bad_inputs"]
diff="".join(diffs).encode();(root/"CALLER_MIGRATION.diff").write_bytes(diff)
result={"schema":"hepta.audit.native-main-explicit-caller-migration.v1","status":"SOURCE_PREPARED_NOT_EXECUTED","base_source":spec["base_source"],"production_draft":spec["production_draft"],"source_root":str(root/"source"),"files":rows,"diff":{"path":str(root/"CALLER_MIGRATION.diff"),"bytes":len(diff),"sha256":sha(diff),"git_blob":blob(diff)},"checks":{"four_files_parse":True,"a64_full_inverse_matches_original":True,"frame_full_inverse_matches_original":True,"original_eight_frame_methods_unchanged":True,"linker_runtime_method_inverse_matches":True,"other_linker_methods_unchanged":True},"product_imported":False,"tests_executed":False,"native_executed":False,"source_contract_regenerated":False,"old_qualification_transferred":False}
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();(root/"RESULT.json").write_bytes(raw)
print(json.dumps({"result":str(root/"RESULT.json"),"bytes":len(raw),"sha256":sha(raw),"git_blob":blob(raw),"diff_sha256":sha(diff)}),flush=True)
