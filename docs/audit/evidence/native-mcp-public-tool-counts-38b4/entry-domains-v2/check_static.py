import ast, base64, hashlib, json, pathlib, sys, time

ROOT=pathlib.Path(__file__).resolve().parent
started=time.perf_counter_ns()
raw=(ROOT/"INPUTS.json").read_bytes()
data=json.loads(raw)
def pin(body):
    return {"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()}
before=data["before"].encode();after=data["after"].encode()
assert pin(before)["git_blob"]==data["source_pins"]["before"]["git_blob"]
assert pin(after)==data["source_pins"]["after"]
a=ast.parse(before,filename="before/test_hia_job_control_v1_release.py")
b=ast.parse(after,filename="after/test_hia_job_control_v1_release.py")
def methods(tree):
    return {n.name+"."+m.name:ast.dump(m,include_attributes=False)
            for n in tree.body if isinstance(n,ast.ClassDef)
            for m in n.body if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef))
            and m.name.startswith("test_")}
old_methods,new_methods=methods(a),methods(b)
assert len(old_methods)==31 and len(new_methods)==34
assert all(new_methods[k]==v for k,v in old_methods.items())
original_classes={n.name:n for n in a.body if isinstance(n,ast.ClassDef)}
candidate_classes={n.name:n for n in b.body if isinstance(n,ast.ClassDef)}
assert ast.dump(original_classes["PublicCatalogCountTests"],include_attributes=False)==ast.dump(
    candidate_classes["PublicCatalogCountTests"],include_attributes=False)
by_name={n.name:n for n in b.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
original_functions={n.name:n for n in a.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
assert all(ast.dump(n,include_attributes=False)==ast.dump(by_name[name],include_attributes=False)
           for name,n in original_functions.items())
inverse=data["after"]
for edit in reversed(data["edits"]):
    assert inverse.count(edit["new"])==1
    inverse=inverse.replace(edit["new"],edit["old"],1)
assert inverse==data["before"]
def literal(name):
    node=next(n for n in b.body if isinstance(n,ast.Assign)
              and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)
              and n.targets[0].id==name)
    return ast.literal_eval(node.value)
fixed=literal("RETAINED_WORKSPACE_INPUTS")
domains=literal("ENTRY_DOMAINS");current=literal("CURRENT_ENTRY_DOMAINS")
key_domains={"tools/generate_hia_worker_install_recipes.py":"workspace_author",
             "examples/hia_bootstrap/worker_install_entry.hiastd":"workspace_recipe"}
assert set(fixed)==set(key_domains)
decoded={}
for name,row in fixed.items():
    body=base64.b64decode(row["base64"],validate=True)
    actual=pin(body)
    assert actual=={k:row[k] for k in actual}
    assert tuple(actual[k] for k in ("bytes","sha256","git_blob"))==domains[key_domains[name]]
    decoded[name]=actual
    if name.endswith(".py"):
        ast.parse(body,filename="retained/"+name)
recipe=base64.b64decode(data["current_recipe_base64"],validate=True)
assert pin(recipe)=={"bytes":20753,"sha256":"b1d718129b35732a4ca6ba09cbe9decaedb197126dcf3ee7c28d0527060a2e60","git_blob":"ca25b93578e9ec4daca48e4cc70f68e4380daace"}
for old,new in ((b'"default_public_tool_count":16',b'"default_public_tool_count":17'),
                (b'"compatibility_public_tool_count":14',b'"compatibility_public_tool_count":15')):
    assert recipe.count(old)==1
    recipe=recipe.replace(old,new,1)
for name,body in (("recipe",recipe),("author",data["current_author"].encode()),
                  ("workspace",data["current_workspace"].encode()),
                  ("protocol",data["current_protocol"].encode())):
    actual=pin(body)
    assert tuple(actual[k] for k in ("bytes","sha256","git_blob"))==current[name]
protocol_record=literal("RETAINED_COMPATIBILITY_PROTOCOL")
retained_protocol=base64.b64decode(protocol_record["base64"],validate=True)
assert pin(retained_protocol)=={k:protocol_record[k] for k in ("bytes","sha256","git_blob")}
assert pin(retained_protocol)["git_blob"]=="679052f981695580c6a8727fba94822cfff549b6"
ast.parse(retained_protocol,filename="retained/tools/hia_worker_protocols.py")
report={"schema":"hepta.hia.worker-entry-static-ast-check.v1",
        "status":"STATIC_DATA_AND_AST_PASS","input_file":pin(raw),"before":pin(before),"after":pin(after),
        "old_method_count":31,"new_method_count":34,"old_methods_complete_ast_equal":True,
        "old_count_test_class_complete_ast_equal":True,"old_top_level_functions_complete_ast_equal":True,
        "source_inverse_full_bytes_equal":True,"retained_inputs":decoded,"retained_protocol":pin(retained_protocol),
        "current_recipe_data_transform":pin(recipe),"new_current_methods_executed":False,
        "project_module_imported":False,"normal_generation_executed":False,
        "native_product_executed":False,"installed_fixture_executed":False,
        "python":sys.version,"wall_ns":time.perf_counter_ns()-started}
(ROOT/"RESULT.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
