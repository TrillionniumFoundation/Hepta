"""Repeat the producer and linker separately via the original HIA v8 Core VM."""
from argparse import ArgumentParser
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inputs import bound_packet,bundle,corpus,decode,digest,read,require
from build_start import CHECKOUT,CORE,checkout,setup
from run import parts
from replay import stage


def run(root):
    (_,emitter,_,_),(_,linker,_,_) = parts(root)
    raw = read(HERE/"controlled.json","ee6db0e49fb6d99a09873928bbb28953272f08dc3292f6deac6cc33a38ff20a5")
    rows = []
    for c,row in zip(corpus(),decode(raw)["records"],strict=True):
        require(c["name"]==row["name"] and c["status"]==row["core_status"],"same case")
        if c["status"]:
            continue
        bound = bound_packet(c["arguments"][0],c["values"])
        left,ls = stage(emitter,bound,1<<20)
        right,rs = stage(emitter,c["arguments"][1],1<<20)
        packet = (pack("<8s3Q5s",b"HIALNK01",2,5,0,b"entry")+pack("<Q",len(left))+left+
                  pack("<Q",len(right))+right)
        image,steps = stage(linker,packet,16<<20)
        require([v.hex() for v in (bound,packet,image)]==[row[k+"_hex"] for k in ("bound","packet","image")]
                and len(image)==4096,"independent owners")
        rows.append(dict(name=c["name"],bound_sha256=digest(bound),app_sha256=digest(left),lib_sha256=digest(right),
                         packet_sha256=digest(packet),image_sha256=digest(image),producer_steps=[ls,rs],link_steps=steps))
    checkout(root)
    return dict(schema="hia.external.link-start.owners.v1",checkout=CHECKOUT,start_core_sha256=CORE,
                producer_sha256=emitter.sha256,linker_sha256=linker.sha256,records=rows,
                controlled_sha256=digest(raw),checker_sha256=digest(read(HERE/"owners.py")),
                generated_target_invoked=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    sys.stdout.buffer.write(bundle(run(setup(cli.parse_args()))))
