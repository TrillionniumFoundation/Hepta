"""Full retained service-config gates for the explicit operator cwd successor."""
from pathlib import Path
from hashlib import sha256
import argparse,sys,types,json,ast
ROOT=Path(__file__).resolve().parents[1]
PARENT="tools/qualify_hia_mcp_service_config.py"
PARENT_PIN={"bytes":12303,"sha256":"261398aa6cc4f79e95298d6433a168319a5b51ed54ded2c6d167081fa13ccfc0"}
EXTRA=r'''
    # The original current Runtime admits initial cwd bounds in both modes.
    for roots, refused in (
        (['/srv/hia/install'], False), (['/srv/hia'], False),
        (['/srv/hia/'], False), (['/srv/./hia//'], False), (['/'], False),
        ([], False), (['/srv/hia/install/child'], True),
        (['/srv/hia/install-other'], True), (['/srv/other'], True),
        (['relative'], True),
    ):
        value = fixture()
        value['configuration']['hosts']['rog']['allowed_cwd_prefixes'] = roots
        invoke('current-operator-cwd-' + repr(roots), value, refused)
    for field, item in (
        ('protected_path_prefixes', '/srv/secret'),
        ('protected_argument_substrings', '--secret'),
        ('denied_executables', '/bin/tool'),
        ('allowed_dangerous_executables', '/bin/tool'),
    ):
        value = fixture()
        value['configuration']['hosts']['rog']['allowed_cwd_prefixes'] = ['/srv/hia']
        value['configuration']['hosts']['rog'][field] = [item]
        invoke('current-operator-retained-' + field, value, True)
    value = fixture()
    value['configuration']['hosts']['rog'].update(
        allowed_cwd_prefixes=['/srv/hia'], allow_job_network=False)
    invoke('current-operator-retained-network', value, True)
'''
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def source_pair():
    raw=(ROOT/PARENT).read_bytes()
    if pin(raw)!=PARENT_PIN:raise ValueError("complete original service configuration qualifier differs")
    old=raw.decode()
    edits=[
      ('from tools.generate_hia_mcp_service_config import OUTPUT_BYTES, SOURCE, WORKSPACE_BYTES, render',
       'from tools.generate_hia_mcp_service_operator_cwd_v1 import OUTPUT_BYTES, SOURCE, WORKSPACE_BYTES, render'),
      ('        invoke(name, value, True)',
       '        invoke(name, value, not (path == ("configuration", "hosts", "rog", "allowed_cwd_prefixes") and replacement == ["/srv/hia/install"]))'),
      ('    assert args.flat.read_bytes() == flat and (root / SOURCE).read_bytes() == source',
       EXTRA+'\n    assert args.flat.read_bytes() == flat and (root / SOURCE).read_bytes() == source'),
    ]
    current=old
    for before,after in edits:
        if current.count(before)!=1:raise ValueError("configuration successor qualifier anchor differs")
        current=current.replace(before,after)
    restored=current
    for before,after in reversed(edits):
        if restored.count(after)!=1:raise ValueError("configuration qualifier inverse anchor differs")
        restored=restored.replace(after,before)
    if restored!=old:raise ValueError("complete original qualifier inverse differs")
    return raw,current

def qualify(bootstrap,output):
    from tools.qualify_hia_mcp_request_history_seed import HistorySeeds
    from tools import generate_hia_mcp_service_config as old_author
    from tools import generate_hia_mcp_service_operator_cwd_v1 as new_author
    original,current=source_pair()
    output=Path(output).resolve()
    if output.is_relative_to(ROOT):raise ValueError("qualification output must be outside source")
    output.mkdir(mode=0o700)
    seeds=HistorySeeds(ROOT,bootstrap,output/"construction")
    sources={};flats={};reports={}
    try:
        for label,author,code in (("original",old_author,original.decode()),("current",new_author,current)):
            raw=(ROOT/author.SOURCE).read_bytes()
            if raw!=author.render().encode():raise ValueError("configuration assembly does not match author")
            flat=seeds.compile(raw,"div-word")
            path=output/(label+".flat");path.write_bytes(flat)
            sources[label]={"path":author.SOURCE,**pin(raw)};flats[label]={"path":str(path),**pin(flat)}
            (output/(label+"-complete-qualifier.py")).write_text(code)
            namespace={"__name__":"_retained_service_config_"+label,"__file__":str(ROOT/PARENT)}
            exec(compile(code,str(ROOT/PARENT)+"::"+label,"exec"),namespace)
            prior=sys.argv
            try:
                sys.argv=[str(ROOT/PARENT),"--flat",str(path),"--output",str(output/label)]
                namespace["main"]()
            finally:sys.argv=prior
            reports[label]=json.loads((output/label/"qualification.json").read_text())
        if reports["current"]["count"]!=reports["original"]["count"]+15:
            raise ValueError("retained complete configuration case count differs")
        old_cases=reports["original"]["cases"];new_cases=reports["current"]["cases"]
        if [(r["name"],r["input_sha256"])for r in old_cases]!=[(r["name"],r["input_sha256"])for r in new_cases[:len(old_cases)]]:
            raise ValueError("an original configuration case input or order changed")
        changed=[(a["name"],a["status"],b["status"])for a,b in zip(old_cases,new_cases)if a["status"]!=b["status"]]
        if len(changed)!=1 or not changed[0][0].startswith("host-allowed_cwd_prefixes-"):
            raise ValueError("configuration successor changed another original case")
        if (ROOT/PARENT).read_bytes()!=original:raise ValueError("original qualifier changed")
        for label,row in sources.items():
            if pin((ROOT/row["path"]).read_bytes())!={k:row[k]for k in("bytes","sha256")}:raise ValueError("source changed")
        report={"schema":"hepta.hia.mcp-service-operator-cwd-complete-controls.v1",
          "passed":True,"original_qualifier":PARENT_PIN,"exact_inverse":True,
          "original_complete_cases":reports["original"]["count"],
          "current_complete_cases":reports["current"]["count"],"added_current_cases":15,
          "explicit_domain_change":changed,"all_original_case_inputs_and_order_retained":True,
          "current_reference_commit":new_author.RUNTIME_COMMIT,"sources":sources,"flats":flats,
          "whole_native_service_qualified":False,"installed_worker_qualified":False}
        (output/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
        return report
    finally:seeds.save()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bootstrap",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();print(json.dumps(qualify(a.bootstrap,a.output),sort_keys=True),flush=True)
if __name__=="__main__":
    sys.path.insert(0,str(ROOT))
    main()
