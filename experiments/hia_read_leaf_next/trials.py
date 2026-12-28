"""Rebuild the training candidates, including useful failures."""
from pathlib import Path
import argparse
import json
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure_next as trial
from measure_next import source, require


def profiles():
    import bounded
    import double
    import edge_trial
    import guard
    import packed
    import wide
    import schedule
    from hepta import hia_read_leaf_machine as leaf

    def reserve(program, *, plan, **args):
        return bounded.emit(program, plan=schedule.schedule(program,plan,leaf), **args)
    base = (source.rewrite(),leaf.emit_read_leaf_machine)
    grouped = source.rewrite(True,True,True)
    def variants(emit):
        return dict(defer=(source.rewrite(True),emit), split=(source.rewrite(True,True),emit),
                    reorder=(source.rewrite(True,False,True),emit), both=(grouped,emit))
    return {
        "source":dict(base=base,**variants(base[1])),
        "guard":dict(base=base,plain=(base[0],guard.emit),**variants(guard.emit)),
        "pair":dict(base=base,guard8=(grouped,guard.emit),guard16=(double.pair(),guard.emit)),
        "packed":dict(base=base,guard=(grouped,guard.emit),packed_scalar=(source.packed(),guard.emit),
                      packed_lower=(source.packed(),packed.emit)),
        "wide":dict(base=base,guard=(grouped,guard.emit),wide_scalar=(source.wide(),guard.emit),
                    wide=(source.wide(),wide.emit)),
        "bsf":dict(base=base,wide=(source.wide(),wide.emit),bounded=(source.bounded(),bounded.emit)),
        "coalescing":dict(advanced=(source.advanced(),reserve),edge=(source.advanced(),edge_trial.edge),
                          plus=(source.advanced(),edge_trial.plus)),
        "schedule":dict(base=base,bounded=(source.bounded(),bounded.emit),reserve=(source.bounded(),reserve),
                        advanced=(source.advanced(),reserve)),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--only")
    p.add_argument("--output",type=Path)
    args = p.parse_args()
    if args.output:
        args.output.mkdir()
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tree,paths = trial.V.snapshot(Path(scratch))
        (tree/"hepta"/trial.prev.BACKEND.name).write_bytes(trial.prev.BACKEND.read_bytes())
        sys.path.insert(0,str(tree))
        from search import pilot
        variants = profiles()
        require(not args.only or args.only in variants,"unknown profile")
        for name,items in variants.items():
            if args.only and args.only != name:
                continue
            records = json.loads((HERE/("training_"+name+".json")).read_bytes())
            # Pinned sample and executable identities must match.
            repeats = {"schedule":21, "coalescing":39}.get(name,15)
            values = pilot(records["label"],items,repeats,root=tree)
            for key in ("files","sample_sha256","checks"):
                require(records[key]==values[key],"different training population")
            for label,entry in values["results"].items():
                recorded = records["results"][label]
                require(all(entry[k]==recorded[k] for k in ("source_sha256","object_sha256","text_bytes")),
                        "changed exploratory variant "+name+"/"+label)
            if args.output:
                (args.output/("training_"+name+".json")).write_text(json.dumps(values,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    main()
