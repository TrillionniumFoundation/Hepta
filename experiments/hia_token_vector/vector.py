"""Emit the mixed-token HIA profile, optionally shortcutting both quote edges."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent


def replace(text, first, following):
    if text.count(first) != 1:
        raise ValueError("expected a unique HIA source fragment")
    return text.replace(first, following)


def source(direct=False):
    text = (HERE / "compact.hepta").read_text()
    if not direct:
        return text
    text = replace(text, "fn compact_tokens(", "fn direct_tokens(")
    # With another eight bytes, enter the word string loop directly.
    # Otherwise let the original scalar symbol path handle even quotes.
    text = replace(text, "  branch quoting string(pbs,slow_pos,pbc) symbol(pbs,slow_pos,pbc,pbyte)",
                   """  pblen:usize = buffer.len(pbs)
  pbrem:usize = int.sub.wrap(pblen,slow_pos)
  pbwidth:usize = const() {"value":8}
  pbwide:bool = compare.ge(pbrem,pbwidth)
  pbfull:bool = bool.and(quoting,pbwide)
  branch pbfull string_span(pbs,slow_pos,pbc) symbol(pbs,slow_pos,pbc,pbyte)""")
    text = replace(text, "  qmore:bool = compare.lt(qtail,qlimit)", """  qleftover:usize = int.sub.wrap(qlimit,qtail)
  qmin:usize = const() {"value":8}
  qmore:bool = compare.ge(qleftover,qmin)""")
    return replace(text, "  branch qresume step(qbuf,qtail,qnew)",
                   "  branch qresume bulk(qbuf,qtail,qnew,qzero)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--direct", action="store_true")
    print(source(p.parse_args().direct), end="")
