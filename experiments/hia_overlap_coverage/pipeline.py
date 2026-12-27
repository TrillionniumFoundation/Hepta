"""Exercise the HIA traversal, byte writer and preselected native Core checker."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
WRITER=HERE.parent/"hia_overlap_materialize"
OVERLAP=HERE.parent/"hia_overlap"
sys.path[:0]=[str(WRITER),str(OVERLAP)]
import overlap
import replay
import native


def main():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--hepta",type=Path,required=True)
    parser.add_argument("--fixtures",type=Path,default=HERE.parent/"hia_context_evidence/native-module-composition")
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--cover-object",required=True)
    parser.add_argument("--writer-object",required=True)
    args=parser.parse_args()
    assert args.cover_object=="77c854217a19ee386d714790d0b9f913e1c52775a29fa3682466dbba013a77aa"
    assert args.writer_object=="b58afd44444364e2e85c933736475704c813f4722b97e41ae7c2bd4fcb7bb4ec"
    assert args.manifest==args.manifest.resolve(strict=True)
    root=args.hepta.resolve(strict=True)
    fixtures=args.fixtures.resolve(strict=True)
    overlap.policy(root)
    for module,folder in ((overlap,OVERLAP),(replay,WRITER),(native,OVERLAP)):
        assert Path(module.__file__).resolve()==folder/(module.__name__+".py")
    with tempfile.TemporaryDirectory() as private:
        masks=Path(private)/"masks.bin"
        checked=subprocess.run([sys.executable,"-I","-S","-B",HERE/"run.py",
            "--hepta",root,"--fixtures",fixtures,"--native-object-sha256",args.cover_object,
            "--masks",masks],stdout=subprocess.PIPE,timeout=320,check=True)
        coverage=json.loads(checked.stdout)
        assert coverage["native"] and coverage["program"]["object"]==args.cover_object
        assert coverage["masks"]==overlap.digest(masks.read_bytes())==replay.MASKS
        writer,pages=replay.run(argparse.Namespace(hepta=root,fixtures=fixtures,overlap=OVERLAP,
            masks=masks,native_object_sha256=args.writer_object,save_object=None))
        assert writer["mask_source"]=="file" and writer["mask_sha256"]==coverage["masks"]
        assert writer["native_calls"]==writer["vm_calls"]==23 and writer["object_sha256"]==args.writer_object
        assert tuple(r["sha256"] for r in writer["pages"])==tuple(map(overlap.digest,pages))
        args2=["native.py","--hepta",str(root),"--fixtures",str(fixtures),"--manifest",str(args.manifest)]
        with patch.object(sys,"argv",args2),redirect_stdout(io.StringIO()) as output:
            native.main(observed_pages=pages)
        report=json.loads(output.getvalue())
        for i,page in enumerate(pages):
            r=report["records"]["accepted-"+str(i)]
            assert r["observed"]==[[len(page),overlap.digest(page),0]] and r["selected"]=="PASS"
        assert coverage["source"]==writer["original_sha256"]==report["records"]["whole"]["wire"]
        assert coverage["policy"]==writer["policy_file_map_sha256"]==report["policy"]
        assert coverage["functions"]==writer["real_bodies"]==310
        assert coverage["calls"]==writer["real_calls"]==3377
        assert report["records"]["whole"]["direct"]=="E_HIA_LIMIT"
        print(json.dumps(dict(schema="hia.overlap.pipeline.v1",coverage=coverage,
            writer=writer,admission=report,whole_execution_authority=False,host_framing=True,
            whole_program_issued=False,application_executed=False),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
