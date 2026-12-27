"""Regenerate only the smaller static source snapshot from its ORIGINAL pinned compiler."""
from pathlib import Path
import sys,argparse,lzma
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pin

def main():
    p=pin.parser()
    args=p.parse_args()
    e=pin.bind(args.evidence_root)
    sys.path.insert(0,str(pin.folder(e,"resume")))
    import context
    sys.argv[1:]=["--checkout",str(args.checkout.resolve(strict=True))]
    opts,c,prior=context.init()
    import runfacts
    raw=runfacts.material("control",opts,c)
    pin.checked(raw,"9976d4461ac8bdac24f807a9dbef20498d8de08f8b9f635fdf0bbec8b5388996","218-function source")
    c.parent.checkout(c.h)
    sys.stdout.buffer.write(lzma.compress(raw))

if __name__=="__main__":
    main()
