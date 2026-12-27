"""Save or independently restore the third HIA checkpoint of each frozen example."""
from pathlib import Path
import argparse,json,lzma,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import context,relay
from context import HERE,need,sha
from relay import q,digest

def source(case,args,c):
    if case=="general":
        import offline
        return offline.load()[0]
    import runfacts
    return runfacts.material(case,args,c)

def main():
    extra=argparse.ArgumentParser(add_help=False)
    extra.add_argument("--export",action="store_true")
    opts,params=extra.parse_known_args()
    sys.argv[1:]=params
    args,c,records=context.init()
    selected=args.kind
    need(selected in ("control","general"),"one fixed case")
    ctrl,identity=context.build(records)
    raw=source(selected,args,c)
    baseline=json.loads((HERE/(selected+".json")).read_bytes())
    old=baseline["records"][selected]
    need(identity==baseline["activation"] and sha(raw)==old["source"] and old["delegated"]==4,
         "observed handover")
    rows=old["ledger"]
    if opts.export:
        session=relay.start(relay.ZERO,old["job"])
        for i in range(3):
            code,checkpoint,a,b,ticks=relay.advance(ctrl,raw,session)
            need(code==1 and not a and not b and sha(checkpoint)==rows[i][7] and ticks==rows[i][3],"handover state")
            session=relay.install(session,code,checkpoint,a,b,raw)
        c.parent.checkout(c.h)
        return lzma.compress(checkpoint,preset=3)
    path=HERE/(selected+".checkpoint.xz")
    need(path.resolve()==path and 0<path.stat().st_size<32768,"bounded snapshot")
    payload=path.read_bytes()
    dec=lzma.LZMADecompressor(memlimit=32<<20)
    saved=dec.decompress(payload,max_length=relay.SIZE+1)
    need(dec.eof and not dec.unused_data and len(saved)==relay.SIZE,"exact size")
    # Do not derive the expected cursor from the snapshot being restored.
    expected=(3,bytes.fromhex(rows[2][7]))
    need(digest(saved)==expected[1] and saved[128:160].hex()==rows[1][7] and saved[160:192]==digest(raw)
         and q(saved,8)==3 and q(saved,24)==old["job"],"old accepted state")
    session=dict(prev=saved,anchor=expected,job=old["job"],reply=relay.NO_REPLY)
    code,out,a,b,cost=relay.separate(params,raw,session)
    installed=relay.install(session,code,out,a,b,raw)
    need(code==1 and q(out,8)==4 and cost==rows[3][3] and sha(out)==rows[3][7] and rows[3][-1] is True
         and installed["anchor"][1]==digest(out),"same continuation")
    c.parent.checkout(c.h)
    return dict(case=selected,core=identity["core"],checkpoint_sha256=sha(saved),bytes=len(saved),
                resumed_step=4,steps=cost,result_sha256=sha(out),input=sha(raw),
                prior_steps_replayed=False,fresh_interpreter=True,objects_executed=False)

if __name__=="__main__":
    result=main()
    sys.stdout.buffer.write(result if type(result) is bytes else (json.dumps(result,indent=2,sort_keys=True)+"\n").encode())
