"""Guarded reproduction of the unchanged exact historical author file."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
from pure_custody import argument,enter_source,verify_checkout,owner_guard,AUTHOR,SOURCE
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);argument(p,ROOT);a=p.parse_args();repo=a.checkout.resolve()
    identity=enter_source(repo,a.source_profile)
    # Cache exact archive generator/renderer before the original author
    # inserts its unchanged historical module-directory root in sys.path.
    from tools import generate_hia_selfhost as gen
    from hepta import hia_agent_assembly as assembly
    assert Path(gen.__file__).resolve()==repo/"tools/generate_hia_selfhost.py" and Path(assembly.__file__).resolve()==repo/"hepta/hia_agent_assembly.py"
    path=HERE/"author.py";assert sha(path.read_bytes())==AUTHOR
    spec=importlib.util.spec_from_file_location("exact_original_hcfg6401_author",path)
    author=importlib.util.module_from_spec(spec);spec.loader.exec_module(author)
    raw=assembly.render_assembly(author.document()).encode()
    assert raw==(HERE/"arm64_pure_cfg.hepta").read_bytes() and sha(raw)==SOURCE
    core=assembly.assemble_program(raw);assert core.sha256=="ded1c12303367bf935953d7c365f73e027571771387a866f0740648c03adb541"
    owner_guard();assert verify_checkout(repo,a.source_profile)==identity
    print(json.dumps({"exact_original_author_sha256":AUTHOR,"exact_generated_hia_source_sha256":SOURCE,"exact_verified_core_sha256":core.sha256,"source_identity":identity,"author_source_changed":False},sort_keys=True))
if __name__=="__main__":main()
